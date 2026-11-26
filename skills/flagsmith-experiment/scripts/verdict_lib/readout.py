"""Experiment readout refresh, polling, statistical gates, and 5-line formatting."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from verdict_lib import cli, ledger, out, plan, state

REFRESH_COOLDOWN_S = 300


def _sum_exposures(exposures_resp: dict[str, Any], plan_data: dict[str, Any]) -> tuple[dict[str, int], int]:
    keys = [v["key"] for v in plan_data.get("variations", [])]
    counts: dict[str, int] = {k: 0 for k in keys}
    exp_obj = (exposures_resp or {}).get("exposures") or {}
    payload = exp_obj.get("payload") or {}
    excluded = int(payload.get("excluded_identities") or 0)
    points = ((payload.get("timeseries") or {}).get("points")) or []
    for pt in points:
        for k, v in (pt.get("new_identities") or {}).items():
            counts[k] = counts.get(k, 0) + int(v)
    return counts, excluded


def _pick_metric(metrics: list[dict[str, Any]], metric_id: Any) -> Optional[dict[str, Any]]:
    for m in metrics:
        if metric_id is not None and m.get("metric_id") == metric_id:
            return m
    return metrics[0] if metrics else None


def _compute_eta(smallest: int, target: int, prev: Optional[dict[str, Any]]) -> str:
    if smallest >= target or not prev:
        return "unknown"
    prev_n = int(prev.get("smallest_arm") or 0)
    prev_ts = prev.get("timestamp_epoch")
    now = time.time()
    if not prev_ts or smallest <= prev_n or now <= float(prev_ts):
        return "unknown"
    rate_per_min = (smallest - prev_n) / ((now - float(prev_ts)) / 60.0)
    if rate_per_min <= 0:
        return "unknown"
    mins = int((target - smallest) / rate_per_min)
    return f"{mins}m"


def _apply_decision_gates(
    goal_m: dict[str, Any],
    metrics: list[dict[str, Any]],
    plan_data: dict[str, Any],
    ids: dict[str, Any],
    smallest: int,
    target: int,
) -> tuple[str, str, str, dict[str, Any], str]:
    inf = goal_m.get("inference") or {}
    best_var, best_stats = max(inf.items(), key=lambda kv: float(kv[1].get("chance_to_win", 0.0)))
    ctw = float(best_stats.get("chance_to_win", 0.0))
    ci_low = float(best_stats.get("ci_low", 0.0))
    ci_high = float(best_stats.get("ci_high", 0.0))
    exp_dir = str((plan_data.get("goal_metric") or {}).get("expected_direction", "increase"))

    for gid in ids.get("guardrails") or []:
        gm = _pick_metric(metrics, gid)
        ginf = (gm or {}).get("inference") or {}
        if best_var in ginf and float(ginf[best_var].get("chance_to_win", 1.0)) <= 0.05:
            return "HOLD_GUARDRAIL", best_var, "abort --to control", best_stats, f"fail:{gid}"

    clear_zero = (ci_low > 0.0) if exp_dir == "increase" else (ci_high < 0.0)
    if ctw >= 0.95 and clear_zero:
        return "SHIP", best_var, "approve ship", best_stats, "ok"
    if ctw >= 0.95:
        return "LEANING", best_var, "keep running", best_stats, "ok"
    if all(float(s.get("chance_to_win", 1.0)) <= 0.05 for s in inf.values()):
        return "KEEP_CONTROL", "control", "approve ship", best_stats, "ok"
    nxt = "abort --to control" if smallest >= target else "keep running"
    return "INCONCLUSIVE", best_var, nxt, best_stats, "ok"


def _health_check(
    base: dict[str, Any], payload: dict[str, Any], exposures: dict[str, int], excluded: int
) -> Optional[dict[str, Any]]:
    srm_p = payload.get("srm_p_value")
    base["srm_p"] = srm_p
    if srm_p is not None and float(srm_p) < 0.001:
        return {**base, "verdict": "STOP_SRM", "health": "srm", "next": "open references/troubleshooting.md"}
    total_exp = sum(exposures.values())
    if any(v == 0 for v in exposures.values()) or (total_exp + excluded > 0 and excluded > 0.05 * (total_exp + excluded)):
        return {**base, "verdict": "STOP_WIRING", "health": "wiring", "next": "run lint and check identity handling"}
    return None


def evaluate_readout(
    results_resp: dict[str, Any],
    exposures_resp: dict[str, Any],
    plan_data: dict[str, Any],
    ids: dict[str, Any],
    prev_readout: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Apply readout gates in section 10 order (first match wins)."""
    res_obj = (results_resp or {}).get("results")
    exposures, excluded = _sum_exposures(exposures_resp, plan_data)
    target = int(plan_data.get("min_identities_per_arm", 50))
    base: dict[str, Any] = {
        "exposures": exposures, "excluded": excluded, "target": target,
        "smallest_arm": min(exposures.values()) if exposures else 0,
        "srm_p": None, "as_of": (res_obj or {}).get("as_of") or "none",
        "guardrails": "ok", "variant": "none", "stats": None, "health": "ok", "sample": "ok",
    }
    if not res_obj or not res_obj.get("payload"):
        return {**base, "verdict": "WAITING", "health": "waiting", "sample": "waiting", "next": "wait for refresh"}

    payload = res_obj["payload"]
    health_stop = _health_check(base, payload, exposures, excluded)
    if health_stop is not None:
        return health_stop

    metrics = payload.get("metrics") or []
    goal_m = _pick_metric(metrics, ids.get("goal_metric"))
    variants = (goal_m or {}).get("variants") or {}
    arm_ns = [int(v.get("n", 0)) for v in variants.values()] or list(exposures.values())
    smallest = min(arm_ns) if arm_ns else 0
    base["smallest_arm"] = smallest
    is_occ = (plan_data.get("goal_metric") or {}).get("aggregation") == "occurrence"
    low_conv = is_occ and any(float(v.get("sum", 0)) < 5 for v in variants.values())
    if smallest < 50 or low_conv or not (goal_m or {}).get("inference") or smallest < target:
        eta = _compute_eta(smallest, target, prev_readout)
        return {**base, "verdict": "COLLECTING", "sample": f"collecting(eta={eta})", "next": f"wait eta={eta}"}

    verdict, variant, nxt, stats, gr_status = _apply_decision_gates(goal_m, metrics, plan_data, ids, smallest, target)
    return {**base, "verdict": verdict, "variant": variant, "next": nxt, "stats": stats, "guardrails": gr_status}


