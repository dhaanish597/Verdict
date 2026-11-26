"""Phase 1 scaffold smoke tests."""

from __future__ import annotations

from pathlib import Path


def test_skill_scaffold_exists() -> None:
    root = Path(__file__).resolve().parent.parent
    skill_dir = root / "skills" / "flagsmith-experiment"
    assert (skill_dir / "SKILL.md").is_file()
    assert (skill_dir / "scripts" / "verdict.py").is_file()
    assert (skill_dir / "assets" / "plan.example.json").is_file()
