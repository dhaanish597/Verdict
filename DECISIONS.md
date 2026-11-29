# Architectural Decisions (Verdict)

Seeded from `docs/PLAN.md` section 2. Append new decisions as `D17`, `D18`, etc.

- **D1 (Track):** Track 04, Flagsmith Agent Skills — matches the catalog-merge prize and the listed full-lifecycle experiment idea.
- **D2 (Names):** Product **Verdict**, repo `Verdict`, skill folder `flagsmith-experiment` — memorable brand for video/README, plain catalog-ready skill name.
- **D3 (Scope):** One skill for the full experiment lifecycle (plan, provision, instrument, launch, readout, ship, cleanup PR, archive, plus abort/restore) — finishes the entire job.
- **D4 (Split of work):** Agent does judgment work (plan, code edits, PR text) and direct `--json --jq` reads; deterministic scripts do every Flagsmith write, gate, and check.
- **D5 (Script language):** Python 3.9+ standard library, single entry point `scripts/verdict.py` with subcommands — safe JSON, hashing, and offline tests without external runtime deps.
- **D6 (Rolling out the winner):** `POST .../experiments/<id>/complete/` with `rollout_decision` (Flagsmith 2.295.0+), with fallback to `flagsmith flag update <flag> --weight <key>=100` for older servers.
- **D7 (Approvals):** Soft hash-bound chat approval for non-production; hard TTY terminal approval (human types environment name) for production. Abort to control is always soft.
- **D8 (Where Flagsmith runs):** Self-hosted Flagsmith in Docker (`flagsmith_database` warehouse) for building and demo; Flagsmith Cloud as a compatibility target. One project on free self-hosted plan.
- **D9 (Example app):** Vite + React 18 + TypeScript + Tailwind + Vitest pricing page (`@flagsmith/flagsmith` 12.4.0+) — minimal moving parts, client-side `useExperiment`.
- **D10 (Traffic):** Seeded Python simulator on real `flagsmith` SDK (6.3.0+), labelled `SIMULATED` everywhere (`traffic.json`, CLI output, README, video).
- **D11 (Agents):** Claude Code primary; Codex CLI and Gemini CLI for portability checks.
- **D12 (Token evidence):** Measured from Claude Code headless JSON output against Flagsmith's official setup prompt; zero modelled numbers.
- **D13 (Statistics):** Never compute custom Bayesian stats; read Flagsmith's results and apply gates built on Flagsmith's constants plus pre-registered sample and CI-clear-of-zero rules.
- **D14 (License):** MIT — matches `Flagsmith/flagsmith-cli`.
- **D15 (Dates):** Feature freeze Sat 28 Nov 22:00 IST; submit Sun 29 Nov 16:00 IST (4-hour buffer before 20:00 cutoff).
- **D16 (Two repos):** Separate skill repo (`Verdict`) and example app repo (`verdict-demo`) so `refs` and `archive` grep checks against the app repo are never polluted by docs, plans, or test fixtures.

## D17: Lint waiver for simulator-only drills
- Phase and date: Phase 3, 2026-11-26
- Decision: Added `approve waiver --flag <f> --reason "..."` (soft in dev, hard in production) recorded in `approvals.jsonl` and surfaced as `lint=waived` in `status` and `readout`.
- Rejected alternatives, and why: Adding fake app code for A/A and SRM drill flags would pollute `verdict-demo` and break the clean single-experiment pricing page.
- Evidence: `skills/flagsmith-experiment/scripts/verdict_lib/launch.py`, `tests/test_phase3_provision_lint_launch.py`.

## D18: Verified simulation sizes for Phase 4 real readouts
- Phase and date: Phase 4, 2026-11-26
- Decision: Lock 1,300 identities per scenario (target `min_identities_per_arm: 600`): `pricing_cta_r1` (rates 0.20 vs 0.26, seed 42 -> `SHIP` at 99.9%, `srm_p=0.5791`), `pricing_cta_aa` (`--aa`, seed 101 -> `INCONCLUSIVE` at 28.5%, CI `[-26.3%, +14.5%]`), and `pricing_cta_srm` (`--drop-exposures trial_14d=0.3`, seed 202 -> `STOP_SRM`, `srm_p=0.0000`).
- Rejected alternatives, and why: Changing conversion rates to force a verdict is prohibited by project rules. 1,300 identities cleared every gate cleanly on the first run.
- Evidence: `verdict-demo/.verdict/{pricing_cta_r1,pricing_cta_aa,pricing_cta_srm}/readouts/*.json`, `handoff/REPORT.md`.

## D19: Eval harness isolation flags and offline verification
- Phase and date: Phase 7, 2026-11-26
- Decision: `evals/run_eval.py` isolates runs by toggling `.claude/skills/flagsmith-experiment`, setting `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, and passing `--setting-sources project` (configurable via `--isolation-flag`), recording both confirmed and unconfirmed CLI flags in `run-meta.json`.
- Rejected alternatives, and why: Overriding `HOME` risks breaking macOS Keychain / Claude Code auth; hardcoding unverified flags without recording them would hide drift. Because `claude` is outside the sandbox PATH, `--setting-sources project` is flagged as unconfirmed until verified with `claude --help` on the host shell.
- Evidence: `evals/run_eval.py`, `tests/test_phase7_evals.py`, `verdict-local/reference/claude-headless-flags.txt`.

## D20: Omit environment_key from persisted state.json
- Phase and date: Phase 8, 2026-11-26
- Decision: `provision` no longer writes `environment_key` into `.verdict/<flag>/state.json`; downstream commands (`launch`, `readout`, `ship`, `abort`, `archive`) resolve it dynamically via `flagsmith config --json` (`cli.resolve_env_key`), and `redact.py` includes `environment_key` in `SENSITIVE_FIELDS`.
- Rejected alternatives, and why: Storing the 22-char client-side environment key in `state.json` triggered gitleaks (`generic-api-key`) on `verdict-demo` branch `run-0` commit `1eb8478`. Keeping `state.json` free of keys ensures cleanup PRs pass gitleaks cleanly.
- Evidence: `gitleaks detect` on `verdict-demo`, `skills/flagsmith-experiment/scripts/verdict_lib/{cli,provision,redact}.py`, `tests/test_phase8_hardening.py`.

## D21: Hand-scored eval checklists; raw transcripts stay local
- Phase and date: Phase 7, 2026-11-29
- Decision: Each run's 12-item checklist is scored by hand into `checklist.json` with one line of evidence per item. Commit `tool-calls.md` (derived, truncated, redacted) instead of the raw Claude Code transcript.
- Rejected alternatives, and why: `report.py`'s keyword heuristics pass almost anything (`"pr" in text` is always true). Raw transcripts contain account metadata, including the user's email, and gitleaks flags internal header values in them.
- Evidence: `evals/results/*/checklist.json`, `evals/results/*/tool-calls.md`, `evals/results/CAVEATS.md`, `.gitignore`.
