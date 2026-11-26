"""Static wiring lint (7 checks) for JS/TS and Python experiment instrumentation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Optional

from verdict_lib import out, plan, state

SOURCE_EXTS = frozenset({".ts", ".tsx", ".js", ".jsx", ".py"})
SEMVER_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
EVENTS_ON_RE = re.compile(r"(enableEvents\s*:\s*true|enable_events\s*=\s*True)")
FLUSH_RE = re.compile(r"\b(flushEvents|flush_events)\s*\(|\.\s*close\s*\(")
UNSTABLE_ID_RE = re.compile(r"(identify|identifier\s*=)[^\n]{0,120}(randomUUID|uuid4|Math\.random)")
HARDCODED_KEY_RE = re.compile(
    r"""(ser\.[A-Za-z0-9_-]{12,}|(environmentID|environment_key)\s*[:=]\s*['"][A-Za-z0-9_-]{20,}['"])"""
)


class LintError(Exception):
    """Raised when one of the 7 wiring lint checks fails."""

    def __init__(self, code: str, hint: str, exit_code: int = out.EXIT_REFUSED) -> None:
        super().__init__(f"{code}: {hint}")
        self.code = code
        self.hint = hint
        self.exit_code = exit_code


def _version_tuple(spec: str) -> Optional[tuple[int, int, int]]:
    match = SEMVER_RE.search(spec)
    if not match:
        return None
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def _check_sdk_version(root: Path) -> None:
    pkg_json = root / "package.json"
    if pkg_json.is_file():
        data = json.loads(pkg_json.read_text(encoding="utf-8"))
        deps = {**(data.get("dependencies") or {}), **(data.get("devDependencies") or {})}
        for name, minimum in (("@flagsmith/flagsmith", (12, 4, 0)), ("@flagsmith/nodejs", (9, 1, 0))):
            if name in deps:
                ver = _version_tuple(str(deps[name]))
                if ver and ver >= minimum:
                    return
                raise LintError("sdk_version", f"{name} must be >= {'.'.join(map(str, minimum))}")
    req_txt = root / "requirements.txt"
    if req_txt.is_file():
        for line in req_txt.read_text(encoding="utf-8").splitlines():
            if line.strip().lower().startswith("flagsmith"):
                ver = _version_tuple(line)
                if ver is None or ver >= (6, 3, 0):
                    return
                raise LintError("sdk_version", "Python flagsmith SDK must be >= 6.3.0")
    raise LintError("sdk_missing", "No supported Flagsmith SDK found in package.json or requirements.txt")


def _collect_files(root: Path, paths: Optional[list[str]], plan_data: dict[str, Any]) -> list[Path]:
    roots: list[Path] = []
    if paths:
        roots = [root / p for p in paths]
    else:
        for loc in (plan_data.get("code_locations") or {}).values():
            if loc:
                p = root / str(loc)
                roots.append(p.parent if p.suffix else p)
        for default_dir in ("src", "app"):
            if (root / default_dir).is_dir():
                roots.append(root / default_dir)
    seen: set[Path] = set()
    files: list[Path] = []
    for base in roots:
        if base.is_file() and base.suffix in SOURCE_EXTS:
            seen.add(base)
        elif base.is_dir():
            for fp in sorted(base.rglob("*")):
                if fp.is_file() and fp.suffix in SOURCE_EXTS and "node_modules" not in fp.parts:
                    seen.add(fp)
    files.extend(sorted(seen))
    return files


def _check_event_and_flag(
    root: Path, files: list[Path], flag: str, events: list[str]
) -> None:
    flag_re = re.compile(rf"""(useExperiment|getExperimentFlag|get_experiment_flag)\s*\(\s*['"]{re.escape(flag)}['"]""")
    found_flag = False
    found_events: set[str] = set()
    for fp in files:
        text = fp.read_text(encoding="utf-8", errors="ignore")
        if flag_re.search(text):
            found_flag = True
        for lineno, line in enumerate(text.splitlines(), 1):
            for ev in events:
                exact_re = re.compile(rf"""(trackEvent|track_event)\s*\(\s*['"]{re.escape(ev)}['"]""")
                ci_re = re.compile(r"""(trackEvent|track_event)\s*\(\s*['"]([^'"]+)['"]""")
                if exact_re.search(line):
                    found_events.add(ev)
                else:
                    m = ci_re.search(line)
                    if m and m.group(2).lower() == ev.lower() and m.group(2) != ev:
                        rel = fp.relative_to(root)
                        raise LintError("event_case_mismatch", f"{rel}:{lineno} uses '{m.group(2)}' instead of '{ev}'")
    if not found_flag:
        raise LintError("missing_flag_read", f"No useExperiment/getExperimentFlag call found for '{flag}'")
    missing = [ev for ev in events if ev not in found_events]
    if missing:
        raise LintError("missing_event_track", f"No trackEvent/track_event call found for '{missing[0]}'")


def _check_init_flush_id_keys(root: Path, files: list[Path]) -> None:
    has_events_on = False
    has_flush = False
    for fp in files:
        text = fp.read_text(encoding="utf-8", errors="ignore")
        if EVENTS_ON_RE.search(text):
            has_events_on = True
        if FLUSH_RE.search(text):
            has_flush = True
        for lineno, line in enumerate(text.splitlines(), 1):
            rel = fp.relative_to(root)
            if UNSTABLE_ID_RE.search(line):
                raise LintError("unstable_id", f"{rel}:{lineno} passes a random ID directly to identify")
            if HARDCODED_KEY_RE.search(line):
                raise LintError("hardcoded_key", f"{rel}:{lineno} contains a hardcoded Flagsmith key literal")
    if not has_events_on:
        raise LintError("events_disabled", "No enableEvents: true or enable_events=True found in SDK init")
    if not has_flush:
        raise LintError("missing_flush", "No flushEvents(), flush_events(), or close() call found")


def run_lint(root: Path, flag: str, paths: Optional[list[str]] = None) -> dict[str, Any]:
    """Run all 7 static wiring checks and record lint_passed in state.json."""
    st = state.require_state(root, flag, ("provisioned", "instrumented", "running"))
    plan_data = plan.load_plan(root, flag)
    _check_sdk_version(root)
    files = _collect_files(root, paths, plan_data)
    if not files:
        raise LintError("no_source_files", "No JS/TS/Python files found to lint")
    events = [plan_data["goal_metric"]["event"]]
    _check_init_flush_id_keys(root, files)
    _check_event_and_flag(root, files, flag, events)
    st["lint_passed"] = True
    state.save_state(root, flag, st)
    return {"checks": 7, "warnings": 0, "files": len(files)}
