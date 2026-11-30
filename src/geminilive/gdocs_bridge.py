"""Direct Google Docs mailbox bridge to the local Antigravity CLI."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from geminilive.cli_runner import AntigravityCliRunner, CliExecutionError, CliRunner
from geminilive.config import AppConfig, ConfigError, load_config
from geminilive.session_manager import SessionError, SessionManager

logger = logging.getLogger("geminilive.gdocs_bridge")

_PROMPT_LINE_RE = re.compile(
    r"^\s*(?:PROMPT|QUERY|CMD|TANYA)(?:\s*\\?\[session\s*:\s*([^\]\\]+)\\?\])?\s*:\s*(.*)$",
    re.IGNORECASE,
)
_REPLY_LINE_RE = re.compile(r"^\s*REPLY(?:\s*\\?[\[\(][^\]\)]*\\?[\]\)])?\s*:", re.IGNORECASE)
_NEW_SESSION_RE = re.compile(r"^\s*(?:NEW|BARU)\s*:\s*(.+)$", re.IGNORECASE | re.DOTALL)
_DEFAULT_HISTORY_PATH = Path(".geminilive_sessions.json")


@dataclass(frozen=True)
class PendingPrompt:
    """Represents an unanswered prompt block extracted from a Google Doc."""

    prompt_count: int
    text: str
    start_new_session: bool
    named_session: str | None = None


class SessionHistoryStore:
    """Persistent local registry mapping session names to Antigravity CLI conversation IDs.

    Never deletes historical sessions even if the Google Doc is cleared or a mobile chat ends.
    """

    def __init__(self, path: Path = _DEFAULT_HISTORY_PATH) -> None:
        self._path = path

    def load(self) -> dict[str, dict[str, Any]]:
        """Load persisted session records keyed by session_id."""
        if not self._path.is_file():
            return {}
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        if not isinstance(raw, dict):
            return {}
        sessions = raw.get("sessions")
        if not isinstance(sessions, dict):
            return {}
        return {str(k): dict(v) for k, v in sessions.items() if isinstance(v, dict)}

    def get_cli_conversation_id(self, session_id: str) -> str | None:
        """Return the last known Antigravity CLI conversation ID for ``session_id``."""
        record = self.load().get(session_id)
        if not record:
            return None
        cid = record.get("cli_conversation_id")
        return str(cid) if isinstance(cid, str) and cid.strip() else None

    def record_turn(
        self,
        session_id: str,
        cli_conversation_id: str,
        prompt_preview: str,
    ) -> None:
        """Persist or update a session record on disk without removing prior sessions."""
        sessions = self.load()
        now_iso = datetime.now(UTC).isoformat()
        existing = sessions.get(session_id, {})
        turns = int(existing.get("turns", 0)) + 1
        sessions[session_id] = {
            "session_id": session_id,
            "cli_conversation_id": cli_conversation_id,
            "created_at": existing.get("created_at", now_iso),
            "updated_at": now_iso,
            "turns": turns,
            "last_prompt_preview": prompt_preview[:160],
        }
        payload = {"sessions": sessions}
        self._path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def extract_pending_prompt(doc_text: str) -> PendingPrompt | None:
    """Return the latest unanswered prompt block if it appears after the last REPLY marker."""
    lines = doc_text.splitlines()
    last_prompt_idx: int | None = None
    last_reply_idx: int | None = None
    prompt_count = 0

    for idx, line in enumerate(lines):
        if _PROMPT_LINE_RE.match(line):
            last_prompt_idx = idx
            prompt_count += 1
        elif _REPLY_LINE_RE.match(line):
            last_reply_idx = idx

    if last_prompt_idx is None:
        return None
    if last_reply_idx is not None and last_reply_idx > last_prompt_idx:
        return None

    first_match = _PROMPT_LINE_RE.match(lines[last_prompt_idx])
    if first_match is None:
        return None

    raw_named = first_match.group(1)
    named_session = raw_named.strip() if isinstance(raw_named, str) and raw_named.strip() else None

    collected: list[str] = []
    first_part = first_match.group(2).strip()
    if first_part:
        collected.append(first_part)

    for tail_line in lines[last_prompt_idx + 1 :]:
        stripped = tail_line.strip()
        if stripped == "---":
            break
        if stripped:
            collected.append(stripped)

    combined = "\n".join(collected).strip()
    if not combined:
        return None

    new_match = _NEW_SESSION_RE.match(combined)
    if new_match:
        return PendingPrompt(
            prompt_count=prompt_count,
            text=new_match.group(1).strip(),
            start_new_session=True,
            named_session=named_session,
        )

    return PendingPrompt(
        prompt_count=prompt_count,
        text=combined,
        start_new_session=False,
        named_session=named_session,
    )


def _gdocs_bin() -> str:
    override = os.environ.get("GDOCS_BIN", "").strip()
    if override:
        return override
    found = shutil.which("gdocs")
    if found:
        return found
    if os.name == "nt":
        fallback = Path.home() / ".gemini" / "antigravity" / "bin" / "gdocs.cmd"
        if fallback.is_file():
            return str(fallback)
    return "gdocs"


def read_doc_text(doc_id: str) -> str:
    """Read plain text content of a Google Doc using the ``gdocs`` CLI."""
    proc = subprocess.run(
        [_gdocs_bin(), "readonly", "read", doc_id, "--comments=false"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=30,
    )
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip()
        raise RuntimeError(f"gdocs read failed ({proc.returncode}): {err}")
    return proc.stdout


def append_doc_text(doc_id: str, text: str) -> None:
    """Append text to the end of a Google Doc using ``gdocs mutate batch`` via a temp JSON file.

    Using a JSON file avoids Windows ``cmd.exe`` wrapper truncation on newlines/special chars.
    """
    ops_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".json",
            encoding="utf-8",
            delete=False,
        ) as tmp:
            json.dump([{"op": "append", "text": text}], tmp)
            ops_path = Path(tmp.name)

        proc = subprocess.run(
            [_gdocs_bin(), "mutate", "batch", doc_id, "-f", str(ops_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=30,
        )
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout).strip()
            raise RuntimeError(f"gdocs append failed ({proc.returncode}): {err}")
    finally:
        if ops_path is not None:
            ops_path.unlink(missing_ok=True)


async def execute_prompt_direct(
    query: str,
    session_id: str,
    runner: CliRunner,
    sessions: SessionManager,
    *,
    history: SessionHistoryStore | None = None,
    resume_conversation_id: str | None = None,
) -> tuple[bool, str, str | None]:
    """Execute ``query`` directly via SessionManager and AntigravityCliRunner.

    Returns ``(ok, reply_text, cli_conversation_id)``.
    """
    try:
        lease = sessions.acquire_turn(session_id)
    except SessionError as exc:
        return False, str(exc), None

    target_cid = lease.cli_conversation_id or resume_conversation_id
    try:
        result = await runner.run(query, conversation_id=target_cid)
    except CliExecutionError as exc:
        sessions.complete_failure(lease)
        return False, str(exc), None
    except BaseException:
        sessions.complete_failure(lease)
        raise

    sessions.complete_success(lease, result.conversation_id)
    if history is not None:
        history.record_turn(session_id, result.conversation_id, query)
    return True, result.response.strip() or "(Empty response)", result.conversation_id


def format_reply_block(
    *,
    ok: bool,
    session_id: str,
    cli_conversation_id: str | None,
    reply_text: str,
) -> str:
    """Format the REPLY block appended to Google Docs with explicit session identity."""
    meta = (
        f"session: {session_id} | cli: {cli_conversation_id}"
        if cli_conversation_id
        else f"session: {session_id}"
    )
    header = f"REPLY [{meta}]:" if ok else f"REPLY (ERROR) [{meta}]:"
    return f"\n\n{header}\n{reply_text}\n---\n"


def is_process_running(process_name: str) -> bool:
    """Return True if at least one process matching ``process_name`` is running."""
    if not process_name.strip():
        return True
    if os.name == "nt":
        proc = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {process_name}", "/NH"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=10,
        )
        return process_name.lower() in proc.stdout.lower()
    pgrep_proc = subprocess.run(
        ["pgrep", "-f", process_name],
        capture_output=True,
        check=False,
        timeout=10,
    )
    return pgrep_proc.returncode == 0


def run_bridge_loop(
    config: AppConfig,
    *,
    runner: CliRunner | None = None,
    sessions: SessionManager | None = None,
    history: SessionHistoryStore | None = None,
    watch_process: str | None = None,
) -> None:
    """Continuously poll Google Docs for new PROMPT blocks and append REPLY blocks."""
    cli_runner: CliRunner = AntigravityCliRunner(config) if runner is None else runner
    session_mgr = (
        SessionManager(ttl_seconds=config.session_ttl_seconds)
        if sessions is None
        else sessions
    )
    history_store = SessionHistoryStore() if history is None else history
    session_seq = 1
    session_prefix = f"gdocs-{config.gdocs_doc_id[:8]}"
    active_named: str | None = None
    last_handled: tuple[int, str, str | None] | None = None

    logger.info(
        "Direct Google Docs bridge started (doc_id=%s, poll=%.1fs, ttl=%.0fs, watch=%s)",
        config.gdocs_doc_id,
        config.gdocs_poll_seconds,
        config.session_ttl_seconds,
        watch_process or "none",
    )

    while True:
        if watch_process and not is_process_running(watch_process):
            logger.info("Watched process %s is no longer running; exiting bridge.", watch_process)
            return
        try:
            doc_text = read_doc_text(config.gdocs_doc_id)
            pending = extract_pending_prompt(doc_text)
            if pending is not None:
                key = (pending.prompt_count, pending.text, pending.named_session)
                if key != last_handled:
                    resume_cid: str | None = None
                    if pending.named_session:
                        session_id = pending.named_session
                        if pending.start_new_session:
                            session_mgr.reset()
                        else:
                            if active_named != session_id:
                                session_mgr.reset()
                            resume_cid = history_store.get_cli_conversation_id(session_id)
                        active_named = session_id
                    else:
                        if pending.start_new_session or active_named is not None:
                            session_mgr.reset()
                            session_seq += 1
                            active_named = None
                        session_id = f"{session_prefix}-{session_seq}"

                    logger.info(
                        "Processing prompt #%d (session_id=%s, resume=%s)...",
                        pending.prompt_count,
                        session_id,
                        resume_cid or "auto",
                    )
                    ok, reply_text, cli_cid = asyncio.run(
                        execute_prompt_direct(
                            pending.text,
                            session_id,
                            cli_runner,
                            session_mgr,
                            history=history_store,
                            resume_conversation_id=resume_cid,
                        )
                    )
                    formatted = format_reply_block(
                        ok=ok,
                        session_id=session_id,
                        cli_conversation_id=cli_cid,
                        reply_text=reply_text,
                    )
                    append_doc_text(config.gdocs_doc_id, formatted)
                    last_handled = key
                    logger.info(
                        "Appended reply for session_id=%s (cli=%s) to doc %s",
                        session_id,
                        cli_cid,
                        config.gdocs_doc_id,
                    )
        except KeyboardInterrupt:
            logger.info("Google Docs bridge stopped.")
            return
        except Exception as exc:
            logger.error("Bridge poll error: %s", exc)

        time.sleep(config.gdocs_poll_seconds)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for the direct Google Docs bridge."""
    parser = argparse.ArgumentParser(
        description="Direct Google Docs bridge to local Antigravity CLI."
    )
    parser.add_argument(
        "--doc-id",
        default=None,
        help="Google Docs document ID (overrides GDOCS_DOC_ID in .env).",
    )
    parser.add_argument(
        "--poll-seconds",
        type=float,
        default=None,
        help="Polling interval in seconds (overrides GDOCS_POLL_SECONDS).",
    )
    parser.add_argument(
        "--watch-process",
        default=None,
        help="Exit automatically when no process with this name is running (e.g. Antigravity.exe).",
    )
    parser.add_argument(
        "--log-file",
        default=None,
        help="Optional file path to write watcher logs.",
    )
    args = parser.parse_args(argv)

    try:
        config = load_config(doc_id_override=args.doc_id)
    except ConfigError as exc:
        sys.stderr.write(f"Configuration error: {exc}\n")
        return 1

    if args.poll_seconds is not None and args.poll_seconds > 0:
        config = AppConfig(
            gdocs_doc_id=config.gdocs_doc_id,
            gdocs_poll_seconds=args.poll_seconds,
            session_ttl_seconds=config.session_ttl_seconds,
            agy_bin=config.agy_bin,
            cli_workdir=config.cli_workdir,
            cli_timeout_seconds=config.cli_timeout_seconds,
            disable_slash_commands=config.disable_slash_commands,
        )

    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if args.log_file:
        handlers.append(logging.FileHandler(args.log_file, encoding="utf-8"))

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=handlers,
        force=True,
    )
    pid_file = Path(".geminilive_watcher.pid")
    try:
        run_bridge_loop(config, watch_process=args.watch_process)
    finally:
        if pid_file.is_file():
            try:
                if pid_file.read_text(encoding="utf-8").strip() == str(os.getpid()):
                    pid_file.unlink()
            except OSError:
                pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
