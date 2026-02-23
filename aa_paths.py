#!/usr/bin/env python3
"""Shared path configuration for AmericanAlchemy scripts."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_BASE_DIR = Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/Desktop/American Alchemy"
ENV_BASE_DIR_KEY = "AMERICAN_ALCHEMY_BASE_DIR"


def resolve_base_dir(cli_base_dir: str | None = None) -> Path:
    """Resolve base directory from CLI arg, env var, then default iCloud path."""
    raw = cli_base_dir or os.environ.get(ENV_BASE_DIR_KEY)
    if raw:
        return Path(raw).expanduser().resolve()
    return DEFAULT_BASE_DIR.expanduser().resolve()


def ensure_project_dirs(base_dir: Path) -> None:
    """Create required project folders and default log file if absent."""
    for name in ["incoming_audio", "processed_audio", "transcripts", "analysis", "reports"]:
        (base_dir / name).mkdir(parents=True, exist_ok=True)

    log_path = base_dir / "processed_log.json"
    if not log_path.exists():
        log_path.write_text("{}\n", encoding="utf-8")
