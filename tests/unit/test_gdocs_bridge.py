"""Unit tests for config, session management, history persistence, and Google Docs bridge."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from geminilive.cli_runner import AntigravityCliRunner, CliExecutionError
from geminilive.config import AppConfig, ConfigError, load_config
from geminilive.gdocs_bridge import (
    PendingPrompt,
    SessionHistoryStore,
    execute_prompt_direct,
    extract_pending_prompt,
    format_reply_block,
)
from geminilive.models import CliResult
from geminilive.session_manager import SessionConflictError, SessionManager


class _FakeRunner:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[tuple[str, str | None]] = []
        self._seq = 0

    async def run(self, query: str, conversation_id: str | None = None) -> CliResult:
        self.calls.append((query, conversation_id))
        if self.fail:
            raise CliExecutionError("simulated failure")
        if conversation_id is None:
            self._seq += 1
            cid = f"conv-{self._seq}"
        else:
            cid = conversation_id
        return CliResult(conversation_id=cid, status="SUCCESS", response=f"echo:{query}")


def test_load_config_from_dotenv(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("GDOCS_DOC_ID=doc-123\nGDOCS_POLL_SECONDS=1.5\n", encoding="utf-8")
    cfg = load_config(env={}, dotenv_path=env_file)
    assert cfg.gdocs_doc_id == "doc-123"
    assert cfg.gdocs_poll_seconds == 1.5
    assert cfg.session_ttl_seconds == 600.0


def test_load_config_requires_doc_id(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_config(env={}, dotenv_path=tmp_path / "missing.env")


def test_extract_pending_prompt_basic_named_and_answered() -> None:
    assert extract_pending_prompt("hello world") is None

    pending = extract_pending_prompt("notes\nPROMPT [session: app-kasir]: cek file\n")
    assert pending == PendingPrompt(
        prompt_count=1,
        text="cek file",
        start_new_session=False,
        named_session="app-kasir",
    )

    escaped = extract_pending_prompt(r"PROMPT \[session: geminilive\]: run tests")
    assert escaped == PendingPrompt(
        prompt_count=1,
        text="run tests",
        start_new_session=False,
        named_session="geminilive",
    )

    answered = (
        "PROMPT [session: app-kasir]: cek file\n\n"
        "REPLY [session: app-kasir | cli: conv-1]:\noke\n---\n"
    )
    assert extract_pending_prompt(answered) is None

    second = answered + "\nTANYA: NEW: mulai baru\nbaris kedua\n"
    assert extract_pending_prompt(second) == PendingPrompt(
        prompt_count=2,
        text="mulai baru\nbaris kedua",
        start_new_session=True,
        named_session=None,
    )


def test_build_args_includes_permission_bypass_and_conversation() -> None:
    cfg = AppConfig(gdocs_doc_id="doc-1", cli_timeout_seconds=120.0)
    runner = AntigravityCliRunner(cfg)

    turn1 = runner.build_args("hello")
    assert "--print=hello" in turn1
    assert "--output-format=json" in turn1
    assert "--dangerously-skip-permissions" in turn1
    assert "--print-timeout=120s" in turn1
    assert "--disable-slash-commands" in turn1
    assert not any(a.startswith("--conversation=") for a in turn1)

    turn2 = runner.build_args("follow up", conversation_id="conv-1")
    assert "--conversation=conv-1" in turn2


def test_direct_execution_session_mapping_persistence_and_resume(tmp_path: Path) -> None:
    now = [100.0]
    sessions = SessionManager(ttl_seconds=600.0, clock=lambda: now[0])
    history = SessionHistoryStore(path=tmp_path / "sessions.json")
    runner = _FakeRunner()

    ok1, resp1, cid1 = asyncio.run(
        execute_prompt_direct("q1", "proj-a", runner, sessions, history=history)
    )
    assert ok1 is True
    assert resp1 == "echo:q1"
    assert cid1 == "conv-1"
    assert history.get_cli_conversation_id("proj-a") == "conv-1"

    ok2, _, cid2 = asyncio.run(
        execute_prompt_direct("q2", "proj-a", runner, sessions, history=history)
    )
    assert ok2 is True
    assert cid2 == "conv-1"

    with pytest.raises(SessionConflictError):
        sessions.acquire_turn("proj-b")

    # Even after TTL expiry or restart, history store still retains conv-1 for proj-a!
    now[0] += 601.0
    saved_cid = history.get_cli_conversation_id("proj-a")
    assert saved_cid == "conv-1"

    ok3, _, cid3 = asyncio.run(
        execute_prompt_direct(
            "q3",
            "proj-a",
            runner,
            sessions,
            history=history,
            resume_conversation_id=saved_cid,
        )
    )
    assert ok3 is True
    assert cid3 == "conv-1"
    assert runner.calls == [
        ("q1", None),
        ("q2", "conv-1"),
        ("q3", "conv-1"),
    ]


def test_format_reply_block_includes_session_identity() -> None:
    block = format_reply_block(
        ok=True,
        session_id="proj-a",
        cli_conversation_id="conv-42",
        reply_text="Selesai",
    )
    assert "REPLY [session: proj-a | cli: conv-42]:" in block
    assert "Selesai" in block
