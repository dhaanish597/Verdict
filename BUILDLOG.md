# Verdict Build Log

- 2026-11-26 (Phase 0): Recorded 35 sanitised Flagsmith 2.295.2 / CLI v2.0.0 API fixtures and `docs/api-contract.md`; confirmed `flagsmith api version/`, `minimum_change_request_approvals`, and `complete` with `rollout_decision`.
- 2026-11-26 (Phase 1): Scaffolded `Verdict` repo (`skills/flagsmith-experiment`, `CLAUDE.md`, `DECISIONS.md`, `tools/check_limits.py`, CI) passing `make check` on Python 3.12 and `pytest` on Python 3.9.
- 2026-11-26 (Phase 1): Built `verdict-demo` (Vite + React 18 + TS + Tailwind + Vitest) from offline lockfile and verified `simulator/simulate.py` against local Flagsmith (49 control / 51 trial exposures recorded).
