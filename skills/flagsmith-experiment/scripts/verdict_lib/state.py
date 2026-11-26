"""State machine persistence in .verdict/<flag>/state.json."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from verdict_lib.out import EXIT_REFUSED

ALLOWED_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "new": ("planned",),
    "planned": ("provisioned",),
    "provisioned": ("instrumented", "running"),
    "instrumented": ("running",),
    "running": ("decided", "aborted"),
    "decided": ("shipped", "aborted", "decided"),
    "shipped": ("cleaned", "archived"),
    "cleaned": ("archived",),
    "archived": (),
    "aborted": ("cleaned", "archived"),
}

NEXT_COMMAND: dict[str, str] = {
    "new": "approve plan",
    "planned": "provision",
    "provisioned": "lint",
    "instrumented": "launch",
    "running": "readout",
    "decided": "approve ship",
    "shipped": "refs",
    "cleaned": "archive",
    "archived": "none",
    "aborted": "refs",
}


class StateError(Exception):
    """Raised when a command violates the experiment state machine."""

    def __init__(self, code: str, hint: str, exit_code: int = EXIT_REFUSED) -> None:
        super().__init__(f"{code}: {hint}")
        self.code = code
        self.hint = hint
        self.exit_code = exit_code


def flag_dir(root: Path, flag: str) -> Path:
    return root / ".verdict" / flag


def state_path(root: Path, flag: str) -> Path:
    return flag_dir(root, flag) / "state.json"


def next_command(current_state: str) -> str:
    return NEXT_COMMAND.get(current_state, "preflight")


def load_state(root: Path, flag: str) -> dict[str, Any]:
    path = state_path(root, flag)
    if not path.is_file():
        return {"flag": flag, "state": "new", "ids": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def save_state(root: Path, flag: str, data: dict[str, Any]) -> Path:
    path = state_path(root, flag)
    path.parent.mkdir(parents=True, exist_ok=True)
    data["flag"] = flag
    data["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def require_state(root: Path, flag: str, allowed: tuple[str, ...]) -> dict[str, Any]:
    data = load_state(root, flag)
    current = str(data.get("state", "new"))
    if current not in allowed:
        raise StateError(
            "invalid_state",
            f"State is {current}; expected {'/'.join(allowed)}; next={next_command(current)}",
        )
    return data


def transition(root: Path, flag: str, target: str, **updates: Any) -> dict[str, Any]:
    data = load_state(root, flag)
    current = str(data.get("state", "new"))
    allowed = ALLOWED_TRANSITIONS.get(current, ())
    if target not in allowed:
        raise StateError(
            "invalid_transition",
            f"Cannot move {current} -> {target}; next={next_command(current)}",
        )
    data["state"] = target
    for key, val in updates.items():
        data[key] = val
    save_state(root, flag, data)
    return data
