"""Phase 4 TDD tests for readout gates, 5-line output, throttle guard, and ETA."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from verdict_lib import plan, readout, state

ROOT = Path(__file__).resolve().parent.parent
READOUT_FIXTURES = ROOT / "tests" / "fixtures" / "readouts"
ASSETS_DIR = ROOT / "skills" / "flagsmith-experiment" / "assets"


def _make_plan(expected_dir: str = "increase", with_guardrail: bool = False, min_arm: int = 600) -> dict[str, Any]:
    data = json.loads((ASSETS_DIR / "plan.example.json").read_text(encoding="utf-8"))
    data["goal_metric"]["expected_direction"] = expected_dir
    data["min_identities_per_arm"] = min_arm
    if with_guardrail:
        data["guardrails"] = [
            {
                "name": "Error rate",
                "event": "checkout_failed",
                "aggregation": "occurrence",
                "direction": "down",
                "expected_direction": "not_increase",
            }
        ]
    return data


@pytest.mark.parametrize(
    ("fixture_name", "expected_verdict", "expected_dir", "with_guardrail", "min_arm", "next_substr"),
    [
        ("01-results-null.json", "WAITING", "increase", False, 600, "refresh"),
        ("02-srm.json", "STOP_SRM", "increase", False, 600, "troubleshooting"),
        ("03-zero-exposures.json", "STOP_WIRING", "increase", False, 600, "lint"),
        ("04-excluded-high.json", "STOP_WIRING", "increase", False, 600, "lint"),
        ("05-under-50-identities.json", "COLLECTING", "increase", False, 600, "wait"),
        ("06-under-5-conversions.json", "COLLECTING", "increase", False, 600, "wait"),
        ("07-inference-null.json", "COLLECTING", "increase", False, 600, "wait"),
        ("08-below-plan-target.json", "COLLECTING", "increase", False, 600, "wait"),
        ("09-guardrail-losing.json", "HOLD_GUARDRAIL", "increase", True, 600, "abort"),
        ("10-ship.json", "SHIP", "increase", False, 600, "approve ship"),
        ("11-leaning.json", "LEANING", "increase", False, 600, "keep running"),
        ("12-keep-control.json", "KEEP_CONTROL", "increase", False, 600, "approve ship"),
        ("13-inconclusive-below-target.json", "COLLECTING", "increase", False, 600, "wait"),
        ("14-inconclusive-at-target.json", "INCONCLUSIVE", "increase", False, 600, "abort"),
        ("15-lower-is-better-ship.json", "SHIP", "decrease", False, 600, "approve ship"),
    ],
)
def test_readout_gates_all_fixtures(
    fixture_name: str,
    expected_verdict: str,
    expected_dir: str,
    with_guardrail: bool,
    min_arm: int,
    next_substr: str,
) -> None:
    fx = json.loads((READOUT_FIXTURES / fixture_name).read_text(encoding="utf-8"))
    plan_data = _make_plan(expected_dir=expected_dir, with_guardrail=with_guardrail, min_arm=min_arm)
    ids = {"goal_metric": 6, "guardrails": [9] if with_guardrail else []}
    result = readout.evaluate_readout(fx["results"], fx["exposures"], plan_data, ids)
    assert result["verdict"] == expected_verdict
    assert next_substr in result["next"].lower()

    lines = readout.format_readout_lines(result, source="SIMULATED(seed=42)", lint_waived=False)
    assert len(lines) == 5
    assert lines[0].startswith(f"readout=ok verdict={expected_verdict}")
    assert "source=SIMULATED(seed=42)" in lines[4]


def test_run_readout_transitions_to_decided_and_respects_throttle(
    tmp_path: Path, fake_cli: Any
) -> None:
    pdir = tmp_path / ".verdict" / "checkout_cta"
    pdir.mkdir(parents=True)
    plan_data = _make_plan()
    (pdir / "plan.json").write_text(json.dumps(plan_data), encoding="utf-8")
    plan.run_plan(tmp_path, "checkout_cta")
    state.save_state(
        tmp_path,
        "checkout_cta",
        {
            "state": "running",
            "environment": "Development",
            "lint_waived": True,
            "ids": {"environment_key": "devkey", "experiment": 6, "goal_metric": 6, "guardrails": []},
        },
    )
    (pdir / "traffic.json").write_text(json.dumps({"source": "SIMULATED", "seed": 42}), encoding="utf-8")
    fx = json.loads((READOUT_FIXTURES / "10-ship.json").read_text(encoding="utf-8"))
    log_file = fake_cli(
        [
            {"match": ["api", "re:exposures/refresh/$", "-X", "POST"], "stdout": "{}"},
            {"match": ["api", "re:results/refresh/$", "-X", "POST"], "stdout": "{}"},
            {"match": ["api", "re:results/$"], "stdout": json.dumps(fx["results"])},
            {"match": ["api", "re:exposures/$"], "stdout": json.dumps(fx["exposures"])},
        ]
    )
    lines = readout.run_readout(tmp_path, "checkout_cta", poll_interval=0.0, max_wait=0.0)
    assert len(lines) == 5
    assert "verdict=SHIP" in lines[0]
    assert "lint=waived" in lines[4]
    assert state.load_state(tmp_path, "checkout_cta")["state"] == "decided"

    # Immediate second call must NOT hit refresh endpoints again
    calls_before = len(log_file.read_text(encoding="utf-8").splitlines())
    lines2 = readout.run_readout(tmp_path, "checkout_cta", poll_interval=0.0, max_wait=0.0)
    calls_after = [json.loads(x)["argv"] for x in log_file.read_text(encoding="utf-8").splitlines()[calls_before:]]
    assert not any("refresh" in " ".join(c) for c in calls_after)
    assert len(lines2) == 5
