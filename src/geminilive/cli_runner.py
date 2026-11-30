"""Antigravity CLI subprocess runner with permission bypass and JSON parsing."""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import subprocess
from typing import Any, Protocol

from geminilive.config import AppConfig
from geminilive.models import CliResult


class CliExecutionError(Exception):
    """Raised when the Antigravity CLI fails to execute or returns invalid output."""


class CliTimeoutError(CliExecutionError):
    """Raised when the Antigravity CLI exceeds the configured timeout."""


class CliRunner(Protocol):
    """Protocol for executing queries against the Antigravity CLI."""

    async def run(self, query: str, conversation_id: str | None = None) -> CliResult:
        """Execute ``query`` in a new or existing CLI conversation."""
        ...


def format_go_duration(seconds: float) -> str:
    """Format a positive duration in seconds as a Go-compatible duration string."""
    if float(seconds).is_integer():
        return f"{int(seconds)}s"
    return f"{seconds:g}s"


def _parse_optional_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _parse_optional_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    return None


async def _terminate_process_tree(proc: asyncio.subprocess.Process) -> None:
    """Forcefully terminate a timed-out subprocess and its children."""
    if proc.returncode is not None:
        return

    if os.name == "nt":
        with contextlib.suppress(OSError):
            await asyncio.to_thread(
                subprocess.run,
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                check=False,
            )
    else:
        with contextlib.suppress(ProcessLookupError, OSError):
            proc.kill()

    with contextlib.suppress(asyncio.TimeoutError, OSError):
        await asyncio.wait_for(proc.communicate(), timeout=2.0)


class AntigravityCliRunner:
    """Executes queries via the local Antigravity CLI (``agy``) without a shell."""

    def __init__(self, config: AppConfig) -> None:
        self._config = config

    def build_args(self, query: str, conversation_id: str | None = None) -> list[str]:
        """Build the argument list passed to ``agy`` (excluding the binary path)."""
        args: list[str] = [
            f"--print={query}",
            "--output-format=json",
            "--dangerously-skip-permissions",
            f"--print-timeout={format_go_duration(self._config.cli_timeout_seconds)}",
        ]
        if self._config.disable_slash_commands:
            args.append("--disable-slash-commands")
        if conversation_id is not None:
            args.append(f"--conversation={conversation_id}")
        return args

    async def run(self, query: str, conversation_id: str | None = None) -> CliResult:
        """Spawn ``agy`` directly, enforce timeout, and parse the JSON response."""
        args = self.build_args(query, conversation_id=conversation_id)
        try:
            proc = await asyncio.create_subprocess_exec(
                self._config.agy_bin,
                *args,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=self._config.cli_workdir,
            )
        except OSError as exc:
            raise CliExecutionError(f"Failed to start Antigravity CLI: {exc}") from exc

        try:
            stdout_bytes, stderr_bytes = await asyncio.wait_for(
                proc.communicate(),
                timeout=self._config.cli_timeout_seconds,
            )
        except TimeoutError as exc:
            await _terminate_process_tree(proc)
            raise CliTimeoutError(
                f"Antigravity CLI timed out after {self._config.cli_timeout_seconds:g}s"
            ) from exc
        except asyncio.CancelledError:
            await _terminate_process_tree(proc)
            raise

        exit_code = proc.returncode if proc.returncode is not None else -1
        stdout_text = stdout_bytes.decode("utf-8", errors="replace").strip()
        stderr_text = stderr_bytes.decode("utf-8", errors="replace").strip()

        if exit_code != 0:
            detail = f"Antigravity CLI exited with code {exit_code}"
            if stderr_text:
                detail = f"{detail}: {stderr_text[:500]}"
            raise CliExecutionError(detail)

        return self._parse_output(stdout_text, exit_code)

    def _parse_output(self, stdout_text: str, exit_code: int) -> CliResult:
        if not stdout_text:
            raise CliExecutionError("Antigravity CLI returned empty stdout")

        try:
            data = json.loads(stdout_text)
        except json.JSONDecodeError as exc:
            raise CliExecutionError("Antigravity CLI returned invalid JSON output") from exc

        if not isinstance(data, dict):
            raise CliExecutionError("Antigravity CLI JSON output must be an object")

        raw_status = data.get("status")
        status = str(raw_status).strip() if isinstance(raw_status, str) else ""
        if status.upper() != "SUCCESS":
            raw_err = data.get("error")
            fallback = f"CLI status={status or 'UNKNOWN'}"
            err_detail = str(raw_err) if raw_err is not None else fallback
            raise CliExecutionError(f"Antigravity CLI reported error: {err_detail}")

        raw_cid = data.get("conversation_id")
        if not isinstance(raw_cid, str) or not raw_cid.strip():
            raise CliExecutionError("Antigravity CLI response missing conversation_id")

        raw_response = data.get("response", "")
        response_text = raw_response if isinstance(raw_response, str) else str(raw_response)

        raw_finished = data.get("finished_reason")
        finished_reason = raw_finished if isinstance(raw_finished, str) else None

        raw_error = data.get("error")
        error_val = raw_error if isinstance(raw_error, str) else None

        return CliResult(
            conversation_id=raw_cid.strip(),
            status=status,
            response=response_text,
            error=error_val,
            finished_reason=finished_reason,
            duration_seconds=_parse_optional_float(data.get("duration_seconds")),
            num_turns=_parse_optional_int(data.get("num_turns")),
            exit_code=exit_code,
        )
