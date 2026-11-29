"""Phase 7 tests: evals/run_eval.py, evals/report.py, task files, and isolation."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAKE_CLAUDE = ROOT / "tests" / "fake_claude" / "claude"
RUN_EVAL = ROOT / "evals" / "run_eval.py"
REPORT = ROOT / "evals" / "report.py"
TASKS_DIR = ROOT / "evals" / "tasks"


def _init_demo_repo(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-b", "main"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=path, check=True)
    (path / "README.md").write_text("demo\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "checkout", "-b", "run-v1"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "checkout", "-b", "run-b1", "main"], cwd=path, check=True, capture_output=True)


def test_task_files_and_baseline_prompt_exist() -> None:
    baseline_txt = TASKS_DIR / "baseline-setup.txt"
    assert baseline_txt.exists()
    content = baseline_txt.read_text(encoding="utf-8")
    assert "Help me run an A/B test in this codebase with Flagsmith Experimentation." in content
    assert "flagsmith api <path>" in content

    for name in ("verdict.json", "baseline.json"):
        data = json.loads((TASKS_DIR / name).read_text(encoding="utf-8"))
        assert "turns" in data and len(data["turns"]) >= 5
        kinds = {t["type"] for t in data["turns"]}
        assert "message" in kinds
        assert "action" in kinds


def test_run_eval_verdict_and_baseline_isolation(tmp_path: Path) -> None:
    demo = tmp_path / "verdict-demo"
    _init_demo_repo(demo)
    results_dir = tmp_path / "results"
    log_v = tmp_path / "claude-verdict.log"
    log_b = tmp_path / "claude-baseline.log"

    env_v = {**os.environ, "FAKE_CLAUDE_LOG": str(log_v), "VERDICT_CLAUDE_BIN": str(FAKE_CLAUDE)}
    proc_v = subprocess.run(
        [
            sys.executable,
            str(RUN_EVAL),
            "--condition",
            "verdict",
            "--run",
            "1",
            "--repo",
            str(demo),
            "--branch",
            "run-v1",
            "--results-dir",
            str(results_dir),
            "--skip-actions",
        ],
        env=env_v,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_v.returncode == 0, proc_v.stderr
    assert (demo / ".claude" / "skills" / "flagsmith-experiment").is_symlink()

    calls_v = [json.loads(line)["argv"] for line in log_v.read_text().splitlines()]
    assert len(calls_v) >= 5
    assert "-p" in calls_v[0]
    assert "--output-format" in calls_v[0] and "json" in calls_v[0]
    assert "--allowedTools" in calls_v[0]
    assert "--resume" not in calls_v[0]
    assert "--resume" in calls_v[1]
    assert "00000000-0000-4000-8000-000000000001" in calls_v[1]

    meta_v = json.loads((results_dir / "verdict-1" / "run-meta.json").read_text(encoding="utf-8"))
    assert meta_v["isolation"]["skill_symlink"] == "installed"
    assert meta_v["isolation"]["cli_flags"]

    env_b = {**os.environ, "FAKE_CLAUDE_LOG": str(log_b), "VERDICT_CLAUDE_BIN": str(FAKE_CLAUDE)}
    proc_b = subprocess.run(
        [
            sys.executable,
            str(RUN_EVAL),
            "--condition",
            "baseline",
            "--run",
            "1",
            "--repo",
            str(demo),
            "--branch",
            "run-b1",
            "--results-dir",
            str(results_dir),
            "--skip-actions",
        ],
        env=env_b,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_b.returncode == 0, proc_b.stderr
    assert not (demo / ".claude" / "skills" / "flagsmith-experiment").exists()
    meta_b = json.loads((results_dir / "baseline-1" / "run-meta.json").read_text(encoding="utf-8"))
    assert meta_b["isolation"]["skill_symlink"] == "removed"


def test_report_generates_markdown_from_results_only(tmp_path: Path) -> None:
    demo = tmp_path / "verdict-demo"
    _init_demo_repo(demo)
    results_dir = tmp_path / "results"
    out_md = tmp_path / "token-report.md"

    env = {**os.environ, "VERDICT_CLAUDE_BIN": str(FAKE_CLAUDE)}
    for cond, branch in (("verdict", "run-v1"), ("baseline", "run-b1")):
        subprocess.run(
            [
                sys.executable,
                str(RUN_EVAL),
                "--condition",
                cond,
                "--run",
                "1",
                "--repo",
                str(demo),
                "--branch",
                branch,
                "--results-dir",
                str(results_dir),
                "--skip-actions",
            ],
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )

    proc = subprocess.run(
        [sys.executable, str(REPORT), "--results-dir", str(results_dir), "--output", str(out_md)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    text = out_md.read_text(encoding="utf-8")
    assert "claude-sonnet-5-5" in text
    assert "| Metric |" in text or "| Condition |" in text
    assert "Correctness checklist" in text
    assert "12." in text


def _load_run_eval_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("run_eval", RUN_EVAL)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_merge_pr_action_merges_open_pr_against_branch(tmp_path: Path, monkeypatch) -> None:
    demo = tmp_path / "verdict-demo"
    _init_demo_repo(demo)
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    subprocess.run(["git", "remote", "add", "origin", str(bare)], cwd=demo, check=True)
    subprocess.run(["git", "push", "-q", "origin", "run-v1"], cwd=demo, check=True)
    log = tmp_path / "gh.log"
    monkeypatch.setenv("VERDICT_GH_BIN", str(ROOT / "tests" / "fake_gh" / "gh"))
    monkeypatch.setenv("FAKE_GH_LOG", str(log))

    mod = _load_run_eval_module()
    out = mod._run_action({"action": "merge_pr", "branch": "{branch}"}, demo, {"branch": "run-v1"})

    calls = [json.loads(line)["argv"] for line in log.read_text().splitlines()]
    assert calls[0][:2] == ["pr", "list"] and "run-v1" in calls[0]
    assert calls[1][:3] == ["pr", "merge", "17"]
    assert out["merged_pr"] == "17"


def test_flag_counts_as_archived_when_listed_with_is_archived(tmp_path: Path, monkeypatch) -> None:
    fake = tmp_path / "flagsmith"
    fake.write_text(
        "#!/usr/bin/env python3\nimport json\n"
        "print(json.dumps([{'name': 'f1', 'is_archived': True}, {'name': 'f2', 'is_archived': False}]))\n",
        encoding="utf-8",
    )
    fake.chmod(0o755)
    monkeypatch.setenv("VERDICT_FLAGSMITH_BIN", str(fake))
    mod = _load_run_eval_module()
    assert mod._capture_flagsmith_state("f1", tmp_path)["archived"] is True
    assert mod._capture_flagsmith_state("f2", tmp_path)["archived"] is False
    assert mod._capture_flagsmith_state("gone", tmp_path)["archived"] is True


def test_run_simulator_uses_unique_identities_per_flag(tmp_path: Path) -> None:
    """Parallel or repeated runs must not share visitor ids, or conversions cross-count."""
    repo = tmp_path / "demo"
    (repo / "simulator").mkdir(parents=True)
    log = tmp_path / "argv.json"
    (repo / "simulator" / "simulate.py").write_text(
        "import json, sys\n"
        f"open({str(log)!r}, 'w').write(json.dumps(sys.argv[1:]))\n",
        encoding="utf-8",
    )
    mod = _load_run_eval_module()
    action = {
        "action": "run_simulator",
        "flag": "{flag}",
        "event": "signup_started",
        "identities": 10,
        "rates": "control=0.2,trial_14d=0.26",
        "seed": 42,
    }
    out = mod._run_action(action, repo, {"flag": "pricing_cta_v3"})
    argv = json.loads(log.read_text())
    assert argv[argv.index("--run") + 1] == "pricing_cta_v3"
    assert "failed" not in out


def test_report_cost_uses_session_running_total_not_sum(tmp_path: Path) -> None:
    """claude -p --resume reports total_cost_usd as the session's running total; usage is per turn."""
    run_dir = tmp_path / "results" / "verdict-9"
    run_dir.mkdir(parents=True)
    (run_dir / "run-meta.json").write_text(
        json.dumps({"condition": "verdict", "run": 9, "wall_time_s": 1.0, "flagsmith_state": {}}),
        encoding="utf-8",
    )
    for i, (cost, out_tokens) in enumerate([(0.30, 10), (0.50, 20), (0.80, 30)], start=1):
        (run_dir / f"0{i}-t.json").write_text(
            json.dumps({"usage": {"input_tokens": 1, "output_tokens": out_tokens}, "total_cost_usd": cost,
                        "num_turns": 2, "modelUsage": {"claude-sonnet-5-5": {}}, "result": ""}),
            encoding="utf-8",
        )
    import importlib.util

    spec = importlib.util.spec_from_file_location("report", REPORT)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    run = mod._load_run(run_dir)
    assert abs(run["totals"]["total_cost_usd"] - 0.80) < 1e-9
    assert run["totals"]["output_tokens"] == 60