def format_readout_lines(
    result: dict[str, Any],
    source: str,
    lint_waived: bool = False,
    refresh_in: Optional[int] = None,
) -> list[str]:
    """Render the exact 5-line readout summary per section 10."""
    exp_str = ",".join(f"{k}:{v}" for k, v in sorted(result["exposures"].items()))
    srm_str = "null" if result["srm_p"] is None else f"{float(result['srm_p']):.4f}"
    stats = result.get("stats")
    if stats:
        ctw = f"{float(stats['chance_to_win']) * 100:.1f}%"
        lift = f"{float(stats['lift']) * 100:+.1f}%"
        ci = f"[{float(stats['ci_low']) * 100:+.1f}%,{float(stats['ci_high']) * 100:+.1f}%]"
    else:
        ctw, lift, ci = "n/a", "n/a", "n/a"

    line5_pairs: dict[str, Any] = {"source": source, "as_of": result["as_of"]}
    if lint_waived:
        line5_pairs["lint"] = "waived"
    if refresh_in is not None and refresh_in > 0:
        line5_pairs["refresh_in"] = f"{refresh_in}s"
    line5_pairs["next"] = result["next"]
    return [
        out.format_line("readout=ok", verdict=result["verdict"], variant=result["variant"]),
        out.format_line(f"health={result['health']}", srm_p=srm_str, excluded=result["excluded"], exposures=exp_str),
        out.format_line(f"sample={result['sample']}", target=f"{result['target']}/arm", smallest_arm=result["smallest_arm"]),
        out.format_line(f"chance_to_win={ctw}", lift=lift, ci=ci, guardrails=result["guardrails"]),
        out.format_line(f"source={source}", **{k: v for k, v in line5_pairs.items() if k != "source"}),
    ]


