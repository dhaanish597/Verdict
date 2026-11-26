"""Idempotent Flagsmith experiment provisioning: feature, variants, metrics, experiment."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from verdict_lib import approvals, cli, guard, ledger, out, plan, snapshot, state


def _resolve_env(root: Path, flag: str, plan_data: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    cfg = cli.run(["config"], cwd=root)
    env_key = str((cfg.get("environment") or {}).get("value") or "")
    if not env_key:
        raise cli.FlagsmithError("no_environment", "Run flagsmith init or set FLAGSMITH_ENVIRONMENT")
    env_obj = cli.run(["environment", "get", env_key], cwd=root)
    env_name = str(env_obj.get("name") or plan_data.get("environment") or "Development")
    plan_env = str(plan_data.get("environment") or "")
    if plan_env and plan_env.lower() != env_name.lower():
        raise cli.FlagsmithError(
            "env_mismatch",
            f"Plan targets environment '{plan_env}' but CLI is bound to '{env_name}'; run flagsmith environment list and flagsmith init",
        )
    guard.check_change_requests(env_obj)
    is_prod = guard.is_production(env_name, root)
    req_level = guard.required_gate_level("provision", is_prod)
    plan_sha = approvals.hash_json(plan_data)
    if not approvals.has_approval(root, flag, "plan", plan_sha, req_level):
        raise approvals.ApprovalError(
            "approval_required",
            f"Plan requires {req_level} approval for {env_name} matching sha={plan_sha[:12]}",
        )
    return env_key, env_name, env_obj


def _ensure_feature_and_variants(
    root: Path, flag: str, plan_data: dict[str, Any]
) -> tuple[int, dict[str, int]]:
    try:
        feat = cli.run(["feature", "get", flag], cwd=root)
    except cli.FlagsmithError as exc:
        if exc.code != "not_found":
            raise
        argv = ["feature", "create", flag, "--value", "control", "--enabled"]
        feat = cli.run(argv, cwd=root)
        ledger.append(root, flag, "provision", argv, "ok", {"feature": feat.get("id")})
        snapshot.save_snapshot(root, flag, "feature_created", {"feature": feat})

    existing_keys = {v.get("key"): v.get("id") for v in (feat.get("variants") or []) if v.get("key")}
    for var in plan_data["variations"]:
        key = var["key"]
        if key == "control" or key in existing_keys:
            continue
        argv = ["feature", "variant", "add", flag, "--value", str(var["value"]), "--key", key, "--weight", "0"]
        cli.run(argv, cwd=root)
        ledger.append(root, flag, "provision", argv, "ok", {"variant_key": key})

    verified = cli.run(["feature", "get", flag], cwd=root)
    var_ids = {v["key"]: int(v["id"]) for v in (verified.get("variants") or []) if v.get("key")}
    for var in plan_data["variations"]:
        if var["key"] != "control" and var["key"] not in var_ids:
            raise cli.FlagsmithError(
                "verify_failed",
                f"Variant key '{var['key']}' missing after provision",
                exit_code=out.EXIT_VERIFY,
            )
    return int(verified["id"]), var_ids


def _ensure_metric(
    root: Path, flag: str, env_key: str, mspec: dict[str, Any], existing: list[dict[str, Any]]
) -> int:
    for item in existing:
        ev = (item.get("definition") or {}).get("event")
        if (
            ev == mspec["event"]
            and item.get("aggregation") == mspec["aggregation"]
            and item.get("direction") == mspec["direction"]
        ):
            return int(item["id"])
    body = {
        "name": mspec["name"],
        "aggregation": mspec["aggregation"],
        "direction": mspec["direction"],
        "definition": {"version": 1, "event": mspec["event"]},
    }
    argv = ["api", f"api/v1/environments/{env_key}/experiment-metrics/", "-X", "POST", "--input", "-"]
    created = cli.run(argv, stdin=body, cwd=root)
    mid = int(created["id"])
    ledger.append(root, flag, "provision", argv, "ok", {"metric": mid})
    return mid


def _ensure_experiment(
    root: Path,
    flag: str,
    env_key: str,
    feat_id: int,
    var_ids: dict[str, int],
    metric_entries: list[dict[str, Any]],
    plan_data: dict[str, Any],
) -> tuple[int, str]:
    exps_raw = cli.run(["api", f"api/v1/environments/{env_key}/experiments/"], cwd=root)
    exps = exps_raw if isinstance(exps_raw, list) else exps_raw.get("results", [])
    for exp in exps:
        ef = exp.get("feature")
        if (ef.get("id") if isinstance(ef, dict) else ef) == feat_id and exp.get("status") == "created":
            return int(exp["id"]), "created"

    split = plan_data["split"]
    mv_values = [
        {"multivariate_feature_option": var_ids[v["key"]], "percentage_allocation": int(split[v["key"]])}
        for v in plan_data["variations"]
        if v["key"] != "control"
    ]
    body = {
        "feature": feat_id,
        "name": plan_data.get("name") or f"{flag} experiment",
        "hypothesis": plan_data["hypothesis"],
        "metrics": metric_entries,
        "experiment_rollout": {
            "enabled": True,
            "rollout_percentage": int(plan_data.get("rollout_percentage", 100)),
            "feature_state_value": {"type": "string", "value": "control"},
            "multivariate_feature_state_values": mv_values,
        },
    }
    argv = ["api", f"api/v1/environments/{env_key}/experiments/", "-X", "POST", "--input", "-"]
    created = cli.run(argv, stdin=body, cwd=root)
    exp_id = int(created["id"])
    ledger.append(root, flag, "provision", argv, "ok", {"experiment": exp_id})
    snapshot.save_snapshot(root, flag, "experiment_created", {"experiment": created})
    return exp_id, str(created.get("status", "created"))


def run_provision(root: Path, flag: str) -> dict[str, Any]:
    """Provision feature, keyed variants, metrics, and experiment idempotently."""
    st = state.require_state(root, flag, ("planned", "provisioned"))
    plan_data = plan.load_plan(root, flag)
    plan.validate_plan(plan_data, flag)
    env_key, env_name, _ = _resolve_env(root, flag, plan_data)

    feat_id, var_ids = _ensure_feature_and_variants(root, flag, plan_data)
    metrics_raw = cli.run(["api", f"api/v1/environments/{env_key}/experiment-metrics/"], cwd=root)
    existing_metrics = metrics_raw if isinstance(metrics_raw, list) else metrics_raw.get("results", [])

    gm = plan_data["goal_metric"]
    goal_id = _ensure_metric(root, flag, env_key, gm, existing_metrics)
    metric_entries = [{"metric": goal_id, "expected_direction": gm["expected_direction"]}]
    guardrail_ids: list[int] = []
    for gr in plan_data.get("guardrails") or []:
        gid = _ensure_metric(root, flag, env_key, gr, existing_metrics)
        guardrail_ids.append(gid)
        metric_entries.append({"metric": gid, "expected_direction": gr["expected_direction"]})

    exp_id, exp_status = _ensure_experiment(
        root, flag, env_key, feat_id, var_ids, metric_entries, plan_data
    )
    ids = {
        "environment_name": env_name,
        "feature": feat_id,
        "variants": var_ids,
        "goal_metric": goal_id,
        "guardrails": guardrail_ids,
        "experiment": exp_id,
    }
    if st.get("state") == "planned":
        state.transition(root, flag, "provisioned", ids=ids)
    else:
        st["ids"] = ids
        state.save_state(root, flag, st)
    return {"feature": feat_id, "metric": goal_id, "experiment": exp_id, "status": exp_status}
