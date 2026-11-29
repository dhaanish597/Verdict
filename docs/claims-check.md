# Verdict Claims Check

Every factual claim in `README.md`, `docs/architecture.md`, `docs/safety.md`, `docs/demo-script.md`, and `verdict-demo/README.md` mapped to its proof or `TODO(...)` marker.

| Claim | Where stated | Proof (file, test, or command) |
| --- | --- | --- |
| Every Flagsmith write goes through `scripts/verdict.py` calling `flagsmith` CLI; zero HTTP libraries in `skills/` | `README.md`, `docs/architecture.md` | `tests/test_phase8_hardening.py::test_skills_directory_complies_with_claude_md` |
| Python 3.9+ stdlib only inside `skills/`, zero `shell=True`, <= 250 lines/file, <= 40 lines/func, zero demo names | `README.md`, `docs/architecture.md` | `python3 tools/check_limits.py`, `"$VERDICT_PY39" -m pytest -q`, `tests/test_phase8_hardening.py` |
| `SKILL.md` is 121 lines and passes `skills-ref validate` | `README.md` | `wc -l skills/flagsmith-experiment/SKILL.md` (121), `skills-ref validate skills/flagsmith-experiment` |
| 48 offline tests pass on Python 3.9.6 and 3.12.16 | `README.md` | `make check` (`48 passed`), `"$VERDICT_PY39" -m pytest -q` (`48 passed`) |
| Preflight checks CLI v2+, auth, config, environment class, warehouse, `experimentation_enabled` | `README.md`, `docs/architecture.md` | `skills/flagsmith-experiment/scripts/verdict_lib/preflight.py`, `tests/test_preflight_plan.py`, `tests/test_phase8_hardening.py` |
| Provision creates multivariate flag, keyed variations, metrics, and experiment idempotently without storing `environment_key` in `state.json` | `README.md`, `docs/safety.md` | `skills/flagsmith-experiment/scripts/verdict_lib/provision.py`, `tests/test_phase3_provision_lint_launch.py`, `tests/test_phase8_hardening.py` |
| Lint runs 7 static wiring checks | `README.md`, `docs/demo-script.md` | `skills/flagsmith-experiment/scripts/verdict_lib/lint.py`, `tests/test_phase3_provision_lint_launch.py` |
| Launch syncs default weights to `plan.split` (so Flagsmith computes SRM) and rolls back to 0 on start failure | `README.md`, `docs/safety.md` | `skills/flagsmith-experiment/scripts/verdict_lib/launch.py`, `tests/test_phase3_provision_lint_launch.py` |
| Readout applies 9 ordered gates (first match wins) and respects 5-minute refresh cooldown | `README.md` | `skills/flagsmith-experiment/scripts/verdict_lib/readout.py`, `tests/test_phase4_readout.py` (15 fixtures) |
| Ship completes experiment via `complete/` with `rollout_decision`, verifies 5/5 probe evals, and falls back to `flag update --weight` on server < 2.295.0 | `README.md`, `docs/safety.md` | `skills/flagsmith-experiment/scripts/verdict_lib/ship.py`, `tests/test_phase5_ship_abort_cleanup.py` |
| Archive refuses when `git grep` finds references on `origin/<branch>` and verifies absence from `feature list` | `README.md`, `docs/safety.md` | `skills/flagsmith-experiment/scripts/verdict_lib/cleanup.py`, `tests/test_phase5_ship_abort_cleanup.py` |
| Hard production approval requires real TTY and exact environment name; `minimum_change_request_approvals` refuses direct writes | `README.md`, `docs/safety.md` | `skills/flagsmith-experiment/scripts/verdict_lib/approvals.py`, `guard.py`, `tests/test_core_safety.py` |
| Redaction masks `ser.*`, `Token`/`Bearer`, env keys, 30+ char tokens, env secrets, emails; gitleaks CI job configured | `README.md`, `docs/safety.md` | `skills/flagsmith-experiment/scripts/verdict_lib/redact.py`, `.github/workflows/ci.yml`, `gitleaks detect` |
| Verified against Flagsmith CLI `v2.0.0`, server `2.295.2`, `@flagsmith/flagsmith` `12.6.0`, Python `flagsmith` `6.7.0` | `README.md`, `verdict-demo/README.md` | `docs/api-contract.md`, `handoff/DOCTOR.txt`, `verdict-demo/package.json` |
| MIT License | `README.md` | `LICENSE` |
| GitHub CI badge, demo video URL, 10s GIF, merged GitHub PR link, `docs/token-report.md` numbers, Cloud compatibility check | `README.md`, `docs/demo-script.md` | Resolved 29 Nov 2026: CI badge (GitHub Actions), https://youtu.be/4rpv4PbG6B8, `docs/media/verdict-demo.gif`, PR #1 and PR #4 in verdict-demo, `docs/token-report.md` from `evals/results/`. Cloud is stated as not verified. |
