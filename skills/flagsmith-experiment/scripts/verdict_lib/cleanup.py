"""Cleanup helpers: refs grep, pr-body rendering, and safe archive."""

from __future__ import annotations

import json
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

from verdict_lib import approvals, cli, guard, ledger, out, plan, snapshot, state

ASSETS_DIR = Path(__file__).resolve().parent.parent.parent / "assets"


class CleanupError(Exception):
    """Raised when refs remain or cleanup preconditions fail."""

    def __init__(self, code: str, hint: str, exit_code: int = out.EXIT_REFUSED) -> None:
        super().__init__(f"{code}: {hint}")
        self.code = code
        self.hint = hint
        self.exit_code = exit_code


def _git_grep(root: Path, term: str, ref: str = "") -> list[str]:
    cmd = ["git", "grep", "-n", "-F", term]
    if ref:
        cmd.append(ref)
    cmd.extend(["--", ".", ":(exclude).verdict"])
    proc = subprocess.run(cmd, cwd=str(root), text=True, capture_output=True, timeout=30, check=False)
    if proc.returncode not in (0, 1):
        raise CleanupError("git_grep_failed", proc.stderr.strip() or "git grep failed")
    return [line for line in proc.stdout.splitlines() if line.strip()]


def run_refs(root: Path, flag: str) -> list[str]:
    """Search repo for references to the flag and its metric events, excluding .verdict/."""
    terms = [flag]
    try:
        pdata = plan.load_plan(root, flag)
        ev = (pdata.get("goal_metric") or {}).get("event")
        if ev and ev not in terms:
            terms.append(str(ev))
        for gr in pdata.get("guardrails") or []:
            gev = gr.get("event")
            if gev and gev not in terms:
                terms.append(str(gev))
    except plan.PlanError:
        pass

    matches: list[str] = []
    seen: set[str] = set()
    for term in terms:
        for line in _git_grep(root, term):
            if line not in seen:
                seen.add(line)
                matches.append(line)
    out_lines = matches[:20]
    out_lines.append(out.format_line("refs=ok", total=len(matches)))
    return out_lines


def _readout_table(ro: dict[str, Any]) -> str:
    stats = ro.get("stats") or {}
    ctw = f"{float(stats['chance_to_win']) * 100:.1f}%" if "chance_to_win" in stats else "n/a"
    lift = f"{float(stats['lift']) * 100:+.1f}%" if "lift" in stats else "n/a"
    ci = (
        f"[{float(stats['ci_low']) * 100:+.1f}%, {float(stats['ci_high']) * 100:+.1f}%]"
        if "ci_low" in stats
        else "n/a"
    )
    exps = ", ".join(f"{k}: {v}" for k, v in sorted((ro.get("exposures") or {}).items()))
    return "\n".join(
        [
            "| Metric | Value |",
            "| --- | --- |",
            f"| Verdict | `{ro.get('verdict', 'n/a')}` |",
            f"| Exposures | {exps or 'n/a'} |",
            f"| SRM p-value | `{ro.get('srm_p')}` |",
            f"| Chance to win | {ctw} |",
            f"| Relative lift (95% CI) | {lift} ({ci}) |",
        ]
    )


def run_pr_body(root: Path, flag: str) -> Path:
    """Render .verdict/<flag>/pr-body.md from readout, approvals, ledger, and restore plan."""
    st = state.require_state(root, flag, ("shipped", "cleaned", "aborted"))
    ro_id = st.get("last_readout")
    ro: dict[str, Any] = {}
    if ro_id:
        ro_file = state.flag_dir(root, flag) / "readouts" / f"{ro_id}.json"
        if ro_file.is_file():
            ro = json.loads(ro_file.read_text(encoding="utf-8"))

    appr_lines = [
        f"- `{a.get('gate')}` ({a.get('level')}) by `{a.get('actor')}` at {a.get('time')} (`{str(a.get('sha', ''))[:12]}`)"
        for a in approvals.read_approvals(root, flag)
    ] or ["- None recorded"]
    phase_counts = Counter(e.get("phase", "unknown") for e in ledger.read_entries(root, flag))
    ledger_lines = [f"- `{ph}`: {cnt} Flagsmith CLI command(s)" for ph, cnt in sorted(phase_counts.items())] or ["- None"]
    restore_cmds = "\n".join(snapshot.restore_plan(root, flag) or ["# No restore commands"])

    tmpl = (ASSETS_DIR / "pr-body.md.tmpl").read_text(encoding="utf-8")
    rendered = tmpl.format(
        flag=flag,
        decision=st.get("decision", ro.get("verdict", "unknown")),
        data_source=ro.get("source", "live"),
        as_of=ro.get("as_of", "n/a"),
        readout_table=_readout_table(ro),
        approvals_summary="\n".join(appr_lines),
        ledger_summary="\n".join(ledger_lines),
        restore_commands=restore_cmds,
    )
    out_path = state.flag_dir(root, flag) / "pr-body.md"
    out_path.write_text(rendered, encoding="utf-8")
    if st.get("state") in ("shipped", "aborted"):
        state.transition(root, flag, "cleaned")
    return out_path


def run_archive(root: Path, flag: str, branch: str = "main") -> dict[str, Any]:
    """Archive the flag only after origin/<branch> has zero code references."""
    st = state.require_state(root, flag, ("shipped", "cleaned", "aborted"))
    fetch = subprocess.run(["git", "fetch", "origin"], cwd=str(root), text=True, capture_output=True, timeout=30, check=False)
    if fetch.returncode != 0:
        raise CleanupError("git_fetch_failed", f"git fetch origin failed: {fetch.stderr.strip()[:120]}")

    remaining = _git_grep(root, flag, ref=f"origin/{branch}")
    if remaining:
        first = remaining[0].split(":", 3)
        loc = f"{first[1]}:{first[2]}" if len(first) >= 3 else remaining[0]
        raise CleanupError("refs_remain", f"Flag '{flag}' still referenced on origin/{branch} at {loc}")

    ids = st.get("ids") or {}
    env_key, feat_id = cli.resolve_env_key(root, ids), int(ids["feature"])
    env_obj = cli.run(["environment", "get", env_key], cwd=root)
    env_name = str(env_obj.get("name") or st.get("environment") or "Development")
    guard.check_change_requests(env_obj)
    req_level = guard.required_gate_level("archive", guard.is_production(env_name, root))
    arch_sha = approvals.hash_json({"archive": flag, "feature": feat_id})
    if not approvals.has_approval(root, flag, "archive", arch_sha, req_level):
        raise approvals.ApprovalError("approval_required", f"Archive requires {req_level} approval for {env_name}")

    snapshot.save_snapshot(root, flag, "feature_archived", {"feature": {"id": feat_id, "name": flag}})
    argv = ["feature", "update", flag, "--archive"]
    cli.run(argv, cwd=root)
    ledger.append(root, flag, "archive", argv, "ok", {"feature": feat_id})

    active = cli.run(["feature", "list"], cwd=root)
    if isinstance(active, list) and any(f.get("name") == flag for f in active):
        raise cli.FlagsmithError("archive_verify_failed", f"Feature '{flag}' still appears in feature list", exit_code=out.EXIT_VERIFY)
    state.transition(root, flag, "archived")
    return {"feature": feat_id, "archived": "true"}
