#!/usr/bin/env python3
"""Enforce Verdict file/function size limits and banned demo names in skills/."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
MAX_FILE_LINES = 250
MAX_FUNC_LINES = 40
BANNED_NAMES = ("pricing", "signup_started", "trial_14d", "pricing_cta")


def check_python_file(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if len(lines) > MAX_FILE_LINES:
        errors.append(f"{path.relative_to(ROOT)}: {len(lines)} lines (max {MAX_FILE_LINES})")
    tree = ast.parse(text, filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = getattr(node, "end_lineno", node.lineno)
            length = end - node.lineno + 1
            if length > MAX_FUNC_LINES:
                errors.append(
                    f"{path.relative_to(ROOT)}:{node.lineno} {node.name}(): "
                    f"{length} lines (max {MAX_FUNC_LINES})"
                )
    return errors


def check_banned_names(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8", errors="ignore").lower()
    for banned in BANNED_NAMES:
        if banned in text:
            errors.append(f"{path.relative_to(ROOT)}: contains banned demo name '{banned}'")
    return errors


def main() -> int:
    errors: list[str] = []
    if not SKILLS_DIR.exists():
        print("skills/ directory not found", file=sys.stderr)
        return 1
    for path in sorted(SKILLS_DIR.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:
            continue
        errors.extend(check_banned_names(path))
        if path.suffix == ".py":
            errors.extend(check_python_file(path))
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print("OK: size limits and banned-name checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
