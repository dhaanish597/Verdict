"""Launch an experiment safely: verify diff/waiver, set default weights for SRM, start, verify."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from verdict_lib import approvals, cli, guard, ledger, out, plan, snapshot, state


def _check_launch_gates(
    root: Path, flag: str, st: dict[str, Any], plan_data: dict[str, Any], is_prod: bool
) -> None:
    rollout_pct = int(plan_data.get("rollout_percentage", 100))
    if rollout_pct < 100:
        raise guard.GuardError(
            "partial_rollout_unsupported",
            "rollout_percentage < 100 is refused because setting default weights for SRM would expose non-enrolled users",
        )
    req_level = guard.required_gate_level("launch", is_prod)
    if st.get("lint_waived"):
        if approvals.has_approval(root, flag, "waiver", "", req_level):
            return
        raise approvals.ApprovalError("waiver_required", f"Lint waiver requires {req_level} approval")
    if not st.get("lint_passed"):
        raise approvals.ApprovalError("lint_required", "Run verdict.py lint before launch (or approve waiver)")
    diff_sha = approvals.hash_worktree(root)
    if not approvals.has_approval(root, flag, "diff", diff_sha, req_level):
        raise approvals.ApprovalError(
            "diff_changed",
            f"Worktree diff sha={diff_sha[:12]} lacks matching {req_level} approval; run approve diff",
        )


def _set_weights(root: Path, flag: str, weights: dict[str, int], phase: str) -> None:
    for key, pct in weights.items():
        if key == "control":
            continue
        argv = ["flag", "update", flag, "--weight", f"{key}={pct}", "--yes"]
        cli.run(argv, cwd=root)
        ledger.append(root, flag, phase, argv, "ok", {"variant_key": key, "weight": pct})


def _verify_weights(root: Path, flag: str, expected: dict[str, int]) -> None:
    flag_obj = cli.run(["flag", "get", flag], cwd=root)
    actual = {v.get("key"): int(v.get("weight", 0)) for v in (flag_obj.get("variants") or []) if v.get("key")}
    for key, pct in expected.items():
        if key == "control":
            continue
        if actual.get(key) != int(pct):
            raise cli.FlagsmithError(
                "weight_verify_failed",
                f"Expected weight {key}={pct}, got {actual.get(key)}",
                exit_code=out.EXIT_VERIFY,
            )


def run_launch(root: Path, flag: str) -> dict[str, Any]:
    """Set default variant weights to plan.split, start experiment, and verify running."""
    st = state.require_state(root, flag, ("provisioned", "instrumented"))
    plan_data = plan.load_plan(root, flag)
    cfg = cli.run(["config"], cwd=root)
    env_key = str((st.get("ids") or {}).get("environment_key") or (cfg.get("environment") or {}).get("value") or "")
    env_obj = cli.run(["environment", "get", env_key], cwd=root)
    env_name = str(env_obj.get("name") or plan_data.get("environment") or "Development")
    guard.check_change_requests(env_obj)
    _check_launch_gates(root, flag, st, plan_data, guard.is_production(env_name, root))

    exp_id = int((st.get("ids") or {})["experiment"])
    split = {k: int(v) for k, v in plan_data["split"].items()}
    snapshot.save_snapshot(root, flag, "experiment_started", {"experiment": {"id": exp_id}, "split": split})

    _set_weights(root, flag, split, "launch")
    _verify_weights(root, flag, split)
    start_argv = ["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/start/", "-X", "POST"]
    try:
        cli.run(start_argv, cwd=root)
        ledger.append(root, flag, "launch", start_argv, "ok", {"experiment": exp_id})
    except Exception:
        zeros = {k: 0 for k in split if k != "control"}
        _set_weights(root, flag, zeros, "launch_rollback")
        raise

    exp = cli.run(["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/"], cwd=root)
    if exp.get("status") != "running":
        raise cli.FlagsmithError(
            "launch_verify_failed",
            f"Expected experiment {exp_id} status=running, got {exp.get('status')}",
            exit_code=out.EXIT_VERIFY,
        )
    state.transition(root, flag, "running")
    return {"experiment": exp_id, "status": "running"}
