"""Shared pytest fixtures for Verdict offline tests."""

from __future__ import annotations

import json
import stat
from pathlib import Path
from typing import Any, Callable

import pytest

ROOT = Path(__file__).resolve().parent.parent
FAKE_BIN = ROOT / "tests" / "fake_flagsmith" / "flagsmith"
API_FIXTURES = ROOT / "tests" / "fixtures" / "api"


@pytest.fixture()
def fake_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Callable[[list[dict[str, Any]]], Path]:
    """Configure VERDICT_FLAGSMITH_BIN to point to the fake CLI with custom rules."""
    FAKE_BIN.chmod(FAKE_BIN.stat().st_mode | stat.S_IXUSR)
    rules_file = tmp_path / "fake_rules.json"
    log_file = tmp_path / "fake_log.jsonl"
    monkeypatch.setenv("VERDICT_FLAGSMITH_BIN", str(FAKE_BIN))
    monkeypatch.setenv("FAKE_FLAGSMITH_RULES", str(rules_file))
    monkeypatch.setenv("FAKE_FLAGSMITH_LOG", str(log_file))

    def _set_rules(rules: list[dict[str, Any]]) -> Path:
        rules_file.write_text(json.dumps(rules), encoding="utf-8")
        return log_file

    return _set_rules


def read_cli_log(log_file: Path) -> list[dict[str, Any]]:
    if not log_file.is_file():
        return []
    return [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines() if line]
