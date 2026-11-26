"""Phase 3 TDD tests for provision, lint, waiver, and launch."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Callable

import pytest
from verdict_lib import approvals, cli, launch, lint, plan, provision, state

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "tests" / "fixtures" / "api"
ASSETS_DIR = ROOT / "skills" / "flagsmith-experiment" / "assets"


def _setup_planned(tmp_path: Path, flag: str = "checkout_cta", env: str = "Development") -> dict[str, Any]:
    data = json.loads((ASSETS_DIR / "plan.example.json").read_text(encoding="utf-8"))
    data["flag"] = flag
    data["environment"] = env
    pdir = tmp_path / ".verdict" / flag
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "plan.json").write_text(json.dumps(data), encoding="utf-8")
    sha, _ = plan.run_plan(tmp_path, flag)
    approvals.record_soft(tmp_path, flag, "plan", sha, quote="Approved.")
    state.transition(tmp_path, flag, "planned")
    return data


def _init_git(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=str(tmp_path), check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=str(tmp_path), check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(tmp_path), check=True)
    (tmp_path / "README.md").write_text("demo\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=str(tmp_path), check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(tmp_path), check=True)


def _write_good_app(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": {"@flagsmith/flagsmith": "^12.6.0"}}),
        encoding="utf-8",
    )
    src = tmp_path / "src"
    (src / "components").mkdir(parents=True, exist_ok=True)
    (src / "main.tsx").write_text(
        "flagsmith.init({ environmentID: import.meta.env.VITE_KEY, enableEvents: true });\n"
        "flagsmith.identify(getVisitorId());\n"
        "window.addEventListener('pagehide', () => flagsmith.flushEvents());\n",
        encoding="utf-8",
    )
    (src / "components" / "PlanCard.tsx").write_text(
        "const exp = useExperiment('checkout_cta');\n"
        "function onClick() { flagsmith.trackEvent('checkout_started'); }\n",
        encoding="utf-8",
    )


def test_provision_happy_and_idempotent(
    tmp_path: Path, fake_cli: Callable[[list[dict[str, Any]]], Path]
) -> None:
    _setup_planned(tmp_path)
    fake_cli(
        [
            {"match": ["config"], "fixture": str(API_DIR / "03-config.json")},
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {"match": ["feature", "get"], "fixture": str(API_DIR / "09-feature-get.json")},
            {"match": ["api", "re:experiment-metrics/$", "-X", "POST"], "fixture": str(API_DIR / "10-metric-create.json")},
            {"match": ["api", "re:experiment-metrics/$"], "stdout": "[]"},
            {"match": ["api", "re:experiments/$", "-X", "POST"], "fixture": str(API_DIR / "11-experiment-create.json")},
            {"match": ["api", "re:experiments/$"], "stdout": "[]"},
        ]
    )
    res = provision.run_provision(tmp_path, "checkout_cta")
    assert res["feature"] == 7
    assert res["metric"] == 6
    assert res["experiment"] == 6
    assert state.load_state(tmp_path, "checkout_cta")["state"] == "provisioned"

    res2 = provision.run_provision(tmp_path, "checkout_cta")
    assert res2["experiment"] == 6


def test_provision_refuses_prod_without_hard_approval(
    tmp_path: Path, fake_cli: Callable[[list[dict[str, Any]]], Path]
) -> None:
    _setup_planned(tmp_path, env="Production")
    fake_cli(
        [
            {"match": ["config"], "fixture": str(API_DIR / "03-config.json")},
            {"match": ["environment", "get"], "fixture": str(API_DIR / "24-environment-prod.json")},
        ]
    )
    with pytest.raises(approvals.ApprovalError) as exc:
        provision.run_provision(tmp_path, "checkout_cta")
    assert exc.value.code == "approval_required"


def test_provision_surfaces_409_active_experiment(
    tmp_path: Path, fake_cli: Callable[[list[dict[str, Any]]], Path]
) -> None:
    _setup_planned(tmp_path)
    fake_cli(
        [
            {"match": ["config"], "fixture": str(API_DIR / "03-config.json")},
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {"match": ["feature", "get"], "fixture": str(API_DIR / "09-feature-get.json")},
            {"match": ["api", "re:experiment-metrics/$", "-X", "POST"], "fixture": str(API_DIR / "10-metric-create.json")},
            {"match": ["api", "re:experiment-metrics/$"], "stdout": "[]"},
            {
                "match": ["api", "re:experiments/$", "-X", "POST"],
                "exit_code": 1,
                "stderr": '{"detail":"An active experiment already exists for this feature."}',
            },
            {"match": ["api", "re:experiments/$"], "stdout": "[]"},
        ]
    )
    with pytest.raises(cli.FlagsmithError) as exc:
        provision.run_provision(tmp_path, "checkout_cta")
    assert exc.value.code == "experiment_exists"


def test_lint_passes_and_catches_seeded_mistakes(tmp_path: Path) -> None:
    _setup_planned(tmp_path)
    state.transition(tmp_path, "checkout_cta", "provisioned")
    _write_good_app(tmp_path)

    res = lint.run_lint(tmp_path, "checkout_cta")
    assert res["checks"] == 7

    # Case-mismatched event
    card = tmp_path / "src" / "components" / "PlanCard.tsx"
    card.write_text(
        "const exp = useExperiment('checkout_cta');\n"
        "function onClick() { flagsmith.trackEvent('Checkout_Started'); }\n",
        encoding="utf-8",
    )
    with pytest.raises(lint.LintError) as exc_case:
        lint.run_lint(tmp_path, "checkout_cta")
    assert "PlanCard.tsx:2" in exc_case.value.hint

    # Random UUID in identify
    _write_good_app(tmp_path)
    main_tsx = tmp_path / "src" / "main.tsx"
    main_tsx.write_text(
        "flagsmith.init({ environmentID: import.meta.env.VITE_KEY, enableEvents: true });\n"
        "flagsmith.identify(crypto.randomUUID());\n"
        "window.addEventListener('pagehide', () => flagsmith.flushEvents());\n",
        encoding="utf-8",
    )
    with pytest.raises(lint.LintError) as exc_rand:
        lint.run_lint(tmp_path, "checkout_cta")
    assert "unstable_id" == exc_rand.value.code

    # Missing flush
    _write_good_app(tmp_path)
    main_tsx.write_text(
        "flagsmith.init({ environmentID: import.meta.env.VITE_KEY, enableEvents: true });\n"
        "flagsmith.identify(getVisitorId());\n",
        encoding="utf-8",
    )
    with pytest.raises(lint.LintError) as exc_flush:
        lint.run_lint(tmp_path, "checkout_cta")
    assert exc_flush.value.code == "missing_flush"

    # Hardcoded key
    _write_good_app(tmp_path)
    main_tsx.write_text(
        "flagsmith.init({ environmentID: 'ser.AbCdEfGhIjKlMnOpQrStUvWx', enableEvents: true });\n"
        "flagsmith.identify(getVisitorId());\n"
        "window.addEventListener('pagehide', () => flagsmith.flushEvents());\n",
        encoding="utf-8",
    )
    with pytest.raises(lint.LintError) as exc_key:
        lint.run_lint(tmp_path, "checkout_cta")
    assert exc_key.value.code == "hardcoded_key"


def test_launch_sets_weights_verifies_and_refuses_dirty_tree(
    tmp_path: Path, fake_cli: Callable[[list[dict[str, Any]]], Path]
) -> None:
    repo = tmp_path / "app"
    repo.mkdir()
    _init_git(repo)
    _setup_planned(repo)
    state.transition(
        repo,
        "checkout_cta",
        "provisioned",
        ids={"feature": 7, "experiment": 6, "variants": {"trial": 6}, "environment_key": "devkey"},
        lint_passed=True,
    )
    _write_good_app(repo)
    diff_sha = approvals.hash_worktree(repo)
    approvals.record_soft(repo, "checkout_cta", "diff", diff_sha, quote="Approved diff.")

    # Mutate tree after approval -> must refuse
    (repo / "src" / "extra.ts").write_text("export const x = 1;\n", encoding="utf-8")
    fake_cli(
        [
            {"match": ["config"], "fixture": str(API_DIR / "03-config.json")},
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
        ]
    )
    with pytest.raises(approvals.ApprovalError) as exc_dirty:
        launch.run_launch(repo, "checkout_cta")
    assert exc_dirty.value.code == "diff_changed"

    # Re-approve updated diff and launch
    diff_sha2 = approvals.hash_worktree(repo)
    approvals.record_soft(repo, "checkout_cta", "diff", diff_sha2, quote="Approved diff 2.")
    log_file = fake_cli(
        [
            {"match": ["config"], "fixture": str(API_DIR / "03-config.json")},
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {"match": ["flag", "update"], "stdout": '{"feature":"checkout_cta","variants":[{"key":"trial","weight":50}]}'},
            {"match": ["flag", "get"], "stdout": '{"feature":"checkout_cta","variants":[{"key":"trial","weight":50}]}'},
            {"match": ["api", "re:experiments/6/start/$", "-X", "POST"], "fixture": str(API_DIR / "14-experiment-start.json")},
            {"match": ["api", "re:experiments/6/$"], "fixture": str(API_DIR / "14-experiment-start.json")},
        ]
    )
    res = launch.run_launch(repo, "checkout_cta")
    assert res["status"] == "running"
    assert state.load_state(repo, "checkout_cta")["state"] == "running"
    calls = [json.loads(line)["argv"] for line in log_file.read_text(encoding="utf-8").splitlines()]
    assert any("flag" in c and "--weight" in c and "trial=50" in c and "--yes" in c for c in calls)


def test_launch_rolls_back_weights_on_start_failure_and_refuses_partial_rollout(
    tmp_path: Path, fake_cli: Callable[[list[dict[str, Any]]], Path]
) -> None:
    repo = tmp_path / "app"
    repo.mkdir()
    _setup_planned(repo)
    approvals.record_soft(repo, "checkout_cta", "waiver", "w", quote="sim drill")
    state.transition(
        repo,
        "checkout_cta",
        "provisioned",
        ids={"feature": 7, "experiment": 6, "variants": {"trial": 6}, "environment_key": "devkey"},
        lint_waived=True,
    )
    log_file = fake_cli(
        [
            {"match": ["config"], "fixture": str(API_DIR / "03-config.json")},
            {"match": ["environment", "get"], "fixture": str(API_DIR / "23-environment-dev.json")},
            {"match": ["flag", "update"], "stdout": '{"feature":"checkout_cta","variants":[{"key":"trial","weight":50}]}'},
            {"match": ["flag", "get"], "stdout": '{"feature":"checkout_cta","variants":[{"key":"trial","weight":50}]}'},
            {"match": ["api", "re:experiments/6/start/$", "-X", "POST"], "exit_code": 1, "stderr": "500 boom"},
        ]
    )
    with pytest.raises(cli.FlagsmithError):
        launch.run_launch(repo, "checkout_cta")
    calls = [json.loads(line)["argv"] for line in log_file.read_text(encoding="utf-8").splitlines()]
    assert any("--weight" in c and "trial=0" in c for c in calls)

    # Partial rollout < 100 refused
    pfile = repo / ".verdict" / "checkout_cta" / "plan.json"
    pdata = json.loads(pfile.read_text(encoding="utf-8"))
    pdata["rollout_percentage"] = 50
    pfile.write_text(json.dumps(pdata), encoding="utf-8")
    with pytest.raises(Exception) as exc_rollout:
        launch.run_launch(repo, "checkout_cta")
    assert "partial_rollout_unsupported" in str(exc_rollout.value)
