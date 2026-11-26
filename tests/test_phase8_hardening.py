"""Phase 8 tests: error drills (error=/hint=), redaction across commands, and CLAUDE.md audit."""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
VERDICT = ROOT / "skills" / "flagsmith-experiment" / "scripts" / "verdict.py"
SKILLS_DIR = ROOT / "skills"


def _run_verdict(
    cwd: Path, args: list[str], fake_cli: Any, rules: list[dict], extra_env: dict | None = None
) -> subprocess.CompletedProcess[str]:
    fake_cli(rules)
    env = dict(os.environ)
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, str(VERDICT), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _write_plan_and_approve(cwd: Path, flag: str = "checkout_cta", environment: str = "Development") -> None:
    pdir = cwd / ".verdict" / flag
    pdir.mkdir(parents=True, exist_ok=True)
    plan = {
        "version": 1,
        "flag": flag,
        "environment": environment,
        "hypothesis": "Test hypothesis",
        "variations": [
            {"key": "control", "value": "control", "description": "Control"},
            {"key": "trial", "value": "trial", "description": "Trial"},
        ],
        "split": {"control": 50, "trial": 50},
        "rollout_percentage": 100,
        "goal_metric": {
            "name": "Checkout started",
            "event": "checkout_started",
            "aggregation": "occurrence",
            "direction": "up",
            "expected_direction": "increase",
        },
        "guardrails": [],
        "min_identities_per_arm": 50,
        "code_locations": {"exposure": "src/App.tsx", "conversion": "src/App.tsx"},
        "identity_source": "visitor id",
    }
    (pdir / "plan.json").write_text(json.dumps(plan), encoding="utf-8")


@pytest.mark.parametrize(
    ("name", "rules", "cmd", "expected_error"),
    [
        (
            "expired_auth",
            [
                {"match": ["--version"], "stdout": "flagsmith version 2.0.0"},
                {"match": ["auth", "status"], "exit_code": 1, "stderr": "Error: 401 Unauthorized token expired"},
            ],
            ["preflight"],
            "auth_error",
        ),
        (
            "no_warehouse",
            [
                {"match": ["--version"], "stdout": "flagsmith version 2.0.0"},
                {"match": ["auth", "status"], "stdout": '{"authenticated": true}'},
                {"match": ["config"], "stdout": '{"environment": {"value": "env_dev_1234567890", "name": "Development"}}'},
                {"match": ["environment", "get"], "stdout": '{"name": "Development", "minimum_change_request_approvals": null}'},
                {"match": ["api", "re:warehouse-connections/$"], "stdout": "[]"},
            ],
            ["preflight"],
            "no_warehouse",
        ),
        (
            "experimentation_disabled",
            [
                {"match": ["--version"], "stdout": "flagsmith version 2.0.0"},
                {"match": ["auth", "status"], "stdout": '{"authenticated": true}'},
                {"match": ["config"], "stdout": '{"environment": {"value": "env_dev_1234567890", "name": "Development"}}'},
                {"match": ["environment", "get"], "stdout": '{"name": "Development", "minimum_change_request_approvals": null}'},
                {"match": ["api", "re:warehouse-connections/$"], "stdout": '[{"id": 1, "status": "connected"}]'},
                {"match": ["api", "version/"], "stdout": '{"image_tag": "2.295.2", "experimentation_enabled": false}'},
            ],
            ["preflight"],
            "experimentation_off",
        ),
    ],
)
def test_preflight_error_drills(
    tmp_path: Path, fake_cli: Any, name: str, rules: list[dict], cmd: list[str], expected_error: str
) -> None:
    proc = _run_verdict(tmp_path, cmd, fake_cli, rules)
    assert proc.returncode != 0, name
    assert f"error={expected_error}" in proc.stdout
    assert "hint=" in proc.stdout


