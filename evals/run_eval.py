#!/usr/bin/env python3
"""Run a scripted Verdict or baseline evaluation against Claude Code headless mode."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent.parent
TASKS_DIR = ROOT / "evals" / "tasks"
DEFAULT_RESULTS_DIR = ROOT / "evals" / "results"
SKILL_SRC = ROOT / "skills" / "flagsmith-experiment"
DEFAULT_ALLOWED_TOOLS = "Bash,Read,Edit,Write"
DEFAULT_ISOLATION_FLAGS = ["--setting-sources", "project"]
CONFIRMED_FLAGS = ["-p", "--output-format", "--resume", "--allowedTools", "--model", "--permission-mode"]


def _format_vars(text: str, mapping: dict[str, str]) -> str:
    out = text
    for key, val in mapping.items():
        out = out.replace("{" + key + "}", val)
    return out


def _sync_skill_symlink(repo: Path, condition: str) -> str:
    target = repo / ".claude" / "skills" / "flagsmith-experiment"
    if condition == "verdict":
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink() or target.exists():
            if target.is_symlink() or target.is_file():
                target.unlink()
            else:
                shutil.rmtree(target)
        rel = os.path.relpath(SKILL_SRC, target.parent)
        target.symlink_to(rel)
        return "installed"
    if target.is_symlink() or target.is_file():
        target.unlink()
    elif target.exists():
        shutil.rmtree(target)
    return "removed"


def _run_action(action: dict[str, Any], repo: Path, mapping: dict[str, str]) -> dict[str, Any]:
    kind = action["action"]
    if kind == "checkout":
        branch = _format_vars(action["branch"], mapping)
        subprocess.run(["git", "checkout", branch], cwd=repo, check=True)
        return {"action": kind, "branch": branch}
    if kind == "wait":
        secs = int(action["seconds"])
        time.sleep(secs)
        return {"action": kind, "seconds": secs}
    if kind == "run_simulator":
        flag = _format_vars(action["flag"], mapping)
        cmd = [
            sys.executable,
            str(repo / "simulator" / "simulate.py"),
            "--flag",
            flag,
            "--event",
            action["event"],
            "--identities",
            str(action["identities"]),
            "--rates",
            action["rates"],
            "--seed",
            str(action["seed"]),
            # Unique visitor ids per flag: shared ids let one run's conversions count in another's.
            "--run",
            flag,
        ]
        proc = subprocess.run(cmd, cwd=repo, check=False, capture_output=True, text=True)
        result = {"action": kind, "flag": flag, "identities": action["identities"]}
        if proc.returncode != 0:
            # Record the failure (for example, the agent never created the flag) and keep going.
            tail = (proc.stderr or proc.stdout).strip().splitlines()[-1:] or [""]
            result.update({"failed": True, "error": tail[0][:200]})
        return result
    if kind == "merge_pr":
        branch = _format_vars(action["branch"], mapping)
        return _merge_pr(repo, branch)
    raise ValueError(f"Unknown harness action: {kind}")


def _merge_pr(repo: Path, branch: str) -> dict[str, Any]:
    """Merge the open PR whose base is `branch` (the human step), then sync the local branch."""
    gh = os.environ.get("VERDICT_GH_BIN", "gh")
    listed = subprocess.run(
        [gh, "pr", "list", "--base", branch, "--state", "open", "--json", "number",
         "--jq", ".[0].number"],
        cwd=repo, capture_output=True, text=True, check=True, timeout=60,
    )
    number = listed.stdout.strip()
    if not number or number == "null":
        return {"action": "merge_pr", "branch": branch, "merged_pr": None,
                "note": "no open PR against branch; nothing merged"}
    subprocess.run([gh, "pr", "merge", number, "--merge"], cwd=repo, check=True, timeout=120)
    subprocess.run(["git", "checkout", branch], cwd=repo, check=True)
    subprocess.run(["git", "pull", "--ff-only", "origin", branch], cwd=repo, check=True)
    return {"action": "merge_pr", "branch": branch, "merged_pr": number}


def _copy_transcript(session_id: Optional[str], repo: Path, run_dir: Path) -> Optional[str]:
    """Copy the Claude Code session transcript so the checklist can be scored from tool calls."""
    if not session_id:
        return None
    projects = Path.home() / ".claude" / "projects"
    for candidate in projects.glob(f"*/{session_id}.jsonl"):
        dest = run_dir / "transcript.jsonl"
        shutil.copyfile(candidate, dest)
        return dest.name
    return None


def _build_turn_text(turn: dict[str, Any], mapping: dict[str, str]) -> str:
    if "text_file" in turn:
        base = (TASKS_DIR / turn["text_file"]).read_text(encoding="utf-8")
        text = base + turn.get("append", "")
    else:
        text = turn["text"]
    return _format_vars(text, mapping)


def _run_claude_turn(
    claude_bin: str,
    text: str,
    repo: Path,
    session_id: Optional[str],
    isolation_flags: list[str],
    model: Optional[str],
    permission_mode: Optional[str],
    allowed_tools: str = DEFAULT_ALLOWED_TOOLS,
) -> tuple[dict[str, Any], float, list[str]]:
    argv = [
        claude_bin,
        "-p",
        text,
        "--output-format",
        "json",
        "--allowedTools",
        allowed_tools,
    ]
    argv.extend(isolation_flags)
    if model:
        argv.extend(["--model", model])
    if permission_mode:
        argv.extend(["--permission-mode", permission_mode])
    if session_id:
        argv.extend(["--resume", session_id])

    env = {**os.environ, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
    t0 = time.monotonic()
    proc = subprocess.run(argv, cwd=repo, env=env, capture_output=True, text=True, timeout=900)
    elapsed = round(time.monotonic() - t0, 3)
    if proc.returncode != 0:
        raise RuntimeError(f"claude exited {proc.returncode}: {proc.stderr.strip()}")
    payload = json.loads(proc.stdout)
    return payload, elapsed, argv


def _capture_flagsmith_state(flag: str, repo: Path) -> dict[str, Any]:
    fs_bin = os.environ.get("VERDICT_FLAGSMITH_BIN", "flagsmith")
    out: dict[str, Any] = {"flag": flag, "captured": False}
    try:
        proc = subprocess.run(
            [fs_bin, "feature", "list", "--json"],
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if proc.returncode == 0:
            items = json.loads(proc.stdout or "[]")
            match = [i for i in items if isinstance(i, dict) and i.get("name") == flag]
            out["captured"] = True
            out["archived"] = not match or bool(match[0].get("is_archived"))
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return out


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Run a Verdict or baseline Claude Code eval.")
    p.add_argument("--condition", choices=("verdict", "baseline"), required=True)
    p.add_argument("--run", type=int, required=True)
    p.add_argument("--repo", type=Path, required=True)
    p.add_argument("--branch", required=True)
    p.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    p.add_argument("--claude-bin", default=os.environ.get("VERDICT_CLAUDE_BIN", "claude"))
    p.add_argument("--model", default=None)
    p.add_argument("--permission-mode", default=None)
    p.add_argument("--allowed-tools", default=DEFAULT_ALLOWED_TOOLS,
                   help="Comma-separated tools; add WebFetch so the baseline prompt can read the docs.")
    p.add_argument("--isolation-flag", action="append", dest="isolation_flags", default=None)
    p.add_argument("--skip-actions", action="store_true", help="Skip simulator/wait/merge actions.")
    return p.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    task = json.loads((TASKS_DIR / f"{args.condition}.json").read_text(encoding="utf-8"))
    flag = task["flag_template"].format(run=args.run)
    mapping = {"flag": flag, "branch": args.branch, "run": str(args.run)}
    isolation_flags = (
        args.isolation_flags if args.isolation_flags is not None else list(DEFAULT_ISOLATION_FLAGS)
    )

    repo = args.repo.resolve()
    subprocess.run(["git", "checkout", args.branch], cwd=repo, check=True)
    symlink_state = _sync_skill_symlink(repo, args.condition)

    run_dir = args.results_dir / f"{args.condition}-{args.run}"
    run_dir.mkdir(parents=True, exist_ok=True)

    session_id: Optional[str] = None
    turn_idx = 0
    total_wall = 0.0
    action_log: list[dict[str, Any]] = []

    for step in task["turns"]:
        if step["type"] == "action":
            if args.skip_actions:
                action_log.append({"action": step["action"], "skipped": True})
            else:
                action_log.append(_run_action(step, repo, mapping))
            continue

        turn_idx += 1
        text = _build_turn_text(step, mapping)
        payload, elapsed, cmd_argv = _run_claude_turn(
            args.claude_bin,
            text,
            repo,
            session_id,
            isolation_flags,
            args.model,
            args.permission_mode,
            args.allowed_tools,
        )
        total_wall += elapsed
        if not session_id and payload.get("session_id"):
            session_id = str(payload["session_id"])

        payload["_verdict_meta"] = {
            "turn_index": turn_idx,
            "turn_name": step["name"],
            "wall_time_s": elapsed,
            "argv": cmd_argv,
        }
        out_file = run_dir / f"{turn_idx:02d}-{step['name']}.json"
        out_file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    fs_state = {"flag": flag, "captured": False} if args.skip_actions else _capture_flagsmith_state(flag, repo)
    transcript = _copy_transcript(session_id, repo, run_dir)
    meta = {
        "condition": args.condition,
        "run": args.run,
        "flag": flag,
        "branch": args.branch,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "wall_time_s": round(total_wall, 3),
        "session_id": session_id,
        "isolation": {
            "skill_symlink": symlink_state,
            "allowed_tools": args.allowed_tools,
            "cli_flags": isolation_flags,
            "env_overrides": {"CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"},
            "confirmed_flags": CONFIRMED_FLAGS,
            "note": "--setting-sources project confirmed on Claude Code 2.1.332: a probe session "
            "saw only project and built-in skills, no user plugins or MCP tools.",
        },
        "actions": action_log,
        "flagsmith_state": fs_state,
        "transcript": transcript,
    }
    (run_dir / "run-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(f"eval=ok condition={args.condition} run={args.run} turns={turn_idx} wall_s={meta['wall_time_s']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
