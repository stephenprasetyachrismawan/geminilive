"""Single-active-session manager with 1-to-1 CLI mapping and inactivity expiry."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass


class SessionError(Exception):
    """Base error for session locking and concurrency violations."""


class SessionConflictError(SessionError):
    """Raised when a different session_id attempts to connect while a session is active."""


class SessionBusyError(SessionError):
    """Raised when a concurrent request arrives while a turn is already in flight."""


@dataclass(frozen=True)
class TurnLease:
    """Represents an acquired turn on the single active session slot."""

    session_id: str
    cli_conversation_id: str | None
    is_new_session: bool


class SessionManager:
    """Manages a single active mobile session mapped 1-to-1 to a CLI conversation.

    Invariants:
    - At most one ``session_id`` may be active at any time.
    - While a turn is in-flight, no other request (same or different ``session_id``)
      may run, and the active session does not expire mid-flight.
    - After ``ttl_seconds`` of inactivity (measured since the last completed turn
      while idle), the active session lock is cleared and its ``cli_conversation_id``
      is invalidated so the next request starts a brand-new CLI session.
    - Rejected requests never extend the active session's TTL.
    """

    def __init__(
        self,
        ttl_seconds: float,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if ttl_seconds <= 0:
            raise ValueError("ttl_seconds must be positive")
        self._ttl_seconds = ttl_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._active_session_id: str | None = None
        self._cli_conversation_id: str | None = None
        self._last_activity: float | None = None
        self._in_flight: bool = False

    def _expire_if_idle_locked(self, now: float) -> None:
        if self._in_flight or self._active_session_id is None:
            return
        if self._last_activity is not None and (now - self._last_activity) >= self._ttl_seconds:
            self._clear_locked()

    def _clear_locked(self) -> None:
        self._active_session_id = None
        self._cli_conversation_id = None
        self._last_activity = None
        self._in_flight = False

    def acquire_turn(self, session_id: str) -> TurnLease:
        """Acquire exclusive execution for ``session_id`` or raise a conflict/busy error."""
        with self._lock:
            now = self._clock()
            if self._in_flight:
                if self._active_session_id == session_id:
                    raise SessionBusyError(
                        "A request for this session is already in progress."
                    )
                raise SessionConflictError(
                    "Another session is currently active."
                )

            self._expire_if_idle_locked(now)

            if self._active_session_id is None:
                self._active_session_id = session_id
                self._cli_conversation_id = None
                self._last_activity = now
                self._in_flight = True
                return TurnLease(
                    session_id=session_id,
                    cli_conversation_id=None,
                    is_new_session=True,
                )

            if self._active_session_id == session_id:
                self._in_flight = True
                return TurnLease(
                    session_id=session_id,
                    cli_conversation_id=self._cli_conversation_id,
                    is_new_session=False,
                )

            raise SessionConflictError("Another session is currently active.")

    def complete_success(self, lease: TurnLease, cli_conversation_id: str) -> None:
        """Commit the CLI conversation ID, refresh inactivity TTL, and release in-flight lock."""
        with self._lock:
            if self._active_session_id != lease.session_id:
                return
            self._cli_conversation_id = cli_conversation_id
            self._last_activity = self._clock()
            self._in_flight = False

    def complete_failure(self, lease: TurnLease) -> None:
        """Release the in-flight lock; clear the session slot if Turn 1 failed."""
        with self._lock:
            if self._active_session_id != lease.session_id:
                return
            if lease.is_new_session:
                self._clear_locked()
            else:
                self._in_flight = False

    def reset(self) -> None:
        """Explicitly clear the active session so the next turn starts a new CLI chat."""
        with self._lock:
            self._clear_locked()
