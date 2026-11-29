# Verdict: a Flagsmith Agent Skill for the whole experiment lifecycle

[![CI](https://github.com/dhaanish597/Verdict/actions/workflows/ci.yml/badge.svg)](https://github.com/dhaanish597/Verdict/actions/workflows/ci.yml)
**Toggle Wars, Track 04: Flagsmith Agent Skills** | **Demo video (2:39):** [https://youtu.be/4rpv4PbG6B8](https://youtu.be/4rpv4PbG6B8)

From "I want to test this" to a winner live, dead code deleted and the flag archived, with a human approving every risky step.

![Verdict demo: readout says SHIP on simulated traffic, matching Flagsmith's results page](docs/media/verdict-demo.gif)

## Judging criteria

| Criterion | Where Verdict meets it | Proof |
| --- | --- | --- |
| Use of Flagsmith | Every phase is a Flagsmith operation through the CLI | [How Flagsmith is used](#how-flagsmith-is-used), [api-contract.md](docs/api-contract.md) |
| Impact | Fixes the three ways experiments fail, for free and open-source users too | [The problem](#the-problem) |
| Creativity | Full lifecycle skill, readout gates, hard production approval, `complete` rollout decision API | [docs/architecture.md](docs/architecture.md) |
| Demo video | Problem, live run, Flagsmith on screen, under 3 minutes | [https://youtu.be/4rpv4PbG6B8](https://youtu.be/4rpv4PbG6B8) (also [docs/media/verdict-demo-live.mp4](docs/media/verdict-demo-live.mp4)) |
| Completes the whole job | Plan to archive, with a cleanup PR and verification | [Merged cleanup PR #1](https://github.com/dhaanish597/verdict-demo/pull/1) from eval run verdict-4 |
| Token efficiency | Measured against Flagsmith's own setup prompt | [docs/token-report.md](docs/token-report.md): median $0.82 and 2.1M tokens vs $1.76 and 5.0M for the baseline |
| Creative use of the CLI | `--json --jq` reads, `api --input -`, `eval --identity` as a live assertion, chained with `git grep` | [cli.py](skills/flagsmith-experiment/scripts/verdict_lib/cli.py), [ship.py](skills/flagsmith-experiment/scripts/verdict_lib/ship.py) |
| Safety around production | Hash-bound approvals, hard TTY gate, production guard, snapshots, verify after write | [docs/safety.md](docs/safety.md), [tests/test_core_safety.py](tests/test_core_safety.py) |

## The problem

Most A/B tests fail in one of three places:

- **Wired wrong:** a variation without a key records no exposures, an unstable identifier splits one user across arms, or unflushed events are lost ([Flagsmith setup prompt](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent)).
- **Called wrong:** teams ship at 84% with a credible interval crossing zero, or ignore a sample ratio mismatch warning ([Flagsmith statistics glossary](https://docs.flagsmith.com/experimentation/statistics)).
- **Never cleaned up:** losing branches and experiment flags stay in the codebase for months because cleanup is manual ([Flagsmith analysis docs](https://docs.flagsmith.com/experimentation/analyse-an-experiment)).

Flagsmith's setup prompt fixes the first. Verdict fixes all three in one Agent Skill.

## What it does

1. **Plan:** the agent asks what to test and what counts as success, finds the code, and writes `plan.json`. `verdict.py plan` validates it, renders `plan.md`, and prints its SHA-256. You approve.
2. **Provision:** `verdict.py provision` snapshots state and idempotently creates the multivariate flag, keyed variations, metric(s), and experiment (not started).
3. **Instrument:** the agent shows a code diff (events enabled, persisted identify, `useExperiment`, `trackEvent`, flush). You approve. `verdict.py lint` runs 7 static wiring checks.
4. **Launch:** `verdict.py launch` syncs default weights to `plan.split` (so Flagsmith computes SRM), starts the experiment, and verifies `status=running`.
5. **Readout:** `verdict.py readout` respects the 5-minute refresh limit, reads results and exposures, and prints a 5-line verdict (`SHIP`, `KEEP_CONTROL`, `COLLECTING`, `LEANING`, `INCONCLUSIVE`, `HOLD_GUARDRAIL`, `STOP_SRM`, or `STOP_WIRING`).
6. **Ship:** after approval (in your own terminal for production), `verdict.py ship` calls `complete/` with the rollout decision and verifies 5 probe identities via `flagsmith eval`.
7. **Cleanup:** the agent removes the experiment branch on a new git branch, keeps the winning path, runs tests, and renders `.verdict/<flag>/pr-body.md` with the readout and ledger summary.
8. **Archive:** after the PR merges, `verdict.py archive` checks `origin/<branch>` with `git grep` to confirm zero code references remain, then archives the flag.

At any time, `abort` rolls the experiment back to control or disabled (a soft-gated kill switch), and `restore` prints the exact undo commands for the last snapshot without executing them.

## Install in 60 seconds

Prerequisites: Python 3.9+, `git`, and the [Flagsmith CLI v2+](https://github.com/Flagsmith/flagsmith-cli).

1. Copy the skill folder into your app repository's skills directory (`.claude/skills/` for Claude Code, or `.agents/skills/` for other Agent Skills clients):

```bash
mkdir -p /path/to/your-app/.claude/skills
rm -rf /path/to/your-app/.claude/skills/flagsmith-experiment
cp -R skills/flagsmith-experiment /path/to/your-app/.claude/skills/flagsmith-experiment
```

2. Authenticate the Flagsmith CLI:
   - **Flagsmith Cloud:** run `flagsmith login`.
   - **Self-hosted:** load your local credentials file into the shell environment. Never copy credentials into git.
3. Bind your app repository to your project and environment:

```bash
cd /path/to/your-app
flagsmith init --project <project-id> --environment <environment-key>
```

4. Run preflight from your app repository root:

```bash
python3 .claude/skills/flagsmith-experiment/scripts/verdict.py preflight
```

Expected output (6 lines or fewer):

```text
preflight=ok cli=2.0.0 server=2.295.2 env=Development class=dev warehouse=connected
```

## Try it

With the skill installed in your app repo (see the companion app repo `verdict-demo`), use plain requests:

1. *"Use the flagsmith-experiment skill to test 'Start free' against 'Start 14-day free trial' on the Pro card button. Success is signup_started."*
   Expected: the agent runs `preflight` and `plan`, shows `plan.md` with its SHA-256, waits for your approval, provisions the flag/metric/experiment, shows the code diff, runs `lint`, and launches.
2. *"How is the experiment doing?"*
   Expected: a 5-line readout with health, sample size, chance to win, relative lift with 95% credible interval, and `next=`. When traffic comes from `verdict-demo/simulator/simulate.py`, the readout is labelled `source=SIMULATED(seed=42)`.
3. *"Ship it, clean up the code, and archive the flag after merge."*
   Expected: `ship=ok decision=variant:trial_14d verified=5/5`, a cleanup branch with passing tests and `.verdict/<flag>/pr-body.md`, and `archive=ok feature=<id> archived=true` once zero code references remain on `origin/<branch>`.

## How Flagsmith is used

Every write goes through `scripts/verdict.py` invoking the `flagsmith` CLI binary (zero HTTP libraries, zero SDK admin calls in `skills/`).

| Phase | CLI command or endpoint | Code |
| --- | --- | --- |
| Preflight | `flagsmith --version`, `auth status`, `config`, `environment get`, `api .../warehouse-connections/`, `api version/` | [preflight.py:24-52](skills/flagsmith-experiment/scripts/verdict_lib/preflight.py) |
| Provision | `feature create`, `feature variant add --key --weight 0`, `feature get` | [provision.py:44-61](skills/flagsmith-experiment/scripts/verdict_lib/provision.py) |
| Provision | `api .../experiment-metrics/` (`GET`, `POST --input -`), `api .../experiments/` (`GET`, `POST --input -`) | [provision.py:87-144](skills/flagsmith-experiment/scripts/verdict_lib/provision.py) |
| Launch | `flag update --weight <key>=<split> --yes`, `api .../experiments/<id>/start/` | [launch.py:39-84](skills/flagsmith-experiment/scripts/verdict_lib/launch.py) |
| Readout | `api .../exposures/refresh/`, `api .../results/refresh/`, `GET .../results/`, `GET .../exposures/` | [readout.py:186-228](skills/flagsmith-experiment/scripts/verdict_lib/readout.py) |
| Ship / Abort | `api .../experiments/<id>/complete/` (`rollout_decision`), `eval --identity verdict-probe-<n>`, fallback `flag update --weight` | [ship.py:35-134](skills/flagsmith-experiment/scripts/verdict_lib/ship.py) |
| Archive | `feature update <flag> --archive`, `feature list` verification | [cleanup.py:147-152](skills/flagsmith-experiment/scripts/verdict_lib/cleanup.py) |

## Safety model

Full details are in [docs/safety.md](docs/safety.md).

- **Hash-bound approvals:** every approval binds to the SHA-256 of `plan.json`, the working-tree git diff, or `(experiment_id, decision, readout_id)`.
- **Hard production gate:** production environments (matching `prod|production|live` or `protected_environments`) require running `verdict.py approve` in a real TTY and typing the environment name. This stops accidents and well-behaved agents, not a hostile agent; pair it with RBAC-scoped keys on paid plans.
- **Change-request detection:** if `minimum_change_request_approvals` is set on the environment, direct writes are refused.
- **Snapshots, ledger, redaction:** every write captures a snapshot first (`restore` prints undo commands), logs a redacted line to `ledger.jsonl`, and omits `environment_key` from `state.json`.

## Token report

Measured on 29 Nov 2026 with Claude Code 2.1.332 and `claude-sonnet-5-5`, same scripted task for both conditions, simulated traffic. The baseline is Flagsmith's own experiment setup prompt with no skill. Full method, per-run numbers and caveats: [docs/token-report.md](docs/token-report.md). Raw headless JSON, hand-scored checklists with evidence, and tool-call logs: [evals/results/](evals/results/).

| Condition (median of 2 runs) | Total tokens | Output tokens | Cost (USD) | Agent turns | Checklist |
| --- | ---: | ---: | ---: | ---: | ---: |
| Verdict skill | 2,124,812 | 13,742 | $0.82 | 27 | 10.5/12 |
| Flagsmith setup prompt (baseline) | 5,028,642 | 29,183 | $1.76 | 49.5 | 9.5/12 |

- **Like for like:** the Verdict run that finished the whole job (verdict-4: plan to archive, [cleanup PR #1](https://github.com/dhaanish597/verdict-demo/pull/1)) used 2.33M tokens and $0.88, against 4.57M and 5.49M tokens ($1.73 and $1.78) for the two baseline runs.
- **Where the baseline lost points:** it never got Flagsmith's SRM check (it did not set default weights, so `srm_p_value` was null), set no sample size before deciding, and printed environment keys in both runs.
- **Where Verdict lost points:** in verdict-5 the simulated sample came out `INCONCLUSIVE` (93.5% chance to win, interval crossing zero), so it refused to ship, and the script had no abort turn. That is the gate working, and it costs three checklist items.

The offline harness and report builder are in [evals/run_eval.py](evals/run_eval.py) and [evals/report.py](evals/report.py), with task definitions in [evals/tasks/](evals/tasks/).

## Readout rules

Verdict does not compute its own Bayesian statistics. It reads Flagsmith's results payload and evaluates 9 ordered gates (first match wins):

| # | Condition | Verdict | Source |
| --- | --- | --- | --- |
| 0 | Experiment not running or `results` is null | `WAITING` | Flagsmith server |
| 1 | `srm_p_value < 0.001` | `STOP_SRM` | Flagsmith constant |
| 2 | Any arm has 0 exposures, or excluded identities > 5% | `STOP_WIRING` | Verdict rule |
| 3 | Any arm < 50 identities, < 5 conversions, `inference` null, or < `min_identities_per_arm` | `COLLECTING` | Flagsmith floors + Verdict pre-registered sample |
| 4 | Best variant chance to win <= 5% on a guardrail metric | `HOLD_GUARDRAIL` | Organizer guidance |
| 5 | Best variant chance to win >= 95% and 95% CI clear of zero on the good side | `SHIP` | Flagsmith threshold + Verdict CI rule |
| 6 | Chance to win >= 95%, but 95% CI touches zero | `LEANING` | Organizer guidance |
| 7 | Every variant chance to win <= 5% | `KEEP_CONTROL` | Flagsmith threshold |
| 8 | Anything else | `INCONCLUSIVE` | Flagsmith threshold |

## Verified against

| Component | Version / Status | Date |
| --- | --- | --- |
| Flagsmith CLI | `v2.0.0` | 2026-11-26 |
| Flagsmith Server (self-hosted, Docker) | `2.295.2` (`experimentation_enabled: true`, `flagsmith_database` warehouse) | 2026-11-26 |
| JavaScript / React SDK (`verdict-demo`) | `@flagsmith/flagsmith` `12.6.0` | 2026-11-26 |
| Python SDK (`verdict-demo/simulator`) | `flagsmith` `6.7.0` | 2026-11-26 |
| Python runtimes | `3.9.6` and `3.12.16` | 2026-11-26 |
| Flagsmith Cloud | Not yet verified. All runs above used self-hosted Flagsmith; Cloud needs a `flagsmith login` with an account that has Experimentation and a warehouse enabled. | 2026-11-29 |

## Run the tests

The test suite uses a fake `flagsmith` CLI and a fake `claude` binary, so it runs completely offline in seconds:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
make check
```

Note: `skills-ref` comes from the `agentskills/agentskills` repository (`skills-ref` subdirectory).

`make check` runs `ruff check .`, `pytest -q` (48 tests), `python3 tools/check_limits.py`, and `skills-ref validate skills/flagsmith-experiment`.

## Limitations

- Guardrail logic holds if a guardrail metric is losing (`<= 5%`), without custom multi-metric tradeoffs.
- Go, Java, and Flutter SDKs are covered in `references/sdk-wiring.md` without companion demo apps.
- Native Flagsmith Change Requests are detected and respected (direct writes refused), not driven via API.
- Gradual ramp-ups and scheduled rollouts are out of scope.
- Simulated traffic is used for local demos and evals and is always labelled `SIMULATED`.

## Ready to merge

`skills/flagsmith-experiment/` is self-contained, licensed under [MIT](LICENSE), validated by `skills-ref validate`, uses Python 3.9+ standard library only (zero pip runtime dependencies), and keeps `SKILL.md` at 121 lines.
