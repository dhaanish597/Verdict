"""Phase 2 TDD tests for preflight, plan validation, and verdict.py CLI."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import pytest
from verdict_lib import plan as plan_mod

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "tests" / "fixtures" / "api"
ASSETS_DIR = ROOT / "skills" / "flagsmith-experiment" / "assets"
VERDICT_SCRIPT = ROOT / "skills" / "flagsmith-experiment" / "scripts" / "verdict.py"


def test_plan_validates_and_renders(tmp_path: Path) -> None:
    example = json.loads((ASSETS_DIR / "plan.example.json").read_text(encoding="utf-8"))
    plan_dir = tmp_path / ".verdict" / "checkout_cta"
    plan_dir.mkdir(parents=True)
    (plan_dir / "plan.json").write_text(json.dumps(example), encoding="utf-8")

    sha, md_path = plan_mod.run_plan(tmp_path, "checkout_cta")
    assert len(sha) == 64
    assert md_path.is_file()
    md = md_path.read_text(encoding="utf-8")
    assert "checkout_cta" in md
    assert sha[:12] in md


def test_plan_rejects_bad_split_and_bad_control(tmp_path: Path) -> None:
    example = json.loads((ASSETS_DIR / "plan.example.json").read_text(encoding="utf-8"))
    example["split"] = {"control": 40, "trial": 40}
    with pytest.raises(plan_mod.PlanError):
        plan_mod.validate_plan(example, "checkout_cta")

    example["split"] = {"control": 50, "trial": 50}
    example["variations"][0]["key"] = "not_control"
    with pytest.raises(plan_mod.PlanError):
        plan_mod.validate_plan(example, "checkout_cta")


def test_verdict_cli_preflight_and_status(
    tmp_path: Path,
    fake_cli: Callable[[list[dict[str, Any]]], Path],
) -> None:
    fake_cli(
        [
            {"match": ["--version"], "stdout": "flagsmith version v2.0.0\n"},
            {"match": ["auth", "status"], "fixture": str(API_DIR / "02-auth-status.json")},
            {"match": ["config"], "fixture": str(API_DIR / "03-config.json")},
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {
                "match": ["api", "re:warehouse-connections/$"],
                "fixture": str(API_DIR / "04-warehouse-connections.json"),
            },
            {"match": ["api", "version/"], "fixture": str(API_DIR / "06-server-version-api.json")},
        ]
    )
    proc = subprocess.run(
        [sys.executable, str(VERDICT_SCRIPT), "preflight"],
        cwd=str(tmp_path),
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert len(lines) <= 6
    assert lines[0].startswith("preflight=ok")
    assert "cli=2.0.0" in lines[0]
    assert "server=2.295.2" in lines[0]
    assert "class=dev" in lines[0]
    assert "warehouse=connected" in lines[0]
