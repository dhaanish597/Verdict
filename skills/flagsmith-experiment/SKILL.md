---
name: flagsmith-experiment
description: Run a complete A/B test with Flagsmith Experimentation through the Flagsmith CLI, from idea to cleanup. Use when the user wants to test a change, set up an experiment, check experiment results, decide or roll out a winning variation, stop or roll back an experiment, or remove an experiment flag and its dead code. Plans the hypothesis and metric, creates the multivariate flag, metric and experiment, instruments the code after approval, reads results behind sample-ratio and sample-size gates, completes the experiment with the winner after approval, opens a cleanup PR and archives the flag.
license: MIT
compatibility: Requires the Flagsmith CLI v2+, Python 3.9+, git, and a Flagsmith instance with Experimentation and a connected warehouse. gh is optional, for the cleanup PR.
metadata:
  author: dhaanish597
  version: "1.0.0"
---

# Flagsmith Experiment Lifecycle (Verdict)

## Ground Rules

- Run every Flagsmith write through `scripts/verdict.py`. Never call write endpoints directly.
- Read Flagsmith directly with `flagsmith ... --json --jq '<filter>'` asking only for needed fields.
- Never print, log, or echo keys; never read `flagsmith.env` or `.env.local`.
- Never write to Flagsmith before the user approves the plan.
- Never type or fake a hard production approval. Ask the user to run it in their own terminal.
- On any `error=` or `refused` line, stop and show the exact line and `hint=` to the user.
- Label simulated data as `SIMULATED` whenever `source=SIMULATED(...)` appears.
- Keep chat replies short and open at most one reference file per phase.

## Calling Scripts

Run every command from the application repository root, pointing at this skill's script:

```bash
python3 <skill_dir>/scripts/verdict.py <command> --flag <flag>
```

First run preflight once per session:

```bash
python3 <skill_dir>/scripts/verdict.py preflight
```

## Phase Router

Always run `status` first and follow its `next=` field:

```bash
python3 <skill_dir>/scripts/verdict.py status --flag <flag>
```

| State | `next=` | Go to |
| --- | --- | --- |
| `new` | `approve plan` | Plan |
| `planned` | `provision` | Provision |
| `provisioned` | `lint` | Instrument |
| `instrumented` | `launch` | Launch |
| `running` | `readout` | Readout |
| `decided` | `approve ship` | Ship |
| `shipped` / `aborted` | `refs` | Cleanup |
| `cleaned` | `archive` | Archive |

## 1. Plan (`new` -> `planned`)

- Ask only two questions if missing: what change to test (variations) and what event counts as success.
- Check name clashes with `flagsmith feature list --json --jq '.[].name'`.
- Locate exposure and conversion files and the stable visitor ID source.
- Write `.verdict/<flag>/plan.json` matching `assets/plan.example.json` (`control` first, split sums to 100, `min_identities_per_arm >= 50`, `rollout_percentage: 100`).
- Run `python3 <skill_dir>/scripts/verdict.py plan --flag <flag>`, show `.verdict/<flag>/plan.md`, and wait for user approval.
- On approval in dev: `python3 <skill_dir>/scripts/verdict.py approve plan --flag <flag> --quote "<user words>"`. In production, ask the user to run `approve plan --flag <flag> --hard` in their terminal.

## 2. Provision (`planned` -> `provisioned`)

- Run `python3 <skill_dir>/scripts/verdict.py provision --flag <flag>`.
- Idempotent: re-running skips existing feature, keyed variants, metrics, and experiment.
- If a Flagsmith error occurs, open `references/api.md`.

## 3. Instrument (`provisioned` -> `instrumented`)

- Open `references/sdk-wiring.md` for the target SDK (JS/React, Python, or Node).
- Show the proposed code diff before editing: enable events (with `eventProcessorConfig.eventsApiUrl` on self-hosted JS), identify with a persisted ID, read the experiment flag, track the exact metric event, and flush on exit/`pagehide`.
- After the user approves, apply the edit and run `python3 <skill_dir>/scripts/verdict.py lint --flag <flag>`.
- Record diff approval: `python3 <skill_dir>/scripts/verdict.py approve diff --flag <flag> --quote "<user words>"` (or `--hard` in user terminal for production).
- For simulator-only drills with no app code: `approve waiver --flag <flag> --reason "<reason>" --quote "<user words>"`.
- Outside production the diff approval is also the launch approval: once lint passes, continue to Launch in the same reply without asking again.

## 4. Launch (`instrumented` -> `running`)

- Run `python3 <skill_dir>/scripts/verdict.py launch --flag <flag>` (production: only after the user's hard approval).
- Sets default variant weights to `plan.split` so Flagsmith's SRM check runs, starts the experiment, and verifies `status=running`.
- If a gate refuses or production is detected, open `references/safety.md`.

## 5. Readout (`running` -> `decided`)

- Run `python3 <skill_dir>/scripts/verdict.py readout --flag <flag>` (add `--no-refresh` to read cached results without triggering a refresh).
- Report all 5 lines honestly: health, SRM p-value, sample vs target, chance to win, lift with 95% CI, and data source.
- Open `references/readout.md` if the user asks why a verdict was given.
- On `STOP_SRM` or `STOP_WIRING`, open `references/troubleshooting.md` and do not ship.

## 6. Ship (`decided` -> `shipped`)

- Only when verdict is `SHIP` or `KEEP_CONTROL` (readout under 30 minutes old).
- Ask for approval, then run `approve ship --flag <flag> --quote "<user words>"` (or `--hard` in user terminal for production).
- Run `python3 <skill_dir>/scripts/verdict.py ship --flag <flag>`. Confirms `completed` and `verified=5/5` probe evals.

## 7. Cleanup (`shipped` / `aborted` -> `cleaned`)

- Open `references/cleanup.md`.
- Run `python3 <skill_dir>/scripts/verdict.py refs --flag <flag>`.
- On a branch, replace the experiment branch with the winning path, keep business analytics events, show the diff, and run the project's test suite.
- Run `python3 <skill_dir>/scripts/verdict.py pr-body --flag <flag>` and open the PR with `--body-file .verdict/<flag>/pr-body.md` (commit `.verdict/<flag>/` as the audit trail).

## 8. Archive (`cleaned` -> `archived`)

- Only after the cleanup PR is merged into the target branch.
- Record approval: `approve archive --flag <flag> --quote "<user words>"` (or `--hard` in production).
- Run `python3 <skill_dir>/scripts/verdict.py archive --flag <flag> --branch <base>`. Refuses if any code reference remains on `origin/<base>`.

## Abort and Restore

- Kill switch (soft gate everywhere): `python3 <skill_dir>/scripts/verdict.py abort --flag <flag> --to control --reason "<reason>" --quote "<user words>"` (or `--to disable`).
- Undo guidance (prints commands, never executes): `python3 <skill_dir>/scripts/verdict.py restore --flag <flag>`.

## Reading Script Output

- Line 1 is `<command>=ok|refused|error`.
- Follow `next=` for the next valid step; surface `error=` and `hint=` verbatim on any refusal or failure.
- Exit codes: `0` ok, `2` usage, `3` refused by gate/state, `4` Flagsmith error, `5` post-write verification failed.
