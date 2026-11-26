# Verdict Safety Model

Verdict assumes coding agents make mistakes and should never mutate production flags without explicit, verifiable human approval.

## Approval gates

Every approval is written to `.verdict/<flag>/approvals.jsonl` and bound to a canonical SHA-256 hash:

- **Plan (`plan_sha`):** canonical JSON hash of `plan.json` (sorted keys, compact separators). Editing the plan invalidates prior approvals.
- **Diff (`diff_sha`):** SHA-256 of `git diff HEAD` plus untracked non-ignored files. Editing code after approval invalidates `launch`.
- **Ship (`ship_sha`):** SHA-256 of `(experiment_id, decision, readout_id)`. Stale readouts (> 30 minutes old) are refused.
- **Waiver / Abort / Archive:** hash-bound to the target flag and action parameters.

| Action | Development / Staging | Production |
| --- | --- | --- |
| `provision`, `launch`, `ship`, `archive`, `waiver` | Soft: user approves in chat, agent records the exact quote | Hard: human runs `verdict.py approve <gate> --flag <f> --hard` in a real terminal and types the environment name |
| `abort` (kill switch to control or disable) | Soft | Soft (lowers risk; speed wins) |

### Honest limit of the hard TTY gate

Hard approvals check `sys.stdin.isatty()` and `sys.stdout.isatty()` and require the human to type the exact environment name. This blocks accidental writes and prevents well-behaved agents running in non-interactive shells from self-approving. It is not a security boundary against a hostile agent that controls a pseudo-terminal. For hard enforcement, pair Verdict with RBAC-scoped API keys on paid Flagsmith plans.

## Production guard and change requests

`verdict_lib/guard.py` classifies an environment as production when its name matches `(?i)prod|production|live` or appears in `.verdict/config.json` `protected_environments`.

Before any write, Verdict inspects `minimum_change_request_approvals` from `flagsmith environment get`. If set, direct writes are refused with a hint to open a Change Request in the Flagsmith dashboard.

## Snapshots, verification, and restore

- **Snapshot before write:** `verdict_lib/snapshot.py` records pre-write state under `.verdict/<flag>/snapshots/`.
- **Verify after write:** `provision` re-reads variant keys, `launch` verifies default weights and `status=running` (rolling weights back to 0 if `start/` fails), `ship` and `abort` verify 5/5 probe identities with `flagsmith eval`, and `archive` verifies absence from `flagsmith feature list`.
- **Restore:** `verdict.py restore --flag <f>` prints exact undo commands from the latest snapshot and never runs them automatically.

## Secrets and redaction

- Keys never pass through the agent. Use `flagsmith login` (Cloud) or source a `0600` credentials file outside git (self-hosted).
- `verdict_lib/redact.py` masks `ser.*` keys, `Token`/`Bearer` headers, environment path keys, 30+ character tokens, environment variables containing `KEY`/`TOKEN`/`SECRET`/`PASS`, and email addresses before anything is written to stdout, errors, snapshots, or `ledger.jsonl`.
- `provision` omits `environment_key` from `state.json` so committed `.verdict/` folders stay free of keys; commands resolve the key at runtime via `flagsmith config --json`.
- `.github/workflows/ci.yml` runs `gitleaks/gitleaks-action@v2` over full git history (`fetch-depth: 0`).
