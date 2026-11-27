# Verdict: Toggle Wars Submission Form Answers (Copy-Paste Ready)

Matched directly to the live WeMakeDevs Flagsmith Experiment submission form.
Deadline: **Sun 29 Nov 2026, 8:00 PM IST** (target submit: **4:00 PM IST**).

## PART 1 OF 3: Project Details (6 required, 1 optional)

### 1. Project title *
Verdict

### 2. Which tracks are you entering? *
Track 4: Flagsmith Agent Skills (enter Track 04 only; one project, one track).

### 3. Demo video *
- **Status:** NOT YET RECORDED. Screen recording of the live app/dashboard and real human narration must be captured on the host Mac following `docs/demo-script.md` (which contains the exact 2:40 shot list, word-for-word narration script, `"Simulated traffic"` overlay cues, and FFmpeg assembly commands).
- Note: `docs/media/verdict-demo.mp4` is a slide-style storyboard preview only and does **not** satisfy the live screen-recording + human-narration requirement.
- Action needed: Record the live screen demo + human narration, upload to YouTube (unlisted) or Loom, and paste the playable URL:
  `TODO(Paste YouTube unlisted or Loom URL after recording and uploading the live demo video)`

### 4. GitHub repository *
`github.com/dhaanish597/Verdict` (confirm public visibility after pushing `main` and tags).

### 5. Live demo or deployment (optional)
`verdict-demo` includes `.github/workflows/deploy-pages.yml` to deploy the static Vite pricing app to GitHub Pages automatically once pushed and Pages is enabled (Source: GitHub Actions).
- `TODO(Optional: paste GitHub Pages URL after enabling Pages on verdict-demo, or leave blank)`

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

## PART 2 OF 3: Track Details (Track 4 only; skip Tracks 1, 2, 3)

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
- `TODO(Fill exact Claude Code model ID from Phase 6/7 live runs, plus any Codex CLI / Gemini CLI portability check results)`

### [Track 4] Flagsmith Agent Skills: Token count for your demo run
`TODO(Paste exact measured input/output/cache tokens, cost USD, turns, and 12/12 checklist score from docs/token-report.md after running evals/run_eval.py and evals/report.py in Phase 7. Never estimate.)`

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
