"""Ship a winning/control decision or abort an experiment with probe verification."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from verdict_lib import approvals, cli, guard, ledger, out, plan, snapshot, state

MAX_READOUT_AGE_S = 1800
VER_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")


def _load_latest_readout(root: Path, flag: str, st: dict[str, Any]) -> dict[str, Any]:
    ro_id = st.get("last_readout")
    if not ro_id:
        raise state.StateError("missing_readout", "Run readout before ship")
    path = state.flag_dir(root, flag) / "readouts" / f"{ro_id}.json"
    if not path.is_file():
        raise state.StateError("missing_readout", f"Readout file not found: {path.name}")
    ro = json.loads(path.read_text(encoding="utf-8"))
    age = time.time() - float(ro.get("timestamp_epoch") or 0.0)
    if age > MAX_READOUT_AGE_S:
        raise state.StateError("stale_readout", f"Latest readout is {int(age)}s old (>1800s); run readout again")
    return ro


def _probe_evals(root: Path, flag: str, expected_val: str, expect_enabled: bool = True) -> int:
    prefix = str(guard.load_config(root).get("probe_identity_prefix", "verdict-probe-"))
    passed = 0
    for idx in range(1, 6):
        res = cli.run(["eval", flag, "--identity", f"{prefix}{idx}"], cwd=root)
        if not isinstance(res, dict):
            continue
        if not expect_enabled:
            if res.get("enabled") is False:
                passed += 1
        elif res.get("enabled") is True and str(res.get("value")) == expected_val:
            passed += 1
    return passed


def _server_below_2295(root: Path) -> bool:
    srv = cli.run(["api", "version/"], cwd=root)
    tag = str(srv.get("image_tag") or srv.get("package_versions", {}).get(".", "2.295.0"))
    m = VER_RE.search(tag)
    if not m:
        return False
    return (int(m.group(1)), int(m.group(2)), int(m.group(3))) < (2, 295, 0)


def _fallback_weights(root: Path, flag: str, plan_data: dict[str, Any], winner_key: str) -> None:
    for var in plan_data.get("variations", []):
        k = var["key"]
        if k == "control":
            continue
        w = 100 if k == winner_key else 0
        argv = ["flag", "update", flag, "--weight", f"{k}={w}", "--yes"]
        cli.run(argv, cwd=root)
        ledger.append(root, flag, "ship_fallback", argv, "ok", {"variant_key": k, "weight": w})


def _resolve_ship_target(plan_data: dict[str, Any], ro: dict[str, Any], ids: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    verdict = str(ro.get("verdict", ""))
    if verdict == "KEEP_CONTROL":
        return "control", "control", {"rollout_decision": "control"}
    if verdict != "SHIP":
        raise state.StateError("invalid_verdict", f"Cannot ship verdict={verdict}; expected SHIP or KEEP_CONTROL")
    var_key = str(ro.get("variant", ""))
    var_id = (ids.get("variants") or {}).get(var_key)
    val_map = {v["key"]: str(v["value"]) for v in plan_data.get("variations", [])}
    return var_key, val_map.get(var_key, var_key), {"rollout_decision": "variant", "rollout_variant": int(var_id)}


def run_ship(root: Path, flag: str) -> dict[str, Any]:
    """Complete an experiment with the decided winner and verify 5/5 probe evals."""
    st = state.require_state(root, flag, ("decided",))
    plan_data = plan.load_plan(root, flag)
    ro = _load_latest_readout(root, flag, st)
    ids = st.get("ids") or {}
    env_key, exp_id = cli.resolve_env_key(root, ids), int(ids["experiment"])
    env_obj = cli.run(["environment", "get", env_key], cwd=root)
    env_name = str(env_obj.get("name") or st.get("environment") or "Development")
    guard.check_change_requests(env_obj)

    target_key, expected_val, body = _resolve_ship_target(plan_data, ro, ids)
    req_level = guard.required_gate_level("ship", guard.is_production(env_name, root))
    ship_sha = approvals.hash_ship_decision(exp_id, target_key, str(ro["id"]))
    if not approvals.has_approval(root, flag, "ship", ship_sha, req_level):
        raise approvals.ApprovalError("approval_required", f"Ship requires {req_level} approval for readout={ro['id']}")

    snapshot.save_snapshot(root, flag, "experiment_completed", {"experiment": {"id": exp_id}, "decision": target_key})
    argv = ["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/complete/", "-X", "POST", "--input", "-"]
    cli.run(argv, stdin=body, cwd=root)
    ledger.append(root, flag, "ship", argv, "ok", {"experiment": exp_id, "decision": target_key})

    exp = cli.run(["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/"], cwd=root)
    if exp.get("status") != "completed":
        raise cli.FlagsmithError("ship_verify_failed", f"Expected status=completed, got {exp.get('status')}", exit_code=out.EXIT_VERIFY)

    ok_probes = _probe_evals(root, flag, expected_val, expect_enabled=True)
    if ok_probes < 5 and _server_below_2295(root):
        _fallback_weights(root, flag, plan_data, target_key)
        ok_probes = _probe_evals(root, flag, expected_val, expect_enabled=True)
    if ok_probes < 5:
        raise cli.FlagsmithError("probe_verify_failed", f"Only {ok_probes}/5 probes returned '{expected_val}'", exit_code=out.EXIT_VERIFY)

    decision_label = "control" if target_key == "control" else f"variant:{target_key}"
    state.transition(root, flag, "shipped", decision=decision_label)
    return {"decision": decision_label, "verified": f"{ok_probes}/5"}


def run_abort(root: Path, flag: str, to: str, reason: str, quote: str = "") -> dict[str, Any]:
    """Kill switch: complete a running/decided experiment back to control or disable."""
    if to not in ("control", "disable"):
        raise state.StateError("invalid_abort_target", "abort --to must be 'control' or 'disable'")
    st = state.require_state(root, flag, ("running", "decided"))
    ids = st.get("ids") or {}
    env_key, exp_id = cli.resolve_env_key(root, ids), int(ids["experiment"])
    abort_sha = approvals.hash_json({"abort": flag, "experiment": exp_id, "to": to})
    if quote:
        approvals.record_soft(root, flag, "abort", abort_sha, quote, extra={"reason": reason})
    elif not approvals.has_approval(root, flag, "abort", abort_sha, "soft"):
        raise approvals.ApprovalError("approval_required", "Abort requires soft approval (--quote or approve abort)")

    snapshot.save_snapshot(root, flag, "experiment_completed", {"experiment": {"id": exp_id}, "decision": to})
    argv = ["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/complete/", "-X", "POST", "--input", "-"]
    cli.run(argv, stdin={"rollout_decision": to}, cwd=root)
    ledger.append(root, flag, "abort", argv, "ok", {"experiment": exp_id, "decision": to, "reason": reason})

    ok_probes = _probe_evals(root, flag, "control", expect_enabled=(to == "control"))
    if ok_probes < 5:
        raise cli.FlagsmithError("abort_verify_failed", f"Only {ok_probes}/5 probes verified for abort={to}", exit_code=out.EXIT_VERIFY)
    state.transition(root, flag, "aborted", decision=f"abort:{to}", abort_reason=reason)
    return {"decision": to, "verified": f"{ok_probes}/5"}
