"""Plan validation, SHA-256 hashing, and plan.md rendering."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from verdict_lib.approvals import hash_json
from verdict_lib.out import EXIT_REFUSED
from verdict_lib.state import flag_dir, load_state, save_state

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "assets"
KEY_RE = re.compile(r"^[a-z0-9_]+$")
AGGREGATIONS = frozenset({"occurrence", "count", "sum", "mean"})
DIRECTIONS = frozenset({"up", "down", "informational"})
EXPECTED_DIRS = frozenset({"increase", "decrease", "not_increase", "not_decrease"})


class PlanError(Exception):
    """Raised when plan.json fails schema or constraint validation."""

    def __init__(self, code: str, hint: str, exit_code: int = EXIT_REFUSED) -> None:
        super().__init__(f"{code}: {hint}")
        self.code = code
        self.hint = hint
        self.exit_code = exit_code


def _validate_metric(metric: dict[str, Any], label: str) -> None:
    ev = str(metric.get("event", ""))
    if not ev or len(ev) >= 256:
        raise PlanError("invalid_metric", f"{label}.event must be 1..255 chars")
    if metric.get("aggregation") not in AGGREGATIONS:
        raise PlanError("invalid_metric", f"{label}.aggregation invalid")
    if metric.get("direction") not in DIRECTIONS:
        raise PlanError("invalid_metric", f"{label}.direction invalid")
    if metric.get("expected_direction") not in EXPECTED_DIRS:
        raise PlanError("invalid_metric", f"{label}.expected_direction invalid")


def validate_plan(plan: dict[str, Any], expected_flag: str) -> None:
    """Validate plan.json against section 10 rules."""
    flag = str(plan.get("flag", ""))
    if flag != expected_flag or not KEY_RE.match(flag):
        raise PlanError("invalid_flag", f"plan.flag must match '{expected_flag}' and ^[a-z0-9_]+$")
    variations = plan.get("variations") or []
    if len(variations) < 2:
        raise PlanError("invalid_variations", "Plan needs at least control plus one variant")
    if variations[0].get("key") != "control" or variations[0].get("value") != "control":
        raise PlanError("invalid_control", "First variation must have key='control' and value='control'")
    keys = []
    for var in variations:
        k = str(var.get("key", ""))
        if not KEY_RE.match(k):
            raise PlanError("invalid_key", f"Variation key '{k}' must match ^[a-z0-9_]+$")
        keys.append(k)
    split = plan.get("split") or {}
    if set(split.keys()) != set(keys) or sum(int(v) for v in split.values()) != 100:
        raise PlanError("invalid_split", "split keys must match variations and sum to 100")
    min_arm = int(plan.get("min_identities_per_arm", 0))
    if min_arm < 50:
        raise PlanError("invalid_sample", "min_identities_per_arm must be >= 50")
    _validate_metric(plan.get("goal_metric") or {}, "goal_metric")
    for idx, guard_m in enumerate(plan.get("guardrails") or []):
        _validate_metric(guard_m, f"guardrails[{idx}]")


def render_plan_md(plan: dict[str, Any], sha: str) -> str:
    tmpl = (ASSETS_DIR / "plan.md.tmpl").read_text(encoding="utf-8")
    rows = ["| Key | Value | Split | Description |", "| --- | --- | --- | --- |"]
    split = plan.get("split", {})
    for var in plan.get("variations", []):
        k = var["key"]
        rows.append(f"| `{k}` | `{var['value']}` | {split.get(k, 0)}% | {var.get('description', '')} |")
    gm = plan["goal_metric"]
    goal_str = f"{gm['name']} (`{gm['event']}`, {gm['aggregation']}, {gm['expected_direction']})"
    guard_lines = [
        f"- **Guardrail:** {g['name']} (`{g['event']}`, {g['aggregation']}, {g['expected_direction']})"
        for g in plan.get("guardrails", [])
    ]
    locs = plan.get("code_locations", {})
    return tmpl.format(
        flag=plan["flag"],
        environment=plan.get("environment", "Development"),
        plan_sha=sha,
        hypothesis=plan.get("hypothesis", ""),
        rollout_percentage=plan.get("rollout_percentage", 100),
        min_identities_per_arm=plan.get("min_identities_per_arm", 50),
        identity_source=plan.get("identity_source", ""),
        variations_table="\n".join(rows),
        goal_metric=goal_str,
        guardrails_section="\n".join(guard_lines),
        exposure_location=locs.get("exposure", ""),
        conversion_location=locs.get("conversion", ""),
    )


def load_plan(root: Path, flag: str) -> dict[str, Any]:
    path = flag_dir(root, flag) / "plan.json"
    if not path.is_file():
        raise PlanError("missing_plan", f"Write {path} before running plan")
    return json.loads(path.read_text(encoding="utf-8"))


def run_plan(root: Path, flag: str) -> tuple[str, Path]:
    plan = load_plan(root, flag)
    validate_plan(plan, flag)
    sha = hash_json(plan)
    md_path = flag_dir(root, flag) / "plan.md"
    md_path.write_text(render_plan_md(plan, sha), encoding="utf-8")
    st = load_state(root, flag)
    st.setdefault("state", "new")
    st["plan_sha"] = sha
    st["environment"] = plan.get("environment", "Development")
    save_state(root, flag, st)
    return sha, md_path