def test_409_throttle_not_started_already_completed_and_env_mismatch(
    tmp_path: Path, fake_cli: Any
) -> None:
    # 1. Plan for non-existent / mismatched environment
    _write_plan_and_approve(tmp_path, flag="env_drill", environment="NonExistentEnv")
    p1 = _run_verdict(tmp_path, ["plan", "--flag", "env_drill"], fake_cli, [])
    assert p1.returncode == 0
    p2 = _run_verdict(tmp_path, ["approve", "plan", "--flag", "env_drill", "--quote", "ok"], fake_cli, [])
    assert p2.returncode == 0
    rules_env = [
        {"match": ["config"], "stdout": '{"environment": {"value": "env_dev_1234567890", "name": "Development"}}'},
        {"match": ["environment", "get"], "stdout": '{"name": "Development", "minimum_change_request_approvals": null}'},
    ]
    p3 = _run_verdict(tmp_path, ["provision", "--flag", "env_drill"], fake_cli, rules_env)
    assert p3.returncode != 0
    assert "error=env_mismatch" in p3.stdout
    assert "hint=" in p3.stdout

    # 2. 409 existing experiment
    _write_plan_and_approve(tmp_path, flag="dup_drill", environment="Development")
    assert _run_verdict(tmp_path, ["plan", "--flag", "dup_drill"], fake_cli, []).returncode == 0
    assert _run_verdict(tmp_path, ["approve", "plan", "--flag", "dup_drill", "--quote", "ok"], fake_cli, []).returncode == 0
    rules_409 = [
        {"match": ["config"], "stdout": '{"environment": {"value": "env_dev_1234567890", "name": "Development"}}'},
        {"match": ["environment", "get"], "stdout": '{"name": "Development", "minimum_change_request_approvals": null}'},
        {"match": ["feature", "get"], "stdout": '{"id": 9, "name": "dup_drill", "variants": [{"id": 10, "key": "trial", "value": "trial"}]}'},
        {"match": ["api", "re:experiment-metrics/$"], "stdout": '[{"id": 5, "aggregation": "occurrence", "direction": "up", "definition": {"event": "checkout_started"}}]'},
        {"match": ["api", "re:experiments/$", "-X", "POST"], "exit_code": 1, "stderr": "HTTP 409: An active experiment already exists"},
        {"match": ["api", "re:experiments/$"], "stdout": "[]"},
    ]
    p4 = _run_verdict(tmp_path, ["provision", "--flag", "dup_drill"], fake_cli, rules_409)
    assert p4.returncode != 0
    assert "error=experiment_exists" in p4.stdout and "hint=" in p4.stdout

    # 3. Direct cli error drills: throttled, refresh before start, already completed, timeout
    from verdict_lib import cli

    err_429 = cli._map_error("HTTP 429: Expected available in 180 seconds.", "", 1)
    assert err_429.code == "throttled" and "180s" in err_429.hint

    err_400 = cli._map_error("HTTP 400: Cannot refresh before the experiment starts.", "", 1)
    assert err_400.code == "not_started" and "launch" in err_400.hint

    err_done = cli._map_error("HTTP 400: Experiment is already completed.", "", 1)
    assert err_done.code == "already_completed" and err_done.hint

    # Timeout drill via real subprocess sleeping > timeout
    sleeper = tmp_path / "slow_flagsmith"
    sleeper.write_text("#!/usr/bin/env python3\nimport time; time.sleep(2)\n", encoding="utf-8")
    sleeper.chmod(0o755)
    old_bin = os.environ.get("VERDICT_FLAGSMITH_BIN")
    os.environ["VERDICT_FLAGSMITH_BIN"] = str(sleeper)
    try:
        with pytest.raises(cli.FlagsmithError) as exc_info:
            cli.run(["--version"], expect_json=False, timeout=1)
        assert exc_info.value.code == "timeout"
        assert "timed out" in exc_info.value.hint
    finally:
        if old_bin is None:
            os.environ.pop("VERDICT_FLAGSMITH_BIN", None)
        else:
            os.environ["VERDICT_FLAGSMITH_BIN"] = old_bin


def test_redaction_blocks_secrets_and_provision_omits_env_key(
    tmp_path: Path, fake_cli: Any
) -> None:
    secret_ser = "ser.FAKE_SECRET_KEY_1234567890"
    secret_email = "owner@example.com"
    rules_leak = [
        {"match": ["--version"], "stdout": "flagsmith version 2.0.0"},
        {
            "match": ["auth", "status"],
            "exit_code": 1,
            "stderr": f"401 Unauthorized for {secret_email} with key {secret_ser}",
        },
    ]
    proc = _run_verdict(tmp_path, ["preflight"], fake_cli, rules_leak)
    assert proc.returncode != 0
    assert secret_ser not in proc.stdout
    assert secret_email not in proc.stdout
    assert "error=auth_error" in proc.stdout and "hint=" in proc.stdout

    # Provision must not persist environment_key into state.json (prevents gitleaks false positives in PRs)
    _write_plan_and_approve(tmp_path, flag="clean_state", environment="Development")
    assert _run_verdict(tmp_path, ["plan", "--flag", "clean_state"], fake_cli, []).returncode == 0
    assert _run_verdict(tmp_path, ["approve", "plan", "--flag", "clean_state", "--quote", "ok"], fake_cli, []).returncode == 0
    env_key = "env_fake_test_key_123456"
    rules_prov = [
        {"match": ["config"], "stdout": json.dumps({"environment": {"value": env_key, "name": "Development"}})},
        {"match": ["environment", "get"], "stdout": '{"name": "Development", "minimum_change_request_approvals": null}'},
        {"match": ["feature", "get"], "stdout": '{"id": 11, "name": "clean_state", "variants": [{"id": 22, "key": "trial", "value": "trial"}]}'},
        {"match": ["api", "re:experiment-metrics/$"], "stdout": '[{"id": 8, "aggregation": "occurrence", "direction": "up", "definition": {"event": "checkout_started"}}]'},
        {"match": ["api", "re:experiments/$", "-X", "POST"], "stdout": '{"id": 15, "status": "created"}'},
        {"match": ["api", "re:experiments/$"], "stdout": "[]"},
    ]
    p = _run_verdict(tmp_path, ["provision", "--flag", "clean_state"], fake_cli, rules_prov)
    assert p.returncode == 0, p.stdout + p.stderr
    state_text = (tmp_path / ".verdict" / "clean_state" / "state.json").read_text(encoding="utf-8")
    assert env_key not in state_text
    assert "environment_key" not in state_text


def test_skills_directory_complies_with_claude_md() -> None:
    forbidden_imports = {"urllib", "http", "requests", "httpx", "socket"}
    for py_file in sorted(SKILLS_DIR.rglob("*.py")):
        text = py_file.read_text(encoding="utf-8")
        assert "shell=True" not in text, f"shell=True string in {py_file}"
        tree = ast.parse(text, filename=str(py_file))
        for node in ast.walk(tree):
            assert type(node).__name__ != "Match", f"Python 3.10 match in {py_file}"
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden_imports, f"Forbidden import {alias.name} in {py_file}"
            if isinstance(node, ast.ImportFrom) and node.module:
                assert node.module.split(".")[0] not in forbidden_imports, f"Forbidden import {node.module} in {py_file}"
            if isinstance(node, ast.Call):
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        raise AssertionError(f"shell=True call in {py_file}:{node.lineno}")
        assert re.search(r"from __future__ import annotations", text) or len(text.splitlines()) <= 5
