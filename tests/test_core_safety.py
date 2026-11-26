"""Phase 2 TDD tests for redact, out, cli, state, ledger, approvals, guard, snapshot."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any, Callable

import pytest
from verdict_lib import approvals, cli, guard, ledger, out, redact, snapshot, state

API_DIR = Path(__file__).resolve().parent / "fixtures" / "api"


def test_redact_masks_keys_tokens_and_emails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FLAGSMITH_API_KEY_localhost_8800", "super_secret_org_key_1234567890")
    raw = (
        "key=ser.AbCdEfGhIjKlMnOpQrStUv "
        "auth=Bearer my-secret-token-value "
        "org=super_secret_org_key_1234567890 "
        "user=alice@example.org "
        "long=a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6"
    )
    cleaned = redact.redact_text(raw)
    assert "ser.AbCdEf" not in cleaned
    assert "my-secret-token-value" not in cleaned
    assert "super_secret_org_key_1234567890" not in cleaned
    assert "alice@example.org" not in cleaned
    assert "a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6" not in cleaned


def test_out_enforces_max_lines_and_exit_codes() -> None:
    buf = io.StringIO()
    code = out.emit("preflight=ok", cli="2.0.0", server="2.295.2", stream=buf)
    assert code == out.EXIT_OK
    assert buf.getvalue().strip() == "preflight=ok cli=2.0.0 server=2.295.2"

    buf_many = io.StringIO()
    out.emit_lines([f"line={i}" for i in range(10)], stream=buf_many)
    assert len(buf_many.getvalue().strip().splitlines()) == 6


def test_cli_parses_json_and_maps_errors(
    fake_cli: Callable[[list[dict[str, Any]]], Path],
) -> None:
    fake_cli(
        [
            {"match": ["api", "version/"], "fixture": str(API_DIR / "06-server-version-api.json")},
            {
                "match": ["api", "re:results/refresh/"],
                "exit_code": 1,
                "stderr": (
                    '{"detail":"A refresh was requested recently. Try again later. '
                    'Expected available in 245 seconds."}'
                ),
            },
            {
                "match": ["api", "re:experiments/$"],
                "exit_code": 1,
                "stderr": '{"detail":"An active experiment already exists for this feature."}',
            },
            {
                "match": ["auth", "status"],
                "exit_code": 1,
                "stderr": "401 Unauthorized: token expired",
            },
        ]
    )
    ver = cli.run(["api", "version/"])
    assert ver["image_tag"] == "2.295.2"

    with pytest.raises(cli.FlagsmithError) as exc_throttle:
        cli.run(["api", "api/v1/environments/k/experiments/1/results/refresh/", "-X", "POST"])
    assert exc_throttle.value.code == "throttled"
    assert "245" in exc_throttle.value.hint

    with pytest.raises(cli.FlagsmithError) as exc_409:
        cli.run(["api", "api/v1/environments/k/experiments/", "-X", "POST"])
    assert exc_409.value.code == "experiment_exists"

    with pytest.raises(cli.FlagsmithError) as exc_auth:
        cli.run(["auth", "status"])
    assert exc_auth.value.code == "auth_error"


def test_state_machine_transitions_and_refusals(tmp_path: Path) -> None:
    s = state.load_state(tmp_path, "checkout_cta")
    assert s["state"] == "new"
    assert state.next_command("new") == "approve plan"

    with pytest.raises(state.StateError) as exc:
        state.transition(tmp_path, "checkout_cta", "running")
    assert "approve plan" in exc.value.hint

    updated = state.transition(tmp_path, "checkout_cta", "planned")
    assert updated["state"] == "planned"


def test_ledger_redacts_before_writing(tmp_path: Path) -> None:
    ledger.append(
        tmp_path,
        "checkout_cta",
        phase="provision",
        argv=["api", "api/v1/environments/ser.SecretKey1234567890/experiments/"],
        status="ok",
        ids={"experiment": 12},
    )
    path = tmp_path / ".verdict" / "checkout_cta" / "ledger.jsonl"
    raw = path.read_text(encoding="utf-8")
    assert "ser.SecretKey1234567890" not in raw
    entry = json.loads(raw.strip())
    assert entry["phase"] == "provision"
    assert entry["ids"]["experiment"] == 12


def test_approvals_soft_and_hard_tty_refusal(tmp_path: Path) -> None:
    sha = approvals.hash_json({"b": 2, "a": 1})
    assert sha == approvals.hash_json({"a": 1, "b": 2})

    approvals.record_soft(tmp_path, "checkout_cta", "plan", sha, quote="Approved.")
    assert approvals.has_approval(tmp_path, "checkout_cta", "plan", sha, "soft")
    assert not approvals.has_approval(tmp_path, "checkout_cta", "plan", sha, "hard")
    assert not approvals.has_approval(tmp_path, "checkout_cta", "plan", "deadbeef", "soft")

    with pytest.raises(approvals.ApprovalError) as exc:
        approvals.record_hard(
            tmp_path,
            "checkout_cta",
            "plan",
            sha,
            env_name="Production",
            stdin=io.StringIO("Production\n"),
            stdout=io.StringIO(),
        )
    assert exc.value.code == "tty_required"


def test_guard_production_and_change_requests(tmp_path: Path) -> None:
    assert not guard.is_production("Development", tmp_path)
    assert guard.is_production("Production", tmp_path)
    assert guard.is_production("eu-live-1", tmp_path)
    assert guard.required_gate_level("ship", is_prod=True) == "hard"
    assert guard.required_gate_level("abort", is_prod=True) == "soft"
    assert guard.required_gate_level("provision", is_prod=False) == "soft"

    with pytest.raises(guard.GuardError) as exc:
        guard.check_change_requests({"name": "Production", "minimum_change_request_approvals": 1})
    assert exc.value.code == "change_requests_enabled"


def test_snapshot_and_restore_plan(tmp_path: Path) -> None:
    snap_path = snapshot.save_snapshot(
        tmp_path,
        "checkout_cta",
        action="experiment_started",
        data={"feature": {"name": "checkout_cta"}, "experiment": {"id": 12}},
    )
    assert snap_path.is_file()
    cmds = snapshot.restore_plan(tmp_path, "checkout_cta")
    assert cmds and "experiments/12/complete/" in cmds[0]
