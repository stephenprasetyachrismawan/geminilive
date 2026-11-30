"""Minimal environment and .env configuration loader for geminilive."""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
_FALSE_VALUES = frozenset({"0", "false", "no", "off"})


class ConfigError(Exception):
    """Raised when configuration loading or validation fails."""


@dataclass(frozen=True)
class AppConfig:
    """Validated runtime configuration for the direct Google Docs bridge."""

    gdocs_doc_id: str
    gdocs_poll_seconds: float = 2.0
    session_ttl_seconds: float = 600.0
    agy_bin: str = "agy"
    cli_workdir: str | None = None
    cli_timeout_seconds: float = 120.0
    disable_slash_commands: bool = True


def _parse_dotenv(dotenv_path: str | Path | None) -> dict[str, str]:
    if dotenv_path is None:
        return {}
    path = Path(dotenv_path)
    if not path.is_file():
        return {}

    parsed: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {"'", '"'}:
            val = val[1:-1]
        if key:
            parsed[key] = val
    return parsed


def _parse_positive_float(merged: Mapping[str, str], name: str, default: float) -> float:
    raw = merged.get(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be a positive number") from exc
    if not math.isfinite(value) or value <= 0:
        raise ConfigError(f"{name} must be a positive number")
    return value


def _parse_bool(merged: Mapping[str, str], name: str, default: bool) -> bool:
    raw = merged.get(name, "").strip().lower()
    if not raw:
        return default
    if raw in _TRUE_VALUES:
        return True
    if raw in _FALSE_VALUES:
        return False
    raise ConfigError(f"{name} must be a boolean (true/false)")


def load_config(
    env: Mapping[str, str] | None = None,
    dotenv_path: str | Path | None = ".env",
    *,
    doc_id_override: str | None = None,
) -> AppConfig:
    """Load and validate configuration from .env and environment variables."""
    dotenv_values = _parse_dotenv(dotenv_path)
    source_env = os.environ if env is None else env
    merged: dict[str, str] = {**dotenv_values, **source_env}

    doc_id = (doc_id_override or merged.get("GDOCS_DOC_ID", "")).strip()
    if not doc_id:
        raise ConfigError("GDOCS_DOC_ID is required (set in .env or pass --doc-id)")

    agy_bin = merged.get("GEMINILIVE_AGY_BIN", "agy").strip() or "agy"
    raw_workdir = merged.get("GEMINILIVE_CLI_WORKDIR", "").strip()
    cli_workdir = raw_workdir if raw_workdir else None

    return AppConfig(
        gdocs_doc_id=doc_id,
        gdocs_poll_seconds=_parse_positive_float(merged, "GDOCS_POLL_SECONDS", 2.0),
        session_ttl_seconds=_parse_positive_float(merged, "GEMINILIVE_SESSION_TTL_SECONDS", 600.0),
        agy_bin=agy_bin,
        cli_workdir=cli_workdir,
        cli_timeout_seconds=_parse_positive_float(merged, "GEMINILIVE_CLI_TIMEOUT_SECONDS", 120.0),
        disable_slash_commands=_parse_bool(merged, "GEMINILIVE_DISABLE_SLASH_COMMANDS", True),
    )
