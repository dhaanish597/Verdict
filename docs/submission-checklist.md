# Verdict: Toggle Wars Submission Form Answers (Copy-Paste Ready)

Matched directly to the live WeMakeDevs Flagsmith Experiment submission form.
Deadline: **Sun 29 Nov 2026, 8:00 PM IST** (target submit: **4:00 PM IST**).

## PART 1 OF 3: Project Details (6 required, 1 optional)

### 1. Project title *
Verdict

### 2. Which tracks are you entering? *
Tick **[Track 4] Flagsmith Agent Skills**. Recommended: also tick **[Track 2] AI Agents and Feature Flags**. The live rules (rule 05, checked 29 Nov) say "You can enter more than one track, and your project is judged in each track you enter", and Track 2's criteria (CLI/API, saves real time, a human approves changes, clear output) match Verdict. The Track 2 answer is below.

### 3. Demo video *
Form rule: under 3 minutes, on YouTube or Loom, public or unlisted.
`TODO(Paste the YouTube unlisted or Loom URL of the live recording)`

### 4. GitHub repository *
https://github.com/dhaanish597/Verdict (public; companion app: https://github.com/dhaanish597/verdict-demo)

### 5. Live demo or deployment (optional)
https://dhaanish597.github.io/verdict-demo/ (the static pricing app before instrumentation; the experiment itself runs against local Flagsmith, so the hosted page shows the default copy)

### 6. What did you build, and what problem does it solve? *
Verdict is a Flagsmith Agent Skill (`skills/flagsmith-experiment/`) that takes a coding agent through the entire A/B testing lifecycle: plan, provision, instrument, launch, readout, ship, cleanup PR, and archive, plus an abort kill switch and restore plan.

Most A/B tests fail in one of three places:
1. Wired wrong: a variation missing a key records zero exposures, an unstable user ID splits one visitor across arms, or a case-mismatched conversion event produces flat conversions.
2. Called wrong: teams ship at 84% with a credible interval crossing zero, ignore a sample ratio mismatch (SRM) warning, or peek before reaching their pre-registered sample size.
3. Never cleaned up: the losing branch and experiment flag linger in the codebase for months because cleanup is manual.

Product engineers, tech leads, and platform engineers use Verdict so coding agents handle planning, code edits, and PR cleanup while deterministic Python scripts (stdlib only, Python 3.9+) execute every Flagsmith write behind hash-bound approvals, static wiring lint, Flagsmith's own statistical thresholds, and post-write verification.

