#!/usr/bin/env python3
"""Verdict CLI entry point: single gated interface for Flagsmith experiments."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional

from verdict_lib import (
    approvals,
    cleanup,
    cli,
    guard,
    launch,
    lint,
    out,
    plan,
    preflight,
    provision,
    readout,
    ship,
    snapshot,
    state,
)


def _cmd_preflight(root: Path) -> int:
    info = preflight.run_preflight(root)
    return out.emit(
        "preflight=ok",
        cli=info["cli"],
        server=info["server"],
        env=info["env"],
        **{"class": info["class"]},
        warehouse=info["warehouse"],
    )


def _cmd_status(root: Path, flag: str) -> int:
    st = state.load_state(root, flag)
    cur = str(st.get("state", "new"))
    exp_id = (st.get("ids") or {}).get("experiment")
    waived = "waived" if st.get("lint_waived") else None
    return out.emit(f"status={cur}", experiment=exp_id, lint=waived, next=state.next_command(cur))


def _approval_sha(args: argparse.Namespace, root: Path, st: dict) -> str:
    flag, gate = args.flag, args.gate
    ids = st.get("ids") or {}
    if gate == "plan":
        return approvals.hash_json(plan.load_plan(root, flag))
    if gate == "diff":
        return approvals.hash_worktree(root)
    if gate == "waiver":
        return approvals.hash_json({"waiver": args.reason or ""})
    if gate == "ship":
        ro_id = str(st.get("last_readout") or "")
        verdict = str(st.get("last_verdict") or "")
        if not ro_id or verdict not in ("SHIP", "KEEP_CONTROL"):
            raise state.StateError("invalid_verdict", "Run readout and get SHIP or KEEP_CONTROL first")
        decision = "control" if verdict == "KEEP_CONTROL" else str(st.get("last_variant", ""))
        return approvals.hash_ship_decision(int(ids["experiment"]), decision, ro_id)
    if gate == "archive":
        return approvals.hash_json({"archive": flag, "feature": int(ids["feature"])})
    return approvals.hash_json({"abort": flag, "experiment": int(ids["experiment"]), "to": args.to})


def _cmd_approve(args: argparse.Namespace, root: Path) -> int:
    flag, gate = args.flag, args.gate
    st = state.load_state(root, flag)
    env_name = str(st.get("environment") or "Development")
    req_level = "hard" if args.hard else guard.required_gate_level(gate, guard.is_production(env_name, root))
    sha = _approval_sha(args, root, st)
    if req_level == "hard":
        approvals.record_hard(root, flag, gate, sha, env_name)
    else:
        approvals.record_soft(root, flag, gate, sha, args.quote or args.reason or "")

    if gate == "plan" and st.get("state") == "new":
        state.transition(root, flag, "planned")
    elif gate == "diff" and st.get("state") == "provisioned" and st.get("lint_passed"):
        state.transition(root, flag, "instrumented")
    elif gate == "waiver":
        st = state.load_state(root, flag)
        st["lint_waived"] = True
        state.save_state(root, flag, st)
    return out.emit("approve=ok", gate=gate, level=req_level, sha=sha[:12])


def _dispatch(args: argparse.Namespace, root: Path) -> int:
    cmd = args.command
    if cmd == "preflight":
        return _cmd_preflight(root)
    if cmd == "status":
        return _cmd_status(root, args.flag)
    if cmd == "plan":
        sha, _ = plan.run_plan(root, args.flag)
        return out.emit("plan=ok", sha=sha[:12], next="approve plan")
    if cmd == "approve":
        return _cmd_approve(args, root)
    if cmd == "provision":
        r = provision.run_provision(root, args.flag)
        return out.emit("provision=ok", feature=r["feature"], metric=r["metric"], experiment=r["experiment"], status=r["status"])
    if cmd == "lint":
        r = lint.run_lint(root, args.flag, paths=args.path or None)
        return out.emit("lint=ok", checks=r["checks"], warnings=r["warnings"])
    if cmd == "launch":
        r = launch.run_launch(root, args.flag)
        return out.emit("launch=ok", experiment=r["experiment"], status=r["status"])
    if cmd == "readout":
        return out.emit_lines(readout.run_readout(root, args.flag, no_refresh=args.no_refresh))
    return _dispatch_back_half(args, root)


def _dispatch_back_half(args: argparse.Namespace, root: Path) -> int:
    cmd = args.command
    if cmd == "ship":
        r = ship.run_ship(root, args.flag)
        return out.emit("ship=ok", decision=r["decision"], verified=r["verified"])
    if cmd == "abort":
        r = ship.run_abort(root, args.flag, to=args.to, reason=args.reason, quote=args.quote)
        return out.emit("abort=ok", decision=r["decision"], verified=r["verified"])
    if cmd == "refs":
        return out.emit_lines(cleanup.run_refs(root, args.flag), allow_more=True)
    if cmd == "pr-body":
        p = cleanup.run_pr_body(root, args.flag)
        return out.emit("pr-body=ok", path=str(p.relative_to(root)))
    if cmd == "archive":
        r = cleanup.run_archive(root, args.flag, branch=args.branch)
        return out.emit("archive=ok", feature=r["feature"], archived=r["archived"])
    cmds = snapshot.restore_plan(root, args.flag)
    if not cmds:
        return out.emit("restore=refused", exit_code=out.EXIT_REFUSED, hint="No snapshots found")
    return out.emit_lines(cmds)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="verdict")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("preflight")
    for name in ("status", "plan", "provision", "launch", "ship", "refs", "pr-body", "restore"):
        sub.add_parser(name).add_argument("--flag", required=True)
    p_ro = sub.add_parser("readout")
    p_ro.add_argument("--flag", required=True)
    p_ro.add_argument("--no-refresh", action="store_true")
    p_lint = sub.add_parser("lint")
    p_lint.add_argument("--flag", required=True)
    p_lint.add_argument("--path", action="append", default=[])
    p_ab = sub.add_parser("abort")
    p_ab.add_argument("--flag", required=True)
    p_ab.add_argument("--to", choices=["control", "disable"], required=True)
    p_ab.add_argument("--reason", required=True)
    p_ab.add_argument("--quote", default="")
    p_ar = sub.add_parser("archive")
    p_ar.add_argument("--flag", required=True)
    p_ar.add_argument("--branch", default="main")
    p_app = sub.add_parser("approve")
    p_app.add_argument("gate", choices=["plan", "diff", "ship", "waiver", "abort", "archive"])
    p_app.add_argument("--flag", required=True)
    p_app.add_argument("--quote", default="")
    p_app.add_argument("--reason", default="")
    p_app.add_argument("--to", choices=["control", "disable"], default="control")
    p_app.add_argument("--hard", action="store_true")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        return _dispatch(args, Path.cwd())
    except (
        cli.FlagsmithError, state.StateError, approvals.ApprovalError,
        guard.GuardError, plan.PlanError, lint.LintError, cleanup.CleanupError,
    ) as exc:
        status = "refused" if exc.exit_code == out.EXIT_REFUSED else "error"
        return out.emit(f"{args.command}={status}", exit_code=exc.exit_code, error=exc.code, hint=exc.hint)


if __name__ == "__main__":
    raise SystemExit(main())
