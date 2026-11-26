# Verdict Build Log

- 2026-11-26 (Phase 0): Recorded 35 sanitised Flagsmith 2.295.2 / CLI v2.0.0 API fixtures and `docs/api-contract.md`; confirmed `flagsmith api version/`, `minimum_change_request_approvals`, and `complete` with `rollout_decision`.
- 2026-11-26 (Phase 1): Scaffolded `Verdict` repo (`skills/flagsmith-experiment`, `CLAUDE.md`, `DECISIONS.md`, `tools/check_limits.py`, CI) passing `make check` on Python 3.12 and `pytest` on Python 3.9.
- 2026-11-26 (Phase 1): Built `verdict-demo` (Vite + React 18 + TS + Tailwind + Vitest) from offline lockfile and verified `simulator/simulate.py` against local Flagsmith (49 control / 51 trial exposures recorded).
- 2026-11-26 (Phase 2): Built fake CLI stub and safety spine (`redact`, `out`, `cli`, `state`, `ledger`, `approvals`, `guard`, `snapshot`, `plan`, `preflight`, `verdict.py`); 12 tests pass on Python 3.12 and 3.9.
- 2026-11-26 (Phase 2): Verified live local `preflight` (`class=dev`, `class=prod`), `plan` rendering, and non-TTY hard-gate refusal (`exit=3`).
- 2026-11-26 (Phase 3): Implemented idempotent `provision`, 7-check `lint`, `approve diff`/`waiver`, and `launch` (syncing default weights to `plan.split` for SRM, with rollback on start failure); 18 tests pass on Python 3.12 and 3.9.
- 2026-11-26 (Phase 3): Ran live `pricing_cta_r1` (exp 10) in `verdict-demo` (`run-0`), verified idempotent re-run, seeded `Signup_Started` lint refusal (`src/App.tsx:19`), clean `lint=ok`, and `launch=ok`; launched A/A (exp 11) and SRM (exp 12) drills with waivers.
- 2026-11-26 (Phase 4): Implemented `verdict_lib/readout.py` with all 9 ordered gates, 5-minute refresh throttle guard, ETA calculation, and 15 crafted readout fixtures; 34 tests pass on Python 3.12 and 3.9.
- 2026-11-26 (Phase 4): Verified live readouts against local Flagsmith 2.295.2: `pricing_cta_r1` -> `SHIP` (99.9%, +50.6%, `srm_p=0.5791`), `pricing_cta_aa` -> `INCONCLUSIVE` (28.5%), `pricing_cta_srm` -> `STOP_SRM` (`srm_p=0.0000`), and immediate repeat throttled (`refresh_in=289s`).
- 2026-11-26 (Phase 5): Implemented `ship`, `abort`, `refs`, `pr-body`, and `archive` (`ship.py`, `cleanup.py`, `verdict.py`) with 39 passing tests on Python 3.12 and 3.9.
- 2026-11-26 (Phase 5): Completed live end-to-end job on `pricing_cta_r1` (`ship=ok verified=5/5`, archive refusal on `src/App.tsx:9`, cleanup merged/pushed to `origin/run-0`, `archive=ok feature=11 archived=true`) plus `pricing_cta_kill` kill-switch drill (`abort=ok decision=control verified=5/5`).
- 2026-11-26 (Phase 6): Authored `SKILL.md` (121 lines), six one-level-deep references (341–463 words each, zero cross-links), and final `plan.md.tmpl` / `pr-body.md.tmpl`; `skills-ref validate` and `make check` pass on Python 3.12 and 3.9.
- 2026-11-26 (Phase 6): Smoke-tested every `SKILL.md` command from `verdict-demo` via `.claude/skills/flagsmith-experiment/scripts/verdict.py` (`ALL_SKILL_COMMANDS_OK`).
- 2026-11-26 (Phase 7): Built offline eval harness (`evals/run_eval.py`, `evals/report.py`, `evals/tasks/{verdict.json,baseline.json,baseline-setup.txt}`) with isolation metadata and fake `claude` tests (42/42 passing on Python 3.12 and 3.9); live Claude Code eval runs deferred.