### 7. Which parts of Flagsmith did you use? *
Every lifecycle step is a Flagsmith operation driven through the Flagsmith CLI v2 (`flagsmith`):
- Preflight & auth: `flagsmith --version`, `auth status --json`, `config --json`, `environment get --json` (checking `minimum_change_request_approvals`), `api api/v1/environments/<key>/warehouse-connections/`, and `api version/` (`experimentation_enabled`).
- Provisioning: `feature create --value control --enabled`, `feature variant add --key <k> --weight 0`, `feature get --json --jq`, `api .../experiment-metrics/` (`POST --input -`), and `api .../experiments/` (`POST --input -`).
- Launch: `flag update --weight <key>=<split> --yes` (syncing default weights so Flagsmith's SRM check computes `srm_p_value`) and `api .../experiments/<id>/start/`.
- Readout: `api .../exposures/refresh/`, `api .../results/refresh/` (respecting the 5-minute refresh cooldown), `GET .../results/`, and `GET .../exposures/`.
- Ship & abort: `api .../experiments/<id>/complete/` with `rollout_decision` (`variant`, `control`, or `disable`), verified with 5 probe identities via `flagsmith eval <flag> --identity verdict-probe-<n> --json` (with fallback to `flag update --weight` on servers older than 2.295.0).
- Archive: `feature update <flag> --archive`, verified by absence from `feature list --json` only after `git grep` confirms zero code references remain on `origin/<branch>`.
- Companion app & simulator (`verdict-demo`): `@flagsmith/flagsmith` 12.6.0 (`useExperiment`, `identify`, `trackEvent`, `flushEvents`) and Python SDK `flagsmith` 6.7.0 (`get_experiment_flag`, `track_event`, `flush_events`, `close`) against self-hosted Flagsmith 2.295.2 with the `flagsmith_database` warehouse.

## PART 2 OF 3: Track Details (answer Track 4, and Track 2 if ticked; skip Tracks 1 and 3)

### [Track 2] AI Agents and Feature Flags: How does your agent work with Flagsmith?
Verdict is an Agent Skill that a coding agent (tested with Claude Code) follows to run a whole A/B test with the **Flagsmith CLI**: plan, create the multivariate flag, keyed variations, metric and experiment, wire the SDK into the app, launch, read the results, ship the winner, open a PR that deletes the losing code, and archive the flag. The agent only reads Flagsmith directly (`flagsmith ... --json --jq`); every write goes through one script, `verdict.py`, which calls the CLI and verifies each write.

Time saved: the setup that Flagsmith's own prompt walks through by hand (flag, variations, metric, experiment, SDK wiring), plus the readout, ship, cleanup PR and archive, happens from about seven plain requests. The measured token and turn numbers are in `docs/token-report.md`.

Where a human approves: the agent cannot write anything before the plan is approved, cannot launch before the code diff is approved, and cannot ship or archive without approval. Each approval is bound to a SHA-256 hash of exactly what was approved, so changing the plan or the code voids it. In production the agent cannot approve at all: the human runs `verdict.py approve --hard` in their own terminal and types the environment name. The readout refuses to call a winner on a sample-ratio mismatch, too little data, or an interval that crosses zero.

### [Track 4] Flagsmith Agent Skills: What does your skill do?
Verdict (`skills/flagsmith-experiment/SKILL.md`, 121 lines, validated with `skills-ref validate`) guides any Agent Skills-compatible coding agent through the full 8-phase experiment workflow:
1. Plan (`verdict.py plan`): validates `plan.json`, renders `plan.md` with its canonical SHA-256, and requires human approval before any write.
2. Provision (`verdict.py provision`): snapshots state and idempotently creates the multivariate flag, keyed variations, goal/guardrail metrics, and experiment via `flagsmith feature create`, `feature variant add --key`, and `flagsmith api --input -`.
3. Instrument & lint (`verdict.py lint`): agent shows the SDK diff for human approval; script runs 7 static wiring checks (SDK version, `enableEvents`, exact flag name, exact case-sensitive event name, stable identifier, flush/close call, no hardcoded keys).
4. Launch (`verdict.py launch`): syncs default weights to `plan.split` for SRM computation, starts the experiment, verifies `status=running`, and rolls weights back to 0 if start fails.
5. Readout (`verdict.py readout`): enforces 9 ordered statistical gates (`WAITING`, `STOP_SRM`, `STOP_WIRING`, `COLLECTING`, `HOLD_GUARDRAIL`, `SHIP`, `LEANING`, `KEEP_CONTROL`, `INCONCLUSIVE`) using Flagsmith's own thresholds plus pre-registered sample and CI-clear-of-zero rules.
6. Ship (`verdict.py ship`): completes the experiment with `rollout_decision` and verifies 5/5 probe identities via `flagsmith eval`.
7. Cleanup (`verdict.py refs`, `pr-body`): removes the losing branch on a git branch, runs tests, and renders a PR body containing the readout, approvals, redacted ledger summary, and restore commands.
8. Archive (`verdict.py archive`): refuses if `git grep` finds any remaining reference on `origin/<branch>`, then runs `flagsmith feature update <flag> --archive`.

Production safety:
- Every approval is bound to a canonical SHA-256 hash (`plan_sha`, `diff_sha`, or `ship_sha`). Editing the plan or working tree invalidates prior approvals.
- Production environments (matching `prod|production|live` or `protected_environments`) require a hard TTY approval (`verdict.py approve <gate> --hard`) where the human types the exact environment name in their own terminal; non-TTY agent shells are refused with exit code 3.
- Environments with `minimum_change_request_approvals` set refuse direct writes.
- Every write snapshots state first (for `verdict.py restore`), logs a redacted line to `ledger.jsonl`, omits `environment_key` from `state.json`, and is guarded by a `gitleaks` CI scan.
- Abort (`verdict.py abort --to control|disable`) stays soft-gated everywhere so kill switches stay fast.

Agents & models tested:
- Claude Code 2.1.332 with `claude-sonnet-5-5` (headless evals and the recorded demo run). Not tested with Codex CLI or Gemini CLI.

### [Track 4] Flagsmith Agent Skills: Token count for your demo run
Demo run shown in the video (Claude Code 2.1.332, claude-sonnet-5-5, 8 prompts from plan to archive plus the Production plan): **3,326,165 total tokens** (90 input, 20,785 output, 3,168,055 cache read, 137,235 cache write), $1.07, measured with `evals/session_tokens.py` on the session transcript.

For comparison, measured headless evals on the same task (docs/token-report.md, median of 2 runs, claude-sonnet-5-5): Verdict 2,124,812 total tokens (13,742 output), $0.82, 27 agent turns, checklist 10.5/12. Flagsmith's setup prompt without the skill: 5,028,642 total tokens (29,183 output), $1.76, 49.5 turns, 9.5/12. The Verdict run that finished plan to archive used 2,326,903 tokens and $0.88.

## PART 3 OF 3: Feedback (1 required)

### What did you like about Flagsmith, and what would you improve? *
What worked well:
- Self-hosted open-source Flagsmith 2.295.2 ran experimentation cleanly in Docker with the built-in `flagsmith_database` Postgres warehouse and no plan wall for local development.
- `POST .../experiments/<id>/complete/` with `rollout_decision` (shipped in 2.295.0) made shipping a winner or aborting back to control a single atomic, auditable API call.
- Flagsmith CLI v2 (`--json --jq`, `flagsmith api --input -`, and `flagsmith eval --identity --json`) made it straightforward to keep agent output tiny and verify live rollouts deterministically.

What got in the way / what we would improve:
1. SRM expected split reads environment default weights instead of the experiment rollout: creating an experiment resets earlier variant weights to 0, leaving `srm_p_value` as `null` until you explicitly run `flagsmith flag update --weight <key>=<split> --yes` before starting. Computing SRM directly from `experiment_rollout` allocations would avoid this trap.
2. JavaScript SDK (`@flagsmith/flagsmith` 12.6.0) silently ignores a top-level `eventsApiUrl` option and sends events to Flagsmith Cloud (403) unless nested inside `eventProcessorConfig: { eventsApiUrl }`. A startup warning or accepting top-level `eventsApiUrl` would save debugging time.
3. Python SDK (`flagsmith` 6.7.0) with `EventProcessorConfig(max_buffer_items=1)` (as suggested in the setup prompt) dropped 73 of 240 exposures and all conversions under burst traffic; updating the docs to recommend default buffer size + periodic `flush_events()` + `close()` would prevent silent event loss.
4. `flagsmith feature get --json` omits an `is_archived` field, so verifying archival requires checking absence from `feature list --json`. Exposing `is_archived` directly and adding first-class `flagsmith experiment` CLI subcommands would make agent workflows even cleaner.
