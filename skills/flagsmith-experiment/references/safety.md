# Safety Model & Approval Gates Reference

Verdict separates judgment from execution: the coding agent plans, edits code, and reads Flagsmith; `scripts/verdict.py` performs every Flagsmith write behind state checks, hash-bound approvals, snapshots, redaction, and post-write verification.

## Gate Levels by Environment

| Action | Development / Staging | Production |
| --- | --- | --- |
| `plan` / `provision` | Soft (chat quote + `plan_sha`) | Hard (real terminal + typed env name) |
| `diff` / `launch` | Soft (chat quote + `diff_sha`) | Hard (real terminal + typed env name) |
| `waiver` (simulator-only drill) | Soft | Hard |
| `ship` (complete with winner) | Soft (chat quote + `readout_id` hash) | Hard (real terminal + typed env name) |
| `archive` | Soft | Hard |
| `abort` (kill switch to control/disable) | Soft | Soft (lowers risk; speed wins) |

## Hash Binding

Every approval is bound to a canonical SHA-256 hash stored in `.verdict/<flag>/approvals.jsonl`:

- **Plan:** canonical JSON of `plan.json` (sorted keys, compact separators).
- **Diff:** `git diff HEAD` plus untracked non-ignored files (excluding `.verdict/`). Editing any file after `approve diff` invalidates the approval and blocks `launch`.
- **Ship:** `{experiment_id, decision, readout_id}` and the readout must be under 30 minutes old.

## Production Detection & Change Requests

An environment is treated as production if its name matches `(?i)(^|[^a-z])(prod|production|live)([^a-z]|$)` or appears in `.verdict/config.json` `protected_environments`.

If `flagsmith environment get <key> --json` reports `minimum_change_request_approvals` is not `null`, Verdict refuses direct writes (`change_requests_enabled`) and directs the user to submit a change request in the Flagsmith dashboard.

## Hard Approval Limits (Honest Security Boundary)

A hard approval checks `sys.stdin.isatty() and sys.stdout.isatty()` and requires the human to type the exact environment name in their own terminal. This prevents accidents and stops well-behaved agents from approving production writes in non-interactive shells. It is **not** a defense against a hostile agent with filesystem write access; teams needing cryptographic enforcement should use RBAC-scoped API keys and Flagsmith Change Requests on paid plans.

## Snapshots, Ledger, and Redaction

- Before every write, `verdict.py` saves a redacted snapshot under `.verdict/<flag>/snapshots/`. Run `restore --flag <flag>` to print undo commands (never auto-executed).
- Every Flagsmith CLI write is appended to `.verdict/<flag>/ledger.jsonl` after passing through `redact.py`, which masks `ser.*` keys, `Token`/`Bearer` headers, environment keys, emails, and 30+ character tokens.
