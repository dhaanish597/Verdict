# Verdict Build Log

- 2026-11-26 (Phase 0): Recorded 35 sanitised Flagsmith 2.295.2 / CLI v2.0.0 API fixtures and `docs/api-contract.md`; confirmed `flagsmith api version/`, `minimum_change_request_approvals`, and `complete` with `rollout_decision`.
- 2026-11-26 (Phase 1): Scaffolded `Verdict` repo (`skills/flagsmith-experiment`, `CLAUDE.md`, `DECISIONS.md`, `tools/check_limits.py`, CI) passing `make check` on Python 3.12 and `pytest` on Python 3.9.
- 2026-11-26 (Phase 1): Built `verdict-demo` (Vite + React 18 + TS + Tailwind + Vitest) from offline lockfile and verified `simulator/simulate.py` against local Flagsmith (49 control / 51 trial exposures recorded).
- 2026-11-26 (Phase 2): Built fake CLI stub and safety spine (`redact`, `out`, `cli`, `state`, `ledger`, `approvals`, `guard`, `snapshot`, `plan`, `preflight`, `verdict.py`); 12 tests pass on Python 3.12 and 3.9.
- 2026-11-26 (Phase 2): Verified live local `preflight` (`class=dev`, `class=prod`), `plan` rendering, and non-TTY hard-gate refusal (`exit=3`).
- 2026-11-26 (Phase 3): Implemented idempotent `provision`, 7-check `lint`, `approve diff`/`waiver`, and `launch` (syncing default weights to `plan.split` for SRM, with rollback on start failure); 18 tests pass on Python 3.12 and 3.9.
- 2026-11-26 (Phase 3): Ran live `pricing_cta_r1` (exp 10) in `verdict-demo` (`run-0`), verified idempotent re-run, seeded `Signup_Started` lint refusal (`src/App.tsx:19`), clean `lint=ok`, and `launch=ok`; launched A/A (exp 11) and SRM (exp 12) drills with waivers.
