"""Phase 5 TDD tests for ship, abort, refs, pr-body, and archive."""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path
from typing import Any, Callable

import pytest
from verdict_lib import approvals, cleanup, cli, out, plan, ship, state

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "tests" / "fixtures" / "api"
ASSETS_DIR = ROOT / "skills" / "flagsmith-experiment" / "assets"


def _seed_decided(
    tmp_path: Path,
    flag: str = "checkout_cta",
    verdict: str = "SHIP",
    variant: str = "trial",
    age_seconds: float = 10.0,
) -> tuple[Path, str]:
    repo = tmp_path / "app"
    repo.mkdir(exist_ok=True)
    data = json.loads((ASSETS_DIR / "plan.example.json").read_text(encoding="utf-8"))
    data["flag"] = flag
    pdir = repo / ".verdict" / flag
    (pdir / "readouts").mkdir(parents=True, exist_ok=True)
    (pdir / "plan.json").write_text(json.dumps(data), encoding="utf-8")
    plan.run_plan(repo, flag)
    ro_id = "20261126T105000Z"
    ro = {
        "id": ro_id,
        "verdict": verdict,
        "variant": variant,
        "timestamp_epoch": time.time() - age_seconds,
        "as_of": "2026-11-26T10:50:00Z",
        "source": "SIMULATED(seed=42)",
        "srm_p": 0.42,
        "excluded": 0,
        "exposures": {"control": 640, "trial": 660},
        "target": 600,
        "smallest_arm": 640,
        "guardrails": "ok",
        "stats": {"chance_to_win": 0.99, "lift": 0.35, "ci_low": 0.10, "ci_high": 0.60},
    }
    (pdir / "readouts" / f"{ro_id}.json").write_text(json.dumps(ro), encoding="utf-8")
    state.save_state(
        repo,
        flag,
        {
            "state": "decided",
            "environment": "Development",
            "last_readout": ro_id,
            "last_verdict": verdict,
            "last_variant": variant,
            "ids": {
                "environment_key": "devkey",
                "environment_name": "Development",
                "feature": 7,
                "experiment": 6,
                "variants": {"trial": 6},
                "goal_metric": 6,
            },
        },
    )
    return repo, ro_id


def test_ship_happy_path_and_refusals(
    tmp_path: Path, fake_cli: Callable[[list[dict[str, Any]]], Path]
) -> None:
    repo, ro_id = _seed_decided(tmp_path)
    # Wrong readout approval -> refused
    bad_sha = approvals.hash_ship_decision(6, "trial", "old-readout")
    approvals.record_soft(repo, "checkout_cta", "ship", bad_sha, quote="ship it")
    fake_cli([{"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")}])
    with pytest.raises(approvals.ApprovalError) as exc_appr:
        ship.run_ship(repo, "checkout_cta")
    assert exc_appr.value.code == "approval_required"

    # Matching approval + complete + 5/5 probes -> shipped
    good_sha = approvals.hash_ship_decision(6, "trial", ro_id)
    approvals.record_soft(repo, "checkout_cta", "ship", good_sha, quote="ship it")
    fake_cli(
        [
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {"match": ["api", "re:experiments/6/complete/$", "-X", "POST"], "fixture": str(API_DIR / "25-experiment-complete-variant.json")},
            {"match": ["api", "re:experiments/6/$"], "fixture": str(API_DIR / "26-experiment-get-completed.json")},
            {"match": ["eval", "checkout_cta"], "stdout": '{"name":"checkout_cta","enabled":true,"value":"trial","reason":"STATIC"}'},
        ]
    )
    res = ship.run_ship(repo, "checkout_cta")
    assert res["decision"] == "variant:trial"
    assert res["verified"] == "5/5"
    assert state.load_state(repo, "checkout_cta")["state"] == "shipped"


def test_ship_refuses_stale_readout(tmp_path: Path, fake_cli: Any) -> None:
    repo, ro_id = _seed_decided(tmp_path, age_seconds=2000.0)
    sha = approvals.hash_ship_decision(6, "trial", ro_id)
    approvals.record_soft(repo, "checkout_cta", "ship", sha, quote="ship it")
    fake_cli([{"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")}])
    with pytest.raises(state.StateError) as exc:
        ship.run_ship(repo, "checkout_cta")
    assert exc.value.code == "stale_readout"


