"""Shared data models for geminilive."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CliResult:
    """Normalized execution result returned by AntigravityCliRunner."""

    conversation_id: str
    status: str
    response: str
    error: str | None = None
    finished_reason: str | None = None
    duration_seconds: float | None = None
    num_turns: int | None = None
    exit_code: int = 0