def _source_label(root: Path, flag: str) -> str:
    tpath = state.flag_dir(root, flag) / "traffic.json"
    if tpath.is_file():
        meta = json.loads(tpath.read_text(encoding="utf-8"))
        if meta.get("source") == "SIMULATED":
            return f"SIMULATED(seed={meta.get('seed', 'unknown')})"
    return "live"


def _maybe_refresh(
    root: Path, flag: str, env_key: str, exp_id: int, st: dict[str, Any], no_refresh: bool, poll_interval: float, max_wait: float
) -> tuple[dict[str, Any], Optional[int]]:
    now = time.time()
    last_ref = float(st.get("last_refresh_epoch") or 0.0)
    elapsed = now - last_ref
    if no_refresh or (last_ref > 0 and elapsed < REFRESH_COOLDOWN_S):
        rem = max(0, int(REFRESH_COOLDOWN_S - elapsed)) if last_ref > 0 else 0
        return cli.run(["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/results/"], cwd=root), rem

    old_res = cli.run(["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/results/"], cwd=root)
    old_as_of = ((old_res.get("results") or {}).get("as_of")) if isinstance(old_res, dict) else None
    for ep in ("exposures/refresh/", "results/refresh/"):
        argv = ["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/{ep}", "-X", "POST"]
        try:
            cli.run(argv, cwd=root)
            ledger.append(root, flag, "readout", argv, "ok", {"experiment": exp_id})
        except cli.FlagsmithError as exc:
            if exc.code != "throttled":
                raise
    st["last_refresh_epoch"] = time.time()
    state.save_state(root, flag, st)

    deadline = time.time() + max_wait
    res = cli.run(["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/results/"], cwd=root)
    while time.time() < deadline:
        cur_as_of = ((res.get("results") or {}).get("as_of")) if isinstance(res, dict) else None
        if cur_as_of and cur_as_of != old_as_of:
            break
        if poll_interval > 0:
            time.sleep(poll_interval)
        res = cli.run(["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/results/"], cwd=root)
    return res, None


def run_readout(
    root: Path, flag: str, no_refresh: bool = False, poll_interval: float = 10.0, max_wait: float = 90.0
) -> list[str]:
    """Refresh (if cooldown passed), fetch results & exposures, evaluate gates, and save readout."""
    st = state.require_state(root, flag, ("running", "decided"))
    plan_data = plan.load_plan(root, flag)
    ids = st.get("ids") or {}
    env_key = cli.resolve_env_key(root, ids)
    exp_id = int(ids["experiment"])

    rdir = state.flag_dir(root, flag) / "readouts"
    prev_files = sorted(rdir.glob("*.json")) if rdir.is_dir() else []
    prev_readout = json.loads(prev_files[-1].read_text(encoding="utf-8")) if prev_files else None

    results_resp, refresh_in = _maybe_refresh(root, flag, env_key, exp_id, st, no_refresh, poll_interval, max_wait)
    exposures_resp = cli.run(["api", f"api/v1/environments/{env_key}/experiments/{exp_id}/exposures/"], cwd=root)
    result = evaluate_readout(results_resp, exposures_resp, plan_data, ids, prev_readout=prev_readout)

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rdir.mkdir(parents=True, exist_ok=True)
    record = {**result, "id": ts, "timestamp_epoch": time.time(), "source": _source_label(root, flag)}
    (rdir / f"{ts}.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    st = state.load_state(root, flag)
    st["last_readout"] = ts
    st["last_verdict"] = result["verdict"]
    st["last_variant"] = result["variant"]
    if result["verdict"] in ("SHIP", "KEEP_CONTROL") and st.get("state") == "running":
        state.save_state(root, flag, st)
        state.transition(root, flag, "decided")
    else:
        state.save_state(root, flag, st)
    return format_readout_lines(result, source=record["source"], lint_waived=bool(st.get("lint_waived")), refresh_in=refresh_in)