def test_ship_verification_mismatch_and_old_server_fallback(
    tmp_path: Path, fake_cli: Callable[[list[dict[str, Any]]], Path]
) -> None:
    # New server (2.295.2) with wrong eval -> exit 5
    repo, ro_id = _seed_decided(tmp_path)
    sha = approvals.hash_ship_decision(6, "trial", ro_id)
    approvals.record_soft(repo, "checkout_cta", "ship", sha, quote="ship it")
    fake_cli(
        [
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {"match": ["api", "re:experiments/6/complete/$", "-X", "POST"], "fixture": str(API_DIR / "25-experiment-complete-variant.json")},
            {"match": ["api", "re:experiments/6/$"], "fixture": str(API_DIR / "26-experiment-get-completed.json")},
            {"match": ["eval", "checkout_cta"], "stdout": '{"name":"checkout_cta","enabled":true,"value":"control","reason":"STATIC"}'},
            {"match": ["api", "version/"], "fixture": str(API_DIR / "06-server-version-api.json")},
        ]
    )
    with pytest.raises(cli.FlagsmithError) as exc:
        ship.run_ship(repo, "checkout_cta")
    assert exc.value.exit_code == out.EXIT_VERIFY

    # Old server (2.290.0) triggers flag update --weight fallback
    log_file = fake_cli(
        [
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {"match": ["api", "re:experiments/6/complete/$", "-X", "POST"], "fixture": str(API_DIR / "25-experiment-complete-variant.json")},
            {"match": ["api", "re:experiments/6/$"], "fixture": str(API_DIR / "26-experiment-get-completed.json")},
            {"match": ["eval", "checkout_cta"], "stdout": '{"name":"checkout_cta","enabled":true,"value":"control","reason":"STATIC"}'},
            {"match": ["api", "version/"], "stdout": '{"image_tag":"2.290.0","experimentation_enabled":true}'},
            {"match": ["flag", "update"], "stdout": '{"feature":"checkout_cta"}'},
        ]
    )
    with pytest.raises(cli.FlagsmithError):
        ship.run_ship(repo, "checkout_cta")
    calls = [json.loads(line)["argv"] for line in log_file.read_text(encoding="utf-8").splitlines()]
    assert any("flag" in c and "update" in c and "--weight" in c and "trial=100" in c for c in calls)


def test_abort_happy_and_wrong_state(tmp_path: Path, fake_cli: Any) -> None:
    repo, _ = _seed_decided(tmp_path)
    fake_cli(
        [
            {"match": ["api", "re:experiments/6/complete/$", "-X", "POST"], "fixture": str(API_DIR / "29-experiment-complete-control.json")},
            {"match": ["eval", "checkout_cta"], "fixture": str(API_DIR / "30-eval-after-abort.json")},
        ]
    )
    res = ship.run_abort(repo, "checkout_cta", to="control", reason="drill", quote="Approved abort.")
    assert res["decision"] == "control"
    assert res["verified"] == "5/5"
    assert state.load_state(repo, "checkout_cta")["state"] == "aborted"

    # Aborting again from aborted state must refuse
    with pytest.raises(state.StateError):
        ship.run_abort(repo, "checkout_cta", to="control", reason="again", quote="Approved.")


def test_refs_pr_body_and_archive_refusal(tmp_path: Path, fake_cli: Any) -> None:
    repo, _ = _seed_decided(tmp_path)
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", "-q", str(origin)], check=True)
    subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=str(repo), check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(repo), check=True)
    subprocess.run(["git", "remote", "add", "origin", str(origin)], cwd=str(repo), check=True)
    (repo / "src").mkdir()
    (repo / "src" / "app.ts").write_text("const x = useExperiment('checkout_cta');\n", encoding="utf-8")
    subprocess.run(["git", "add", "src/app.ts"], cwd=str(repo), check=True)
    subprocess.run(["git", "commit", "-q", "-m", "add flag"], cwd=str(repo), check=True)
    subprocess.run(["git", "push", "-q", "-u", "origin", "HEAD:main"], cwd=str(repo), check=True)

    # refs finds src/app.ts and excludes .verdict/
    lines = cleanup.run_refs(repo, "checkout_cta")
    assert any("src/app.ts:1" in line for line in lines)
    assert not any(".verdict/" in line for line in lines)

    # pr-body renders cleanly from shipped state
    state.transition(repo, "checkout_cta", "shipped")
    pr_path = cleanup.run_pr_body(repo, "checkout_cta")
    assert pr_path.is_file()
    body = pr_path.read_text(encoding="utf-8")
    assert "SIMULATED(seed=42)" in body
    assert "checkout_cta" in body

    # archive refuses while flag still exists on origin/main
    with pytest.raises(cleanup.CleanupError) as exc_ref:
        cleanup.run_archive(repo, "checkout_cta", branch="main")
    assert exc_ref.value.code == "refs_remain"
    assert "src/app.ts:1" in exc_ref.value.hint

    # remove flag from code, commit, push -> archive succeeds
    (repo / "src" / "app.ts").write_text("const x = 'trial';\n", encoding="utf-8")
    subprocess.run(["git", "add", "src/app.ts"], cwd=str(repo), check=True)
    subprocess.run(["git", "commit", "-q", "-m", "remove flag"], cwd=str(repo), check=True)
    subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=str(repo), check=True)

    arch_sha = approvals.hash_json({"archive": "checkout_cta", "feature": 7})
    approvals.record_soft(repo, "checkout_cta", "archive", arch_sha, quote="Approved archive.")
    fake_cli(
        [
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {"match": ["feature", "update", "checkout_cta", "--archive"], "fixture": str(API_DIR / "33-feature-archive.json")},
            {"match": ["feature", "list"], "stdout": '[{"id":2,"name":"other_flag"}]'},
        ]
    )
    res = cleanup.run_archive(repo, "checkout_cta", branch="main")
    assert res["archived"] == "true"
    assert state.load_state(repo, "checkout_cta")["state"] == "archived"
