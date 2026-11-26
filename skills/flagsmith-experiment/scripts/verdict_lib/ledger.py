"""Append-only redacted command ledger in .verdict/<flag>/ledger.jsonl."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from verdict_lib.redact import redact_obj, redact_text
from verdict_lib.state import flag_dir


def ledger_path(root: Path, flag: str) -> Path:
    return flag_dir(root, flag) / "ledger.jsonl"


def append(
    root: Path,
    flag: str,
    phase: str,
    argv: list[str],
    status: str,
    ids: Optional[dict[str, Any]] = None,
) -> Path:
    """Append one redacted JSON line to the experiment ledger."""
    path = ledger_path(root, flag)
    path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phase": phase,
        "argv": [redact_text(arg) for arg in argv],
        "status": status,
        "ids": redact_obj(ids or {}),
    }
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return path


def read_entries(root: Path, flag: str) -> list[dict[str, Any]]:
    path = ledger_path(root, flag)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
