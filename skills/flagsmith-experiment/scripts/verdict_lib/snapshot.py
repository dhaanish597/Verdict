"""Pre-write snapshots and restore command generator."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from verdict_lib.redact import redact_obj
from verdict_lib.state import flag_dir


def snapshots_dir(root: Path, flag: str) -> Path:
    return flag_dir(root, flag) / "snapshots"


def save_snapshot(root: Path, flag: str, action: str, data: dict[str, Any]) -> Path:
    sdir = snapshots_dir(root, flag)
    sdir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = sdir / f"{ts}-{action}.json"
    payload = {"time": ts, "action": action, "flag": flag, "data": redact_obj(data)}
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def latest_snapshot(root: Path, flag: str) -> dict[str, Any]:
    sdir = snapshots_dir(root, flag)
    if not sdir.is_dir():
        return {}
    files = sorted(sdir.glob("*.json"))
    if not files:
        return {}
    return json.loads(files[-1].read_text(encoding="utf-8"))


def restore_plan(root: Path, flag: str) -> list[str]:
    """Return exact undo commands for the most recent snapshot (never executes them)."""
    snap = latest_snapshot(root, flag)
    if not snap:
        return []
    action = str(snap.get("action", ""))
    data = snap.get("data", {})
    exp_id = data.get("experiment", {}).get("id", "<exp_id>")
    metric_id = data.get("metric", {}).get("id", "<metric_id>")
    env_ref = "$FLAGSMITH_ENVIRONMENT"
    return _commands_for_action(action, flag, env_ref, exp_id, metric_id)


def _commands_for_action(
    action: str,
    flag: str,
    env_ref: str,
    exp_id: Any,
    metric_id: Any,
) -> list[str]:
    base = f"api/v1/environments/{env_ref}"
    mapping: dict[str, list[str]] = {
        "feature_created": [f"flagsmith feature delete {flag} --yes"],
        "variant_added": [f"flagsmith flag update {flag} --value control --yes"],
        "metric_created": [f"flagsmith api {base}/experiment-metrics/{metric_id}/ -X DELETE"],
        "experiment_created": [f"flagsmith api {base}/experiments/{exp_id}/ -X DELETE"],
        "experiment_started": [
            f'printf \'{{"rollout_decision":"control"}}\' | '
            f"flagsmith api {base}/experiments/{exp_id}/complete/ -X POST --input -"
        ],
        "experiment_completed": [
            f"flagsmith flag update {flag} --value control --yes",
        ],
        "feature_archived": [
            f"flagsmith feature update {flag} --unarchive",
        ],
    }
    return mapping.get(action, [f"# No automated restore template for action={action}"])
