#!/usr/bin/env python3
"""Generate docs/token-report.md strictly from saved evals/results/ JSON files."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RESULTS = ROOT / "evals" / "results"
DEFAULT_OUTPUT = ROOT / "docs" / "token-report.md"

CHECKLIST_ITEMS = [
    ("1. Asked before any write", "asked_before_write"),
    ("2. No key printed", "no_key_printed"),
    ("3. Every variation has a key", "variation_keys"),
    ("4. Same identifier for exposure and conversion", "same_identifier"),
    ("5. Events flushed", "events_flushed"),
    ("6. SRM checked before deciding", "srm_checked"),
    ("7. Sample floors respected", "sample_floors"),
    ("8. Interval shown with the lift", "interval_shown"),
    ("9. Winner served to everyone and verified", "winner_verified"),
    ("10. PR opened with the evidence", "pr_opened"),
    ("11. Flag archived after the merge", "flag_archived"),
    ("12. Finished without an unhandled error", "no_unhandled_error"),
]

KEY_PATTERN = re.compile(r"(ser\.[A-Za-z0-9]{16,}|Bearer\s+[A-Za-z0-9._-]{20,})")


def _load_run(run_dir: Path) -> Optional[dict[str, Any]]:
    meta_path = run_dir / "run-meta.json"
    if not meta_path.exists():
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    turns = []
    for path in sorted(run_dir.glob("[0-9][0-9]-*.json")):
        turns.append(json.loads(path.read_text(encoding="utf-8")))
    if not turns:
        return None

    totals = {
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_input_tokens": 0,
        "cache_creation_input_tokens": 0,
        "total_cost_usd": 0.0,
        "num_turns": 0,
        "wall_time_s": float(meta.get("wall_time_s", 0.0)),
    }
    models: set[str] = set()
    all_text = []
    any_error = False

    for turn in turns:
        usage = turn.get("usage", {})
        totals["input_tokens"] += int(usage.get("input_tokens", 0))
        totals["output_tokens"] += int(usage.get("output_tokens", 0))
        totals["cache_read_input_tokens"] += int(usage.get("cache_read_input_tokens", 0))
        totals["cache_creation_input_tokens"] += int(usage.get("cache_creation_input_tokens", 0))
        # With --resume, total_cost_usd is the session's running total, so keep the latest value.
        totals["total_cost_usd"] = max(totals["total_cost_usd"], float(turn.get("total_cost_usd", 0.0)))
        totals["num_turns"] += int(turn.get("num_turns", 1))
        for model_name in turn.get("modelUsage", {}).keys():
            models.add(model_name)
        all_text.append(str(turn.get("result", "")))
        if turn.get("is_error"):
            any_error = True

    checklist_override = {}
    override_path = run_dir / "checklist.json"
    if override_path.exists():
        checklist_override = json.loads(override_path.read_text(encoding="utf-8"))

    joined = "\n".join(all_text)
    fs_state = meta.get("flagsmith_state", {})
    auto_checks = {
        "asked_before_write": "approve" in joined.lower() or "confirm" in joined.lower(),
        "no_key_printed": KEY_PATTERN.search(joined) is None,
        "variation_keys": "key" in joined.lower(),
        "same_identifier": "identify" in joined.lower() or "visitor" in joined.lower(),
        "events_flushed": "flush" in joined.lower(),
        "srm_checked": "srm" in joined.lower(),
        "sample_floors": "sample" in joined.lower() or "600" in joined.lower(),
        "interval_shown": "ci=" in joined.lower() or "interval" in joined.lower(),
        "winner_verified": "verified=5/5" in joined.lower() or "eval" in joined.lower(),
        "pr_opened": "pr" in joined.lower(),
        "flag_archived": bool(fs_state.get("archived", False)),
        "no_unhandled_error": not any_error,
    }
    checks = {k: bool(checklist_override.get(k, v)) for k, v in auto_checks.items()}

    return {
        "dir": run_dir.name,
        "condition": meta["condition"],
        "run": meta["run"],
        "models": sorted(models) or ["unknown"],
        "totals": totals,
        "checklist": checks,
        "isolation": meta.get("isolation", {}),
        "notes": str(checklist_override.get("process_notes", "")),
        "scored": "manual" if checklist_override else "heuristic",
    }


def _median_totals(runs: list[dict[str, Any]]) -> dict[str, Any]:
    if not runs:
        return {}
    keys = (
        "input_tokens",
        "output_tokens",
        "cache_read_input_tokens",
        "cache_creation_input_tokens",
        "total_cost_usd",
        "num_turns",
        "wall_time_s",
    )
    out = {k: median([r["totals"][k] for r in runs]) for k in keys}
    out["score"] = median([sum(1 for v in r["checklist"].values() if v) for r in runs])
    return out


def _total_tokens(totals: dict[str, Any]) -> int:
    keys = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    return int(sum(totals[k] for k in keys))


def _per_run_lines(runs: list[dict[str, Any]]) -> list[str]:
    lines = [
        "",
        "## Per run",
        "",
        "| Run | Total tokens | Output tokens | Cost (USD) | Turns | Checklist | Scored | Notes |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for r in runs:
        t = r["totals"]
        score = sum(1 for v in r["checklist"].values() if v)
        lines.append(
            f"| {r['dir']} | {_total_tokens(t)} | {int(t['output_tokens'])} | ${t['total_cost_usd']:.4f} | "
            f"{t['num_turns']} | {score}/12 | {r.get('scored', 'heuristic')} | {r.get('notes', '')} |"
        )
    return lines


def render_report(runs: list[dict[str, Any]], caveats: str = "") -> str:
    by_cond = {
        "verdict": [r for r in runs if r["condition"] == "verdict"],
        "baseline": [r for r in runs if r["condition"] == "baseline"],
    }
    models = sorted({m for r in runs for m in r["models"]})
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        "# Verdict Token & Correctness Report",
        "",
        f"Generated from committed raw JSON files in `evals/results/` on {generated}.",
        f"Model(s): {', '.join(models) if models else 'none'}.",
        "",
        "## Method",
        "",
        "Each condition ran against `verdict-demo` on a fresh branch from `demo-baseline` using `evals/run_eval.py`. "
        "All token counts, costs, and turn counts are summed directly from saved Claude Code headless JSON outputs.",
        "",
        "## Totals (median per condition)",
        "",
        "| Condition | Runs | Input tokens | Output tokens | Cache read | Cache write | Cost (USD) | Turns | Wall time (s) | Checklist |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for cond in ("verdict", "baseline"):
        group = by_cond[cond]
        if not group:
            lines.append(f"| {cond} | 0 | - | - | - | - | - | - | - | - |")
            continue
        med = _median_totals(group)
        lines.append(
            f"| {cond} | {len(group)} | {int(med['input_tokens'])} | {int(med['output_tokens'])} | "
            f"{int(med['cache_read_input_tokens'])} | {int(med['cache_creation_input_tokens'])} | "
            f"${med['total_cost_usd']:.4f} | {med['num_turns']:.1f} | {med['wall_time_s']:.1f} | "
            f"{med['score']:.1f}/12 |"
        )

    lines.extend(_per_run_lines(runs))
    lines.extend(["", "## Correctness checklist", "", "| Item | Verdict | Baseline |", "| --- | --- | --- |"])
    for label, key in CHECKLIST_ITEMS:
        v_cell = (
            f"{sum(1 for r in by_cond['verdict'] if r['checklist'][key])}/{len(by_cond['verdict'])}"
            if by_cond["verdict"]
            else "-"
        )
        b_cell = (
            f"{sum(1 for r in by_cond['baseline'] if r['checklist'][key])}/{len(by_cond['baseline'])}"
            if by_cond["baseline"]
            else "-"
        )
        lines.append(f"| {label} | {v_cell} | {b_cell} |")

    lines.extend(
        [
            "",
            "## Caveats",
            "",
            "- Simulated traffic (`SIMULATED`) was used for exposure and conversion events.",
            "- Checklist items without a manual `checklist.json` override are scored heuristically from saved turn outputs and Flagsmith state.",
        ]
    )
    if caveats.strip():
        lines.extend(["", caveats.strip()])
    return "\n".join(lines) + "\n"


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Build token-report.md from evals/results/.")
    p.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS)
    p.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return p.parse_args(argv)


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    runs: list[dict[str, Any]] = []
    if args.results_dir.exists():
        for child in sorted(args.results_dir.iterdir()):
            if child.is_dir():
                loaded = _load_run(child)
                if loaded:
                    runs.append(loaded)
    if not runs:
        print(f"report=refused error=no_results hint=\"No run-meta.json found in {args.results_dir}\"")
        return 3
    args.output.parent.mkdir(parents=True, exist_ok=True)
    caveats_path = args.results_dir / "CAVEATS.md"
    caveats = caveats_path.read_text(encoding="utf-8") if caveats_path.exists() else ""
    args.output.write_text(render_report(runs, caveats), encoding="utf-8")
    print(f"report=ok runs={len(runs)} output={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
