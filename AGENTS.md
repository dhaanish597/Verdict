# AGENTS.md — Verdict Session Rules

The current phase is in `docs/PLAN.md`. Read `AGENTS.md`, `docs/api-contract.md`, and the current phase section of `docs/PLAN.md` before touching code.

## Non-Negotiable Rules

- **Agent reads, scripts write.** Every Flagsmith write inside `skills/` goes through `scripts/verdict.py`, which calls the `flagsmith` CLI binary. No direct HTTP, no `requests`, no SDK admin calls inside `skills/`.
- **Python 3.9+ stdlib only** inside `skills/`. No pip dependencies. Use `from __future__ import annotations`; no `match` statements, no `X | Y` runtime union types.
- **No `shell=True`** in subprocess calls. Always pass list arguments with a 60-second timeout. Read the binary path from `VERDICT_FLAGSMITH_BIN` (default `flagsmith`).
- **Size limits:** No `.py` file over 250 lines and no function over 40 lines under `skills/`, enforced by `tools/check_limits.py`.
- **No demo names** (`pricing`, `pricing_cta`, `signup_started`, `trial_14d`, environment keys) inside `skills/`. They belong only in `verdict-demo`, `evals/`, and `tests/`.
- **Zero secret leaks:** Never print, log, echo, or commit any key. Never copy `flagsmith.env` or `.env.local` into git. All CLI output passes through `redact`.
- **Approval & production gates:** Every approval is bound to a canonical SHA-256 hash. Production requires a hard TTY approval (`verdict.py approve`) where the human types the environment name. Never fake or type an approval for the user.
- **Test-first:** Write a failing test against the fake CLI first, verify it fails for the right reason, then implement the smallest passing code.
- **Stop on error:** On any unexpected error, stop, show the exact command and error, and propose a fix. No silent workarounds.
- **Verification gate:** Nothing is done until `make check` passes on Python 3.12 and `pytest` passes on Python 3.9.
