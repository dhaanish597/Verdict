# Verdict Architecture

Verdict separates judgment from execution. The coding agent plans, edits application code, and runs read-only Flagsmith queries with `--json --jq`. Every Flagsmith write, gate check, snapshot, and ledger entry passes through `skills/flagsmith-experiment/scripts/verdict.py`, which invokes the `flagsmith` CLI binary.

## System flow

```mermaid
flowchart LR
    U[Human] -->|Plain request & approvals| A[Coding Agent + SKILL.md]
    A -->|Read-only: flagsmith --json --jq| CLI[Flagsmith CLI v2]
    A -->|Write / Gate commands| V[scripts/verdict.py]
    U -->|Hard TTY approval in prod| V
    V -->|Subprocess list args| CLI
    CLI --> FS[(Flagsmith Server + Warehouse)]
    V --> ST[(.verdict/<flag>/ audit trail)]
```

## Responsibilities

| Actor | Does | Never does |
| --- | --- | --- |
| Coding agent | Asks hypothesis and metric questions, locates code, writes `plan.json`, edits code for instrumentation and cleanup, runs read-only `flagsmith --json --jq` queries | Calls Flagsmith write endpoints directly, prints keys, approves on the user's behalf |
| `scripts/verdict.py` | Validates and hashes plans, enforces approval gates and state transitions, snapshots before writes, runs CLI writes, verifies after writes, applies readout gates, writes redacted ledger entries | Edits application code, guesses past errors |
| Human | Approves plan, diff, ship, and archive; runs hard TTY approvals for production; merges cleanup PRs | Runs raw write endpoints by hand |

## State machine

State is persisted in `.verdict/<flag>/state.json` and enforced by `verdict_lib/state.py`. Every write command checks the current state first and refuses out-of-order transitions with `next=`.

| State | Entered by | Allowed next commands |
| --- | --- | --- |
| `new` | `plan` | `approve plan` |
| `planned` | `approve plan` | `provision` |
| `provisioned` | `provision` | `lint`, `approve diff`, `approve waiver` |
| `instrumented` | `approve diff` (with passing `lint`) or `approve waiver` | `launch` |
| `running` | `launch` | `readout`, `abort` |
| `decided` | `readout` (`SHIP` or `KEEP_CONTROL`) | `approve ship`, `ship`, `abort` |
| `shipped` | `ship` | `refs`, `pr-body`, `archive` |
| `cleaned` | `pr-body` | `archive` |
| `archived` | `archive` | none |
| `aborted` | `abort` | `refs`, `pr-body`, `archive` |

## Audit files in `.verdict/<flag>/`

All per-experiment files live under `.verdict/<flag>/` in the application repo and are committed with the cleanup PR:

- `plan.json` and `plan.md`: structured plan and human-readable render with SHA-256.
- `state.json`: lifecycle state, Flagsmith numeric IDs, last refresh timestamp, last readout verdict (never stores `environment_key`).
- `approvals.jsonl`: hash-bound approval records (`gate`, `sha`, `level`, `actor`, `quote`, `time`).
- `ledger.jsonl`: one redacted JSON line per Flagsmith CLI command.
- `snapshots/*.json`: pre-write feature, flag, and experiment snapshots used by `restore`.
- `readouts/*.json`: timestamped readout records with exposures, SRM, inference stats, and verdict.
- `pr-body.md`: rendered PR body from `assets/pr-body.md.tmpl`.

## Output contract and exit codes

Every subcommand prints at most 6 lines of `key=value` pairs (except `refs`, which prints up to 20 `file:line` matches plus a summary line).

| Exit code | Meaning |
| --- | --- |
| `0` | Success (`<cmd>=ok`) |
| `2` | Usage error |
| `3` | Refused by a gate, lint check, or state machine (`<cmd>=refused error=... hint=...`) |
| `4` | Flagsmith CLI or API error (`<cmd>=error error=... hint=...`) |
| `5` | Post-write verification failed |
