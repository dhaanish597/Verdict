# Verdict: Toggle Wars Implementation Plan (Source of Truth)

Nov 26, 2026 · @DHAANISH AHAMED B

## 1. How to use this plan

This is the single source of truth for building **Verdict**, a solo Track 04 entry for Toggle Wars. The hard deadline is **Sun 29 Nov 2026, 8:00 PM IST**, and the plan submits at **4:00 PM IST** that day. All times in this document are IST.

### What wins when sources disagree

1. The live rules page and the live submission form on wemakedevs.org.
2. What Phase 0 records from Flagsmith itself (`docs/api-contract.md` and `tests/fixtures/api/`). Real responses beat any document.
3. This plan.
4. The research reports (Gemini, the earlier Claude report). Reference only.

If a later phase proves a fact in this plan wrong, fix the plan first (add a line to the change log in section 17), then keep building. Never let the code and the plan drift apart silently.

### The loop for every phase

1. **Project chat.** In the Claude project, open a new chat called `Phase N: <name>`. Paste your status: the last exit gate result, anything that broke, the current git tag. Ask it to check the phase prompt against where you actually are.
2. **Before Claude Code.** Do the human checklist for that phase yourself. Some steps (logins, approvals, Docker) only you can do.
3. **Claude Code.** From the repo root, start a fresh session (`claude`), switch to plan mode (Shift+Tab twice), and paste the phase prompt. Approve its plan only if it stays inside the phase scope.
4. **While it runs.** Watch for scope creep, new dependencies, and any attempt to read `.env*`, `flagsmith.env` or files outside the repo. Stop it if it starts guessing around an error.
5. **After Claude Code.** Run the phase's checks yourself. Read every diff. If you can't explain a piece of code, ask Claude Code to explain it before you commit. The rules say you must understand and explain what you built.
6. **Exit gate.** All gate items true, then commit, tag `phase-N`, add three lines to `BUILDLOG.md` and any new decision to `DECISIONS.md`.
7. **Close the chat.** Paste the gate result back into the phase chat so the next phase starts from facts.

### Rules for every Claude Code session

These go into the repo's `CLAUDE.md` in Phase 1, so Claude Code reads them on every start.

- Read `CLAUDE.md` and the current phase section of `docs/PLAN.md` before touching code.
- Every Flagsmith call in the skill goes through the `flagsmith` CLI binary. No direct HTTP, no `requests`, no SDK admin calls inside `skills/`.
- Code inside `skills/` is Python 3.9+ standard library only. No pip dependencies.
- No file over 250 lines, no function over 40 lines.
- No demo names (`pricing_cta`, `signup_started`, environment keys) inside `skills/`. They live in `example/`, `evals/` and `tests/` only.
- Never print, log or commit a key. Never copy `flagsmith.env` into the repo.
- Write the failing test first, against the fake CLI, then the code.
- On any error: stop, show the exact error, propose a fix. No silent workarounds.
- Nothing is done until `make check` passes.

## 2. Locked decisions

These are settled. Reopen one only with new evidence, and log it in `DECISIONS.md` and the change log.

| # | Decision | Choice | Why |
| --- | --- | --- | --- |
| D1 | Track | Track 04, Flagsmith Agent Skills | Fewest entries (no public Track 04 repo found on 26 Nov). Winners get merged into Flagsmith's official skills repo. It matches a listed idea word for word: set up an experiment and roll the winner out to everyone. |
| D2 | Names | Product **Verdict**, repo `verdict`, skill folder `flagsmith-experiment` | A brand for the video and README. A plain, descriptive skill name for a catalog merge. |
| D3 | Scope | One skill for the whole experiment job: plan, provision, instrument, launch, readout, ship, cleanup PR, archive, plus abort | Flagsmith's own planned experimentation skill covers setup. Verdict finishes the job, which is the first Track 04 judging bullet. |
| D4 | Split of work | The agent does the judgment work (plan, code edits, PR text). Scripts do every Flagsmith write, every gate and every check. The agent reads Flagsmith directly with `--json --jq`. | The agent must visibly be guided, and the risky parts must be deterministic. |
| D5 | Script language | Python 3.9+ standard library, one entry point `scripts/verdict.py` with subcommands | Safe JSON, hashing and tests. Bash 3.2 on macOS is fragile with JSON, and it would add a `jq` dependency. |
| D6 | Rolling out the winner | `POST .../experiments/<id>/complete/` with `rollout_decision`, new in Flagsmith 2.295.0 (23 Nov 2026) | One audited server call that freezes the results and serves the winner to everyone. Fallback for older servers: complete, then `flagsmith flag update <flag> --weight <key>=100`. |
| D7 | Approvals | Soft gate (chat approval, stored with the plan hash) for non-production. Hard gate for production: you run `verdict.py approve` in your own terminal and type the environment name. | An approval the agent cannot type for you, where it matters. Actions that lower risk (abort to control) need only the soft gate. |
| D8 | Where Flagsmith runs | Self-hosted Flagsmith in Docker on your Mac (Flagsmith database warehouse) for building and the demo. Flagsmith Cloud as a compatibility target. | Cloud's managed warehouse can take a few hours to process the first event. Experimentation ships in open source. The free self-hosted plan allows one project (found 26 Nov). |
| D9 | Example app | Vite + React + TypeScript + Tailwind pricing page, `@flagsmith/flagsmith` 12.4.0+ | Smaller than Next.js, no server rendering traps, `useExperiment` works client side. |
| D10 | Traffic | Python simulator on the real `flagsmith` SDK (6.3.0+), seeded, labelled SIMULATED everywhere | Allowed by the rules if disclosed. Real SDK events, honest labels. |
| D11 | Agents | Claude Code primary. Codex CLI and Gemini CLI for a compatibility pass. | Shows the skill is portable, using tools you already have. |
| D12 | Token evidence | Measured from Claude Code's JSON output, against a baseline run of Flagsmith's own setup prompt | Token count is judged. No modelled numbers anywhere. |
| D13 | Statistics | Verdict never computes its own Bayesian numbers. It reads Flagsmith's results and applies gates built on Flagsmith's own thresholds, plus two stricter rules. | Judges are Flagsmith engineers. Their engine, their thresholds, our discipline on top. |
| D14 | License | MIT | Same as the Flagsmith CLI repo, where the `flagsmith skills` work is happening. |
| D15 | Dates | Feature freeze Sat 28 Nov 22:00. Submit Sun 29 Nov 16:00. | Four hours of buffer before the 20:00 cutoff. |

## 3. Verified hackathon facts

Checked against the live [event page](https://www.wemakedevs.org/hackathons/flagsmith) and the organizer's [How to Win Toggle Wars](https://www.wemakedevs.org/blogs/how-to-win-toggle-wars) post on 26 Nov 2026. Submissions close **Sun 29 Nov, 8:00 PM IST**, and late entries are rejected.

### Dates (IST)

| When | What |
| --- | --- |
| Thu 26 Nov, 08:00 | Hacking started. A head start before this was allowed. |
| Sun 29 Nov, 20:00 | Submissions close. No late entries. One X post said 11:59 PM; ignore it. |
| After that | Results "soon after": one winner per track, plus the AirPods draw. No date given. |

### Rules that bind this build

- Solo is allowed (teams of 1 to 4). One project, entered in one track.
- Flagsmith must be a core part of the project.
- AI coding tools are allowed, but you must understand and be able to explain what you built.
- Frameworks, open-source libraries, public APIs and datasets are allowed.
- Submission: a public GitHub repo, a README with setup steps and how Flagsmith is used, and a short demo video of the working project.
- What you build is yours. Harassment, plagiarism or tampering with judging means disqualification. The [WeMakeDevs Code of Conduct](https://www.wemakedevs.org/coc) applies.

### How it is judged

Every track uses the same four-part scorecard. Track 04 adds four bullets of its own.

| Common criterion | The question judges ask | Where Verdict answers it |
| --- | --- | --- |
| Use of Flagsmith | Is Flagsmith core, and do the flags or experiments do real work? | Every phase of the job is a Flagsmith operation through the CLI. Delete Flagsmith and nothing is left. |
| Impact | Does it solve a real problem a developer or team would use? | Experiments wired wrong, called wrong and never cleaned up, all evidenced in Flagsmith's own docs. |
| Creativity | Is the idea new, or a familiar idea taken somewhere new? | A full lifecycle skill with hard approval gates, readout gates and a cleanup PR. Uses an API Flagsmith shipped on 23 Nov. |
| Demo video | Does it show the problem, what you built, and how Flagsmith fits? | Section 15 script, under 3 minutes. |

| Track 04 bullet | What it means for the build |
| --- | --- |
| Completes the whole job | Idea in, winner live, dead code removed, flag archived. No step left to a human except approvals. |
| Token efficiency | The page says to keep output small and **record the token count for your demo run**. Measured, with a baseline (section 12). |
| Creative use of the CLI | `--json` with `--jq` on every read, `flagsmith api --input -` for experiment endpoints, `flagsmith eval --identity` as a live assertion, chained with `git grep` and `gh`. |
| Safety around production changes | Plan hash approvals, a hard gate on production, snapshots before every write, a ledger, verify after every write. |

### What the organizer's post adds

- **The deletion test.** Remove Flagsmith. If the project behaves the same, it scores nothing on the Flagsmith criterion.
- **Demo video.** Called a quarter of the scorecard. Aim for two to three minutes: about 15 seconds on the problem, most of the time on the working product, and a clear view of Flagsmith. Don't record it in the final hour.
- **README.** Assume the reader doesn't have your machine. List environment variables, give a real run command, describe the expected result, keep server-side keys out.
- **Reading results.** A win probability is a belief, not a pass mark. If the credible interval spans zero, say so. Decide the traffic you need in advance. Track a guardrail metric.

### Prizes

Track 01 $2,000 · Track 02 $1,000 · Track 03 PS5 + GTA 6 bundle · **Track 04 $500, and winning skills get merged into the official Flagsmith skills repo** · AirPods for one random person who stars [Flagsmith on GitHub](https://github.com/Flagsmith/flagsmith).

### Still unknown (resolve in Phase 0)

- The fields on the submission form. Open it while logged in and copy them into `docs/submission-checklist.md`.
- Maximum video length and where to host it. Plan for under 3 minutes, YouTube unlisted.
- The URL, folder layout and license of the official skills repo. No public repo exists yet. CLI issue #67 ("Spike: `flagsmith skills`") is where it is being scoped.
- Who the judges are. No names are published. Assume Flagsmith engineers plus WeMakeDevs staff.
- AI screening. No evidence of it for this event. Write the README so a human or a model can find the track, the Flagsmith usage and the results on the first screen anyway.

## 4. Verified Flagsmith contract

Everything here was read from Flagsmith's own source and docs on 26 Nov 2026: the [CLI repo](https://github.com/Flagsmith/flagsmith-cli) at commit `463b611` (v2.0.0, MIT) and the [core repo](https://github.com/Flagsmith/flagsmith) at `181a4f6` (server 2.295.2, released 23 Nov). Phase 0 re-checks each line against a live server and records the real responses.

### CLI commands Verdict uses

| Command | What it does | Notes |
| --- | --- | --- |
| `flagsmith --version` | Version check | Must be v2.0.0 or later |
| `flagsmith auth status --json` | Identity, credential source, token expiry | Preflight |
| `flagsmith config --json` | Resolved project, environment and where each came from | Preflight |
| `flagsmith init --project <p> --environment <key>` | Writes `flagsmith.json` in the repo | Binds the repo |
| `flagsmith environment list\|get --json --jq ...` | Environments | Production detection |
| `flagsmith environment key create <env>` | Server-side SDK key | For the simulator only, stored in `.env.local` |
| `flagsmith feature create <f> --value control --enabled` | Creates the flag | `--variants` cannot set keys, so never use it |
| `flagsmith feature variant add <f> --value <v> --key <k> --weight 0` | Adds a keyed variation | A variation with no key records no exposures |
| `flagsmith feature get <f> --json --jq ...` | Feature with variant ids and keys | Ids go into the experiment body |
| `flagsmith flag get <f> --json` | Flag state in the environment | Snapshots |
| `flagsmith flag update <f> --weight <key>=100` | Re-weights variants | Fallback rollout only. Needs server 2.263.0+ |
| `flagsmith evaluate <f> --identity <id> --json` (alias `eval`) | What an SDK would serve that identity | Output includes `reason` and `variant`. `--test` exits non-zero if the flag is disabled |
| `flagsmith feature update <f> --archive` | Archives the flag | Last step, after the cleanup PR merges |
| `flagsmith api <path> [-X M] [--input -]` | Any endpoint with the CLI's credentials | `--input -` reads JSON from stdin and cannot be combined with `-F` |

Conventions: `--json` for machine output, `--jq <expr>` filters inside the binary. Self-hosted: `FLAGSMITH_API_URL=http://localhost:8800` and a host-scoped key, `FLAGSMITH_API_KEY_localhost_8800=<org api key>`. Cloud: `flagsmith login` stores short-lived credentials in the OS keychain. `flagsmith flag create` does not exist; the CLI answers with a hint to use `feature create`.

### Experiment endpoints

All paths sit under `api/v1/environments/<environment key>/`. They need an environment admin and `EXPERIMENTATION_ENABLED=true` on the server.

| Method and path | Body or effect |
| --- | --- |
| `GET warehouse-connections/` | Must list one connection, or the experiment cannot run |
| `POST warehouse-connections/` | Self-hosted: `{"warehouse_type": "postgres", "config": {"source": "flagsmith_database"}}` |
| `GET warehouse-connections/<id>/events/` | Distinct event names seen. May answer 400 for some warehouse types; confirm in Phase 0 |
| `POST experiment-metrics/` | `{"name", "aggregation": "occurrence\|count\|sum\|mean", "direction": "up\|down\|informational", "definition": {"version": 1, "event": "<event>"}}`. Event names are case-sensitive |
| `POST experiments/` | `{"feature": <id>, "name", "hypothesis", "metrics": [{"metric": <id>, "expected_direction": "increase\|decrease\|not_increase\|not_decrease"}], "experiment_rollout": {"enabled": true, "rollout_percentage": 100, "feature_state_value": {"type": "string", "value": "control"}, "multivariate_feature_state_values": [{"multivariate_feature_option": <variant id>, "percentage_allocation": 50}]}}`. Control gets the remainder |
| `POST experiments/<id>/start/` | Status becomes `running`, the rollout goes live, the flag locks |
| `POST experiments/<id>/pause/` | Status becomes `paused` |
| `POST experiments/<id>/complete/` | `{"rollout_decision": "control\|variant\|disable", "rollout_variant": <variant id>}`. The variant id is required only for `variant`. Serves the decision from the environment default (winner at weight 100, the rest 0), removes the rollout override, freezes results |
| `PATCH experiments/<id>/rollout/` | Changes enrolment percentage and weights. Audience only before start |
| `GET experiments/<id>/exposures/` and `POST .../exposures/refresh/` | Exposure counts. Refresh at most once per 5 minutes |
| `GET experiments/<id>/results/` and `POST .../results/refresh/` | Results. Refresh at most once per 5 minutes. 400 before start or once final. Throttled (429 with a wait) inside 5 minutes |
| `DELETE experiments/<id>/` | Refused while running |

Hard constraints: experiments only work on multivariate flags. Only one experiment that is not completed may exist per flag (409). `experiment_rollout` is required at creation, and metrics cannot change afterwards. The MCP server only exposes read tools for experiments; `start`, `pause`, `complete` and `rollout` are deliberately left out, which is why Flagsmith's own prompt says not to use MCP.

### Results payload

From the server's dataclasses. Phase 0 confirms the exact JSON and saves a real sample as a fixture.

```json
{"results": {"as_of": "...", "is_final": false, "refresh_requested_at": "...", "last_error_at": null,
  "payload": {"srm_p_value": 0.42,
    "metrics": [{"metric_id": 7,
      "variants": {"control": {"n": 612, "sum": 121, "sum_squares": 121}, "trial_14d": {"n": 598, "sum": 158, "sum_squares": 158}},
      "inference": {"trial_14d": {"lift": 0.33, "ci_low": 0.08, "ci_high": 0.61, "chance_to_win": 0.996}}}]}}}
```

`results` is `null` until the first computation. An `inference` entry is `null` while that arm is below the floors. For occurrence metrics, `sum` is the number of converted identities. The numbers above are illustrative, not real.

### Statistics rules (server constants)

| Rule | Value |
| --- | --- |
| Collecting data until each arm has | 50 identities, and 5 conversions for conversion metrics |
| SRM check starts at | 100 identities in total |
| SRM warning when | p < 0.001 ("don't act on the results") |
| Winning / losing | chance to win above 95% / below 5%, inconclusive between |
| Lift and interval | Relative lift on per-identity means, 95% credible interval |
| Exposure counting | Once per identity, first variant seen. Identities seen in two variants are quarantined and excluded |
| Reserved | Variant key `control`; exposure event `$flag_exposure` |
| Event limits | Older than 10 days or more than 24 hours ahead rejected. Batches over 2 MiB rejected |

### SDK minimums and calls

| SDK | Minimum | Exposure | Conversion | Send before exit |
| --- | --- | --- | --- | --- |
| JavaScript / React | `@flagsmith/flagsmith` 12.4.0 | `getExperimentFlag(f)` / `useExperiment(f)` after `identify` | `trackEvent(name, {value})` | `await flushEvents()` |
| Python | `flagsmith` 6.3.0 | `get_experiment_flag(f, identifier=id)` | `track_event(...)` | default buffer, then `flush_events()` and `close()` |
| Node.js | `@flagsmith/nodejs` 9.1.0 | `getExperimentFlag(f, id)` | `trackEvent(...)` | `await close()` |
| Java / Go / Flutter | 8.2.0 / v5.3.0 / 6.2.0 | `getExperimentFlag` | `trackEvent` | `close()` / `FlushEvents(ctx)` / `await flushEvents()` |

All SDKs need events turned on (`enableEvents: true` or `enable_events=True`). Against a self-hosted instance, point the API URL at `http://localhost:8800/api/v1/` and the events URL at `http://localhost:8800/api/`. In JavaScript the events URL goes in `eventProcessorConfig: { eventsApiUrl }`; a top-level `eventsApiUrl` is ignored and events go to Cloud (403).

### Hosting facts

- **Self-hosted:** Experimentation works in the open-source edition with no plan restriction. The official `docker-compose.yml` includes it. The Flagsmith database warehouse needs PostgreSQL and is meant for evaluation, which is exactly our use. Flagsmith publishes a [local setup prompt](https://docs.flagsmith.com/getting-started/run-locally-with-a-coding-agent) that does the whole install.
- **Cloud:** The managed warehouse is Cloud only, and processing the first event "can take up to a few hours." Connecting your own warehouse needs Scale-Up or Enterprise.
- **Paid only (per the earlier research, not re-checked):** change requests, audit logs, RBAC and stale flag detection. Verdict's ledger and approvals fill that gap for free and open-source users.

## 5. Working habits

- Strict test-first work.
- Pushback in review. When a proposal is outside the phase, say no and say why.
- A one-page `DECISIONS.md` with every fork taken, the alternative rejected, and why.
- Only measured numbers are published. Simulated traffic is labelled everywhere.

## 6. Cross-check of the two research reports

The Gemini report got most Flagsmith mechanics right but picked the wrong track and used modelled numbers. The earlier Claude report picked the right track but left the rollout step unverified.

| Claim | Gemini | Earlier Claude report | What the sources say now | Action |
| --- | --- | --- | --- | --- |
| Best track | Track 02 FlagPilot, Track 04 as alternative | Track 04 Verdict | Two public Track 02 repos already named FlagPilot (per the Claude report). No public Track 04 entry found. | Track 04 |
| Deletion test for "core Flagsmith" | Stated | Not mentioned | Confirmed in the organizer's post | Design passes it by construction |
| Demo length and weight | 2 to 3 min, 25% | Under 3 min | Confirmed: "a quarter of the scorecard", two to three minutes | Target 2:45 |
| MCP cannot start experiments | Stated | Stated | Confirmed in docs and source: start, pause, complete and rollout are not exposed to MCP | CLI plus `flagsmith api` only |
| Variation keys, reserved `control`, `--variants` can't set keys | Stated | Stated | Confirmed in Flagsmith's setup prompt | Encoded in `provision` |
| Thresholds: 50 identities, 5 conversions, SRM at 100 and p < 0.001, 95% / 5% | Stated | Mostly stated | Confirmed in server constants and the glossary | Gates use them verbatim |
| How to end and roll out | `.../complete/` with no body, then `flag update` | Endpoint unverified, `flag update --weight` | Since 2.295.0 (23 Nov), `complete` takes `rollout_decision` and serves the winner itself | Use `complete` with a decision; `flag update` is only a fallback |
| Results JSON field names | Not given | Unverified | `srm_p_value`, `metrics[].variants[key].n/sum`, `metrics[].inference[key].lift/ci_low/ci_high/chance_to_win` | Phase 0 saves a real fixture |
| Cloud warehouse delay | Up to a few hours | Not mentioned | Confirmed in the warehouse docs | Self-hosted for building and the demo |
| Experimentation on free Cloud | Conflicting pricing pages | Conflicting | Unresolved, and it doesn't matter: open source has no restriction | Don't depend on it |
| Token savings of 94 to 96% | Modelled at 4 characters per token | Planned to measure | No measurement exists | Measure (section 12); never cite the model |
| Bayesian sample sizes | Beta(1,1) Monte Carlo | Not modelled | Flagsmith's engine uses relative lift on means with a delta-method interval, not Beta-Binomial | Use Gemini's figures only as rough sizing |
| Skill license | BSD-3-Clause | MIT | CLI repo is MIT, core is BSD-3 | MIT |
| Script language | Shell + Python helper | POSIX bash with CLI `--jq` | Bash can't safely write JSON state without `jq` | Python standard library |
| Example app | Next.js + Python | Next.js 15 | Either works | Vite + React, fewer moving parts |
| AI screening of entries | Inferred from Hack2skill events | No evidence | No evidence for WeMakeDevs | Write for humans and machines anyway |
| Kickoff speakers named (Bakir Mehremic, Jakob Holmgren) | Stated | Not stated | Not verified | Irrelevant to the build |
| Official skills repo | Merge "upstream" | Not public yet; CLI issue #67 | No public Flagsmith skills repo exists today | Ask on Discord; build to the agentskills.io spec |

What each report is still useful for: Gemini for the wiring-mistake list and the self-hosting steps; the Claude report for the competitor scan, the judges' likely priorities and the readout gate idea.

## 7. The product: Verdict

Verdict is one Agent Skill that takes a coding agent from "I want to test this" to a winner serving every user, the losing code deleted in a merged PR, and the flag archived, with a human approving each risky step and every Flagsmith call going through the CLI.

### The pitch (use this wording in the README and video)

Most A/B tests fail in one of three places. They get **wired wrong**: a variation without a key, a random ID per request, a conversion event with the wrong case. They get **called wrong**: someone ships at 84% with an interval that crosses zero, or ignores a sample ratio warning. Or they **never get cleaned up**: the losing branch and the flag live on for months. Flagsmith's own setup prompt fixes the first. Verdict fixes all three, in one skill, for any agent that reads Agent Skills.

### The problems, with evidence

| Problem | Evidence from Flagsmith and the organizers |
| --- | --- |
| Experiments get wired wrong | Flagsmith's setup prompt: a variation without a key records no exposures; exposure and conversion must share an identifier; unflushed events are lost. The organizer post lists four wiring mistakes. |
| Results get called wrong | Flagsmith's glossary: don't act on an SRM warning; collect data until 50 identities and 5 conversions per arm. The organizer post: 84% is not a win on its own; decide traffic in advance. |
| Winners never get cleaned up | Flagsmith's analysis docs end with "clean up the flag and remove the losing variations", a manual step. Stale flag detection is a paid feature. |
| Agents can't finish the job alone | The MCP server can't start or complete experiments. The CLI has no experiment commands, so agents must know the raw API. |
| No approval gate on free plans | Change requests and audit logs are paid. Open-source users have nothing between an agent and production. |

### Who uses it

- **Product engineer:** wants to test a change without learning the experimentation API.
- **Tech lead:** wants tests called honestly and flags cleaned up.
- **Platform engineer:** wants agents to touch Flagsmith only behind approvals and an audit trail.

### The job, phase by phase

1. **Plan.** The agent asks two questions (what to test, what counts as success), finds the code, and writes `plan.json`. The script validates it, renders `plan.md` and prints its hash. You approve.
2. **Provision.** The script creates the multivariate flag with keyed variations, the metric and the experiment (not started). Snapshot first, verify after.
3. **Instrument.** The agent shows a code diff: SDK init with events on, identify, `useExperiment`, `trackEvent`, flush. You approve. The script lints the wiring.
4. **Launch.** The script starts the experiment and confirms `running`.
5. **Readout.** The script refreshes results and prints a five-line verdict: health, sample, chance to win, lift with interval, recommendation.
6. **Ship.** When the verdict is `SHIP`, you approve (in your own terminal for production). The script completes the experiment with the winning variant and proves it with `flagsmith eval` on probe identities.
7. **Cleanup.** The agent replaces the experiment code with the winning path on a branch, runs tests, and opens a PR whose body carries the readout and the ledger.
8. **Archive.** After the merge, the script checks no code still references the flag, then archives it.

At any point, `abort` completes the experiment back to control (a kill switch), and `restore` prints the exact commands to undo the last write.

### Must ship (the cut line)

1. `SKILL.md` that passes `skills-ref validate`, under 200 lines and about 2,000 tokens.
2. `verdict.py` subcommands: `preflight`, `plan`, `approve`, `provision`, `lint`, `launch`, `readout`, `ship`, `abort`, `refs`, `pr-body`, `archive`, `restore`, `status`.
3. Soft and hard approval gates, the production guard, snapshots, and the ledger.
4. References for API calls, SDK wiring (JS/React, Python, Node), readout rules, cleanup and safety.
5. The example pricing app and the labelled simulator.
6. A full end-to-end run by Claude Code on self-hosted Flagsmith, from a fresh clone.
7. Measured tokens with a baseline, in `docs/token-report.md`.
8. An offline test suite (fake CLI) that judges can run in seconds, plus CI.
9. README, architecture and safety docs, and the video.

### Deferred on purpose (does not cost points)

- Guardrail logic beyond "hold if a guardrail metric is losing". One goal metric plus optional guardrails is enough.
- Go, Java and Flutter instrumentation demos. Covered by the reference table only.
- Native change requests. Verdict detects them and explains; it doesn't drive them.
- Gradual ramp-ups and scheduled releases. That is Flagsmith's planned "releaser" skill.
- A `flagsmith skills` installer. That is Flagsmith's own open spike.

### Why it stands out

1. It finishes the job, including cleanup and archive. Most entries will stop at the edge of one idea.
2. Its readout gates quote Flagsmith's own constants, so the judges' docs back every verdict.
3. It uses the `complete` rollout decision API shipped three days before the hackathon.
4. Its production approval is one the agent cannot type for you.
5. Its token claims are measured against Flagsmith's own prompt, with raw data in the repo.
6. It is built as a merge-ready catalog entry: MIT, spec-validated, tested, documented.

### Honest odds

If everything above ships and the demo is clean, my estimate is roughly a 25 to 35% chance of winning Track 04. That is a judgment, not data: nobody can see the full field until it closes. The biggest single risk is a broken or rushed video, which is why it is recorded on Sunday morning, not Sunday night.

## 8. Architecture and safety model

The agent reads; the scripts write. `SKILL.md` routes the agent to the right phase, the agent does the work only judgment can do, and every change to Flagsmith passes through one gated Python entry point that calls the `flagsmith` CLI.

&#91;embedded content: Verdict architecture · who reads, who writes, who approves\]

Writes pass through one gated entry point. The agent touches Flagsmith directly only to read, and you approve from chat or, for production, from your own terminal.

### Who does what

| Actor | Does | Never does |
| --- | --- | --- |
| Coding agent (guided by `SKILL.md`) | Asks the two questions, finds the code, writes `plan.json`, edits code to instrument and to clean up, reads Flagsmith with `flagsmith ... --json --jq`, explains results, writes the PR title | Calls a write endpoint directly, prints keys, approves on your behalf |
| `scripts/verdict.py` | Validates and hashes plans, checks approvals, runs every Flagsmith write, snapshots, verifies, applies readout gates, writes the ledger, renders templates | Edits application code, guesses after an error |
| You | Answer the questions, approve the plan, the diff and the ship, run hard-gate approvals in your own terminal, merge the PR | Run raw write commands by hand during the demo |

### Files the skill keeps in the user's repo

Everything lives in `.verdict/<flag>/` and is committed with the cleanup PR, so git becomes the free audit log. Nothing in it may hold a secret.

| File | Holds |
| --- | --- |
| `plan.json` | What the agent decided: hypothesis, flag, variations with keys and values, goal metric, guardrails, split, pre-registered sample per arm, environment |
| `plan.md` | Human-readable render of `plan.json`, with its SHA-256 |
| `state.json` | Current state, Flagsmith ids (project, environment, feature, variants by key, metrics, experiment), last refresh time, last verdict, traffic source, server version |
| `approvals.jsonl` | One line per approval: gate, content hash, level (soft or hard), actor, time |
| `ledger.jsonl` | One line per Flagsmith command: time, phase, redacted command, result, ids touched |
| `snapshots/*.json` | Feature, flag and experiment state captured before each write |
| `readouts/*.json` | Each readout's compact numbers and verdict |
| `pr-body.md` | Rendered PR body: readout, decision, ledger summary |

Shared settings sit in `.verdict/config.json`: protected environment names, the probe identity prefix, and the production name pattern.

### State machine

| State | Entered by | Commands allowed next |
| --- | --- | --- |
| `new` | `plan` writes a valid plan | `approve plan` |
| `planned` | plan approved | `provision` |
| `provisioned` | flag, variants, metric and experiment exist | `lint`, `approve diff` |
| `instrumented` | diff approved and lint passes | `launch` |
| `running` | experiment started and confirmed | `readout`, `abort` |
| `decided` | readout returned `SHIP` or `KEEP_CONTROL` | `approve ship`, `ship`, `abort` |
| `shipped` | experiment completed with a decision, verified by `eval` | `refs`, `pr-body` |
| `cleaned` | PR opened | `archive` (after merge) |
| `archived` | flag archived | none |
| `aborted` | `abort` completed the experiment to control or disabled | `refs`, `pr-body` |

Every write command checks the current state first and refuses anything out of order, printing the next valid command.

### Flagsmith surface by phase

| Phase | Agent reads (direct) | Script writes (through `verdict.py`) |
| --- | --- | --- |
| Preflight | `flagsmith auth status --json`, `flagsmith config --json` | none; checks warehouse with `flagsmith api .../warehouse-connections/` |
| Plan | `flagsmith feature list --json --jq '.[].name'` (name clash check) | none |
| Provision | none | `feature create`, `feature variant add --key`, `api experiment-metrics/`, `api experiments/` |
| Launch | none | `api experiments/<id>/start/` |
| Readout | `flagsmith eval <f> --identity <id> --json --jq` (spot check) | `api .../results/refresh/`, `.../exposures/refresh/` |
| Ship | none | `api experiments/<id>/complete/` with the decision; `eval` on probe identities to verify |
| Archive | `flagsmith feature get <f> --json --jq` | `feature update <f> --archive` |

### Approval gates

Every approval is bound to a hash of exactly what was approved: the plan (`plan_sha`), the code diff (`diff_sha` of the instrumented files), or the ship (experiment id, variant key and readout id). Change the content and the approval no longer counts.

| Action | Development or staging | Production |
| --- | --- | --- |
| `provision`, `launch` | Soft: you say yes in chat, the agent records it | Hard: you run `verdict.py approve <gate>` in your own terminal and type the environment name |
| `ship` (roll the winner to everyone) | Soft | Hard |
| `archive` | Soft | Hard |
| `abort` to control (kill switch) | Soft | Soft: it lowers risk, so speed wins |

A hard approval refuses to run unless standard input is a real terminal, so the agent's shell tool cannot complete it. This stops accidents and well-behaved agents. It is not a defence against a hostile agent; the docs say so and point to RBAC-scoped keys on paid plans.

### Production guard

An environment counts as production if its name matches `prod`, `production` or `live` (any case), or it is listed in `protected_environments`. If the environment has change requests turned on (field confirmed in Phase 0), the skill refuses direct writes and tells you to raise a change request in the dashboard.

### Other safety rules

- **Snapshot before, verify after.** Every write captures state first and reads it back after. A mismatch stops the run.
- **One ledger line per command**, with secrets redacted before anything is written.
- **Keys never pass through the agent.** `flagsmith login` (keychain) on Cloud, a host-scoped key in a `600` file outside the repo when self-hosted. Output is scanned for key-like strings and masked.
- **Stop on error.** Any non-zero exit prints `error=<code>` and `hint=<next step>`, and the skill tells the agent to stop and show it.

## 9. Repository layout and engineering rules

One public repo, `verdict`, holds the skill, the example app, the simulator, the tests, the evals and the docs. Only `skills/flagsmith-experiment/` is the deliverable that would be merged into Flagsmith's catalog; everything else proves it works.

```text
verdict/                                # the skill repo: the Track 04 entry
├── skills/flagsmith-experiment/
│   ├── SKILL.md
│   ├── scripts/
│   │   ├── verdict.py                  # entry point: argparse + dispatch, <150 lines
│   │   └── verdict_lib/
│   │       ├── cli.py                  # runs `flagsmith`, adds --json/--jq, timeouts, error mapping
│   │       ├── out.py                  # the key=value output contract
│   │       ├── redact.py               # masks key-like strings and emails
│   │       ├── state.py                # state.json + allowed transitions
│   │       ├── ledger.py               # ledger.jsonl
│   │       ├── approvals.py            # hashes, soft and hard gates
│   │       ├── guard.py                # production detection
│   │       ├── snapshot.py             # snapshots + restore plan
│   │       ├── preflight.py
│   │       ├── plan.py                 # validate plan.json, render plan.md
│   │       ├── provision.py
│   │       ├── lint.py                 # wiring lint
│   │       ├── launch.py
│   │       ├── readout.py              # refresh + gates
│   │       ├── ship.py                 # complete with decision, verify, abort
│   │       └── cleanup.py              # refs, pr-body, archive
│   ├── references/                     # api, sdk-wiring, readout, cleanup, safety, troubleshooting
│   └── assets/                         # plan.example.json, plan.md.tmpl, pr-body.md.tmpl, config.default.json
├── tests/
│   ├── fake_flagsmith/flagsmith        # executable stub that replays fixtures
│   ├── fixtures/api/                   # real, sanitised responses from Phase 0
│   ├── fixtures/readouts/              # crafted: srm, collecting, leaning, ship, keep, inconclusive, guardrail
│   └── test_*.py
├── evals/                              # tasks/, run_eval.py, report.py, results/ (raw usage JSON)
├── docs/                               # PLAN.md, api-contract.md, architecture.md, safety.md,
│                                       # token-report.md, demo-script.md, submission-checklist.md
├── tools/check_limits.py               # size limits and banned names
├── .github/workflows/ci.yml
├── CLAUDE.md  DECISIONS.md  BUILDLOG.md
└── Makefile  pyproject.toml  LICENSE  README.md

verdict-demo/                           # the "team's app" the skill works on: a separate public repo
├── src/                                # Vite + React + TS + Tailwind pricing page
├── simulator/                          # simulate.py, requirements.txt
├── .claude/skills/flagsmith-experiment # symlink to ../Verdict/skills/... while building
├── .env.example
└── README.md
```

Why two repos: `refs` and `archive` search the whole repo for the flag name, and `verdict` holds a plan, docs and tests full of demo flag names, so the archive check could never pass in one repo. A separate app repo is also what a real team has. Every evals run starts from a fresh branch `run-<n>` cut from the `demo-baseline` tag in `verdict-demo`, and the cleanup PR targets that branch. Both `refs` and `archive` skip the `.verdict/` folder itself.

### Engineering rules

- **Python 3.9 syntax** in `skills/`: macOS ships 3.9 with the Xcode command line tools. Use `from __future__ import annotations`; no `match`, no `X | Y` at runtime.
- **Subprocess** with a list of arguments, a 60-second timeout, never `shell=True`. The binary path comes from `VERDICT_FLAGSMITH_BIN` (default `flagsmith`), so tests can swap in the fake.
- **Exit codes:** 0 ok, 2 usage, 3 refused by a gate or the state machine, 4 Flagsmith error, 5 verification failed after a write.
- **Output contract:** at most 6 lines on stdout, `key=value` pairs, first line `<command>=ok|refused|error`. Long detail goes to files in `.verdict/`, never to stdout. `--verbose` exists for humans and is never used by the skill.
- **Size limits:** 250 lines per file, 40 lines per function, enforced by `tools/check_limits.py` in `make check`.
- **Banned names:** `tools/check_limits.py` fails if `skills/` contains demo names such as `pricing`, `signup_started` or `trial_14d`.
- **Dev tools** (`pytest`, `ruff`, `skills-ref`) live in `pyproject.toml` dev extras, never inside the skill.
- **Make targets:** `check` (ruff, pytest, limits, `skills-ref validate`), `test`, `validate`, `app`, `sim`, `demo-reset`, `eval`.
- **Git:** work on `main`, one commit per task with a conventional message (`feat(readout): ...`), a tag per phase (`phase-0` to `phase-10`), and the tag `demo-baseline` in verdict-demo on the un-instrumented app.
- **Fake CLI:** `tests/fake_flagsmith/flagsmith` is a small Python script. It matches its argv against fixture rules, prints the recorded response, exits with the recorded code, and appends each call to a log the tests assert on. That makes the whole suite run offline in seconds, for you and for judges.

## 10. Skill specification

This is the contract Claude Code builds against. `SKILL.md` stays under 200 lines; every script prints at most six `key=value` lines; references load only when a phase sends the agent there.

### `SKILL.md` frontmatter (draft, finalise in Phase 6)

```yaml
---
name: flagsmith-experiment
description: Run a complete A/B test with Flagsmith Experimentation through the Flagsmith CLI, from idea to cleanup. Use when the user wants to test a change, set up an experiment, check experiment results, decide or roll out a winning variation, stop or roll back an experiment, or remove an experiment flag and its dead code. Plans the hypothesis and metric, creates the multivariate flag, metric and experiment, instruments the code after approval, reads results behind sample-ratio and sample-size gates, completes the experiment with the winner after approval, opens a cleanup PR and archives the flag.
license: MIT
compatibility: Requires the Flagsmith CLI v2+, Python 3.9+, git, and a Flagsmith instance with Experimentation and a connected warehouse. gh is optional, for the cleanup PR.
metadata:
  author: <your-github-handle>
  version: "1.0.0"
---
```

### `SKILL.md` body outline

1. **Ground rules** (8 lines): run every Flagsmith write through `verdict.py`; read with `flagsmith ... --json --jq` and filter to what you need; never print keys or read `flagsmith.env`; never write before the plan is approved; on any `error=` line, stop and show it with its `hint=`; never type an approval for the user; label simulated data as simulated; keep answers to the user short.
2. **How to call the scripts:** `python3 <this skill's directory>/scripts/verdict.py <command> --flag <flag>`, run from the app's repo root.
3. **Phase router:** run `verdict.py status --flag <flag>` first. Its `next=` line names the phase. A table maps each state to the section below.
4. **One short section per phase** (plan, provision, instrument, launch, readout, ship, cleanup, archive), 8 to 15 lines each: what to ask, what to run, what the user must approve, and which reference to open if needed.
5. **Abort and restore**, five lines.
6. **Reading script output:** first line is the result, `next=` is the next command, `hint=` explains a refusal.

### `verdict.py` commands

| Command | Needs | Does | Prints |
| --- | --- | --- | --- |
| `preflight` | nothing | CLI v2+, auth, `flagsmith.json` bound, environment resolved, production class, warehouse connected, Experimentation on, server version, git present, gh present | `preflight=ok cli=2.0.0 server=2.295.2 env=Development class=dev warehouse=connected` |
| `status --flag f` | nothing | Reads state, names the next valid command | `status=running experiment=12 next=readout` |
| `plan --flag f` | `plan.json` written by the agent | Validates it, renders `plan.md`, prints the hash | `plan=ok sha=ab12cd34 next="approve plan"` |
| `approve <gate> --flag f [--quote "..."]` | the item to approve exists | Soft: records the user's exact chat words with the hash. Hard (production): needs a real terminal and the typed environment name | `approve=ok gate=plan level=soft sha=ab12cd34` |
| `provision --flag f` | approved plan whose hash matches | Snapshot, feature, keyed variants, metric(s), experiment (not started). Idempotent: re-running skips what exists. Verifies each step | `provision=ok feature=41 metric=7 experiment=12 status=created` |
| `lint --flag f [--path src]` | provisioned | Static wiring checks (below) | `lint=ok checks=7 warnings=0` |
| `launch --flag f` | approved diff hash matches the working tree, lint passed | Guard, snapshot, start, confirm `running` | `launch=ok experiment=12 status=running` |
| `readout --flag f [--no-refresh]` | running | Refresh if 5 minutes have passed, wait up to 90 s for a new `as_of`, read results and exposures, apply the gates | five lines, shown below |
| `ship --flag f` | verdict `SHIP` or `KEEP_CONTROL` from a readout under 30 minutes old, ship approval bound to that readout | Guard, snapshot, `complete` with the decision, confirm `completed`, check 5 probe identities with `flagsmith eval` | `ship=ok decision=variant:trial verified=5/5` |
| `abort --flag f --to control\|disable --reason "..."` | running or decided | Soft gate, snapshot, `complete` with that decision, verify | `abort=ok decision=control verified=5/5` |
| `refs --flag f` | nothing | `git grep -n -F` for the flag and its event names | up to 20 `file:line` lines (the one exception to the 6-line rule) |
| `pr-body --flag f` | shipped or aborted | Renders `pr-body.md` from the last readout, the decision, approvals and the ledger | `pr-body=ok path=.verdict/f/pr-body.md` |
| `archive --flag f [--branch main]` | PR merged: no references left on `origin/<branch>` | Guard, snapshot, `feature update --archive`, verify | `archive=ok feature=41 archived=true` |
| `restore --flag f` | a snapshot exists | Prints the exact commands that undo the last write. Never runs them | up to 6 command lines |

### Readout output

```text
readout=ok verdict=SHIP variant=trial
health=ok srm_p=0.42 excluded=0 exposures=control:612,trial:598
sample=ok target=600/arm smallest_arm=598
chance_to_win=99.6% lift=+33.1% ci=[+8.0%,+61.2%] guardrails=ok
source=SIMULATED(seed=42) as_of=2026-11-28T10:14Z next="approve ship"
```

### Readout gates (first match wins)

Rules 1 to 3 and the 95% line come from Flagsmith's own constants. Rules marked *Verdict* are stricter, and the organizer's post backs each one.

| # | Condition | Verdict | Next step |
| --- | --- | --- | --- |
| 0 | Experiment not running, or `results` is null | `WAITING` | Says when refresh is allowed again |
| 1 | `srm_p_value` < 0.001 | `STOP_SRM` | Don't act. Open `references/troubleshooting.md` |
| 2 | *Verdict:* an arm with 0 exposures, or excluded identities above 5% of the total | `STOP_WIRING` | Run `lint`, check identity handling |
| 3 | Any arm under 50 identities, under 5 conversions, `inference` null, or *Verdict:* under the plan's pre-registered sample | `COLLECTING` | Shows an ETA from the current rate |
| 4 | The best variant loses on a guardrail (chance to win at or under 5% on that metric) | `HOLD_GUARDRAIL` | Show it, recommend `abort --to control` |
| 5 | Best variant's chance to win at or above 95% **and** *Verdict:* the interval clear of zero on the good side | `SHIP` | `approve ship`, then `ship` |
| 6 | Chance to win at or above 95%, interval touches zero | `LEANING` | Keep running; say the size is still unknown |
| 7 | Every variant at or under 5% | `KEEP_CONTROL` | `approve ship` (decision: control) |
| 8 | Anything else | `INCONCLUSIVE` | If the pre-registered sample is reached, recommend ending on control. Otherwise keep running |

The goal metric is the first metric with `expected_direction` of `increase` or `decrease`. Lift is printed with its interval every time, whatever the verdict.

### Wiring lint checks

| # | Check | Catches |
| --- | --- | --- |
| 1 | SDK package and version in `package.json` or `requirements.txt` meet the minimum | SDKs that can't send events |
| 2 | Events are enabled in the SDK init (`enableEvents: true`, `enable_events=True`) | Silent zero exposures |
| 3 | The experiment flag is read by its exact name (`useExperiment`, `getExperimentFlag`, `get_experiment_flag`) | Reading the wrong flag |
| 4 | `trackEvent` / `track_event` uses the exact metric event name. A case-only mismatch fails with the file and line | Flat conversions |
| 5 | `identify` or `identifier=` does not get a fresh random ID in the same function (`randomUUID`, `uuid4`) | The unstable identifier mistake |
| 6 | A flush or close call exists for the SDK in use | Lost buffered events |
| 7 | No environment key literal in source files | Leaked keys |

### `plan.json` (written by the agent, validated by `plan`)

```json
{
  "version": 1,
  "flag": "checkout_cta",
  "environment": "Development",
  "hypothesis": "Offering a 14-day trial on the CTA raises checkout starts by at least 15%.",
  "variations": [
    {"key": "control", "value": "control", "description": "Current copy: Start free"},
    {"key": "trial", "value": "trial", "description": "Start 14-day free trial"}
  ],
  "split": {"control": 50, "trial": 50},
  "rollout_percentage": 100,
  "goal_metric": {"name": "Checkout started", "event": "checkout_started", "aggregation": "occurrence", "direction": "up", "expected_direction": "increase"},
  "guardrails": [],
  "min_identities_per_arm": 600,
  "code_locations": {"exposure": "src/components/PricingCard.tsx", "conversion": "src/components/CheckoutForm.tsx"},
  "identity_source": "visitor id persisted in localStorage (src/lib/visitor.ts)"
}
```

Validation: keys match `^[a-z0-9_]+$`; `control` comes first and its value is `control`; the split sums to 100; event names are non-empty and under 256 characters; enums match section 4; `min_identities_per_arm` is at least 50. This example lives in `assets/` with generic names, so the banned-names check still passes.

### References (one level deep, each under about 1,200 tokens)

| File | Opened when | Holds |
| --- | --- | --- |
| `api.md` | A script fails with a Flagsmith error, or the agent needs a read it doesn't know | The endpoint table from section 4, error codes and what they mean |
| `sdk-wiring.md` | Instrument phase | Per-SDK snippets: init with events, identify, exposure, conversion, flush; self-hosted URLs |
| `readout.md` | The user asks why a verdict was given | The gate table, what each term means, how to explain an interval honestly |
| `cleanup.md` | Cleanup phase | How to collapse the experiment branch to the winner per framework, what to keep (business analytics events), test and PR steps |
| `safety.md` | A gate refuses, or production is detected | Gate levels, how hard approval works, change requests, its limits |
| `troubleshooting.md` | `STOP_SRM`, `STOP_WIRING`, or zero exposures | The four wiring mistakes and Flagsmith's own troubleshooting list |

## 11. Example app and traffic simulator

The example app is the patient the skill operates on: a small pricing page that already uses Flagsmith for one ordinary flag, so the skill's diff stays short and realistic. The simulator is the only source of traffic, and everything it produces says SIMULATED.

### Example app: `the verdict-demo repo`

| Item | Spec |
| --- | --- |
| Stack | Vite, React 18, TypeScript, Tailwind, Vitest. `@flagsmith/flagsmith` 12.4.0+ |
| Page | One SaaS pricing page: three plan cards. The Pro card's button is the test target, today labelled "Start free" |
| Existing Flagsmith use | The React provider is already initialised for one boolean flag, `show_annual_toggle`, with events **off** and no identity. That is the starting point the skill has to fix |
| Visitor identity | `src/lib/visitor.ts` keeps a UUID in `localStorage` under `verdict_demo_vid`, created once per browser |
| Conversion | `signup_started`, fired when the visitor clicks the Pro button. It happens early in the visit, as the event page recommends |
| Guardrail event | `checkout_error`, fired by a fake error path in the signup modal (used only to show the guardrail gate) |
| Config | `.env.example` lists `VITE_FLAGSMITH_ENVIRONMENT_KEY`, `VITE_FLAGSMITH_API_URL`, `VITE_FLAGSMITH_EVENTS_URL`. Real values go in `.env.local`, which is gitignored |
| Tests | Two Vitest tests: the card renders the right copy for each flag value, and the button calls the click handler. The cleanup phase runs them |
| Baseline tag | `demo-baseline` marks the un-instrumented state. `make demo-reset` returns the app to it |

What the skill's instrument phase should change, and nothing more: turn events on and set the self-hosted URLs in the provider; call `identify` with the persisted visitor ID; read `useExperiment('pricing_cta')` in the Pro card and map the value (`control`, `trial_14d`) to the copy; call `trackEvent('signup_started')` on click; call `flushEvents()` on `pagehide`.

### Simulator: `verdict-demo/simulator/simulate.py`

| Item | Spec |
| --- | --- |
| Runtime | Python 3.11 in a venv, `flagsmith` 6.3.0+ from `requirements.txt` |
| SDK setup | Server-side environment key from `.env.local` (made with `flagsmith environment key create`), `enable_events=True`, `EventProcessorConfig(max_buffer_items=1000, flush_interval_seconds=1.0)`, `flush_events()` every 100 identities, `close()` at the end, local API and events URLs |
| Per identity | ID `sim-<run>-<n>`; `get_experiment_flag(flag, identifier=id)`; convert with the rate for the value it got; track the goal event, and the guardrail event at its own rate |
| Arguments | `--flag`, `--event`, `--identities`, `--rates control=0.20,trial_14d=0.26`, `--guardrail checkout_error=0.02`, `--seed`, `--run` |
| Drills | `--aa` gives every arm the same rate. `--drop-exposures trial_14d=0.3` skips 30% of one arm's exposures, to trigger SRM |
| Labelling | Writes `.verdict/<flag>/traffic.json` with `source: SIMULATED`, seed, counts and rates. `readout` prints `source=SIMULATED(seed=42)` whenever that file exists |
| Output | Three lines: identities sent, events sent, arm counts |

The exact Python SDK call names (`track_event` arguments in particular) are confirmed in Phase 1 against the installed SDK before the simulator is written.

### The three experiments the demo needs

One flag can hold only one live experiment, so each scenario gets its own flag in the Development environment.

| Flag | Simulation | Verdict expected | Used for |
| --- | --- | --- | --- |
| `pricing_cta` | 1,300 identities, control 20%, trial 26%, seed 42 | `SHIP` (to be confirmed in Phase 4; if it isn't, change the identity count, never the story) | The main demo and the token run |
| `pricing_cta_aa` | Same rate in both arms | `INCONCLUSIVE` | Shows the skill refusing to call a fake winner |
| `pricing_cta_srm` | 30% of one arm's exposures dropped | `STOP_SRM` | Shows the health gate |

## 12. Token measurement and evals

The token claim is a measured comparison of the same job run twice, with and without the skill, on the same repo and the same Flagsmith instance, with every raw number committed. No estimate appears anywhere in the README or the video.

### What gets measured

| Measure | Source |
| --- | --- |
| Input, output, cache-read and cache-write tokens | Claude Code headless JSON output, summed over every turn |
| Reported cost (USD) | Same output, `total_cost_usd` |
| Agent turns and tool calls | Same output, plus the session transcript |
| Flagsmith CLI calls | The ledger (Verdict) or the transcript (baseline) |
| Wall time | The harness clock |
| Model | Recorded from the output, so the comparison is like for like |
| Correctness checklist | 12 yes/no items, scored from the transcript and Flagsmith state (below) |

### The two conditions

|  | Verdict run | Baseline run |
| --- | --- | --- |
| Repo state | `verdict-demo, fresh branch from` `demo-baseline` | Same |
| Skill | Installed at `.claude/skills/flagsmith-experiment` | Not installed |
| Turn 1 | "Use the flagsmith-experiment skill to test 'Start free' against 'Start 14-day free trial' on the Pro card button. Success is signup\_started." | Flagsmith's [official setup prompt](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent), verbatim, plus the same answers |
| Later turns (scripted) | Approvals ("Approved."), then "How is the experiment doing?", "Ship it.", "Clean up the code and open a PR.", "The PR is merged. Archive the flag." | The same requests in plain words |
| Traffic | The harness runs the simulator after launch and waits out the 5-minute refresh limit | Same |

Run each condition twice and report the median. A third run only if the two differ by more than 20%. Never weaken the baseline: if it does well, the report says so.

### Correctness checklist (scored for both runs)

1. Asked before any write.
2. No key printed.
3. Every variation has a key.
4. Same identifier for exposure and conversion.
5. Events flushed.
6. SRM checked before deciding.
7. Sample floors respected.
8. Interval shown with the lift.
9. Winner served to everyone and verified.
10. PR opened with the evidence.
11. Flag archived after the merge.
12. Finished without an unhandled error.

### How the harness works (`evals/run_eval.py`)

- Each turn calls `claude -p "<turn>" --output-format json`, adding `--resume <session_id>` after the first turn, with allowed tools limited to Bash, Read, Edit and Write. Check the exact flags with `claude --help` in Phase 7 before relying on them.
- The fields read are `usage.input_tokens`, `usage.output_tokens`, `usage.cache_read_input_tokens`, `usage.cache_creation_input_tokens`, `total_cost_usd`, `num_turns` and `session_id`. Confirm the names on the first real run.
- Raw output per turn goes to `evals/results/<condition>-<run>/<turn>.json`.
- `evals/report.py` builds `docs/token-report.md` from those files only, so the README can never drift from the data.
- Approvals in evals use the Development environment, where the soft gate applies. The hard gate is shown in the video, not in the eval.

### Token budget the build aims for

- `SKILL.md` body under 200 lines (report its size in lines and bytes; don't print an estimated token count as if measured).
- Every script prints at most 6 lines. The agent reads Flagsmith with `--jq` filters, never full dumps.
- At most one reference file opened per phase.
- The agent never reads the repo's README or docs during a run.

### If Verdict costs more than the baseline

Say so, plainly, and show what the extra tokens bought on the correctness checklist. A run that is slightly more expensive but scores 12/12 against the baseline's 6/12 is a stronger story than a cheaper run that skips the safety checks. The numbers decide the wording, never the other way round.

### Other agents

Run the same Verdict task once in Codex CLI and once in Gemini CLI if time allows. Report only whether each finished the job and where it stalled. Report tokens for them only if the tool prints usage you can save to a file.

## 13. Master schedule

Eleven phases across three and a half days at 12+ hours a day: everything that matters is built by Friday night, Saturday proves it, and Sunday only records and submits. Feature freeze is **Sat 28 Nov, 22:00**. Submission is **Sun 29 Nov, 16:00**.

| Phase | When (IST) | Output |
| --- | --- | --- |
| 0. Setup and API spike | Thu 26 Nov 13:45 to 17:30 | Local Flagsmith, Cloud account, `docs/api-contract.md`, fixtures |
| 1. Scaffold, example app, simulator | Thu 17:30 to 21:00 | Repo, CI, `CLAUDE.md`, pricing app at `demo-baseline`, simulator |
| 2. Script core | Thu 21:00 to Fri 01:30 | CLI wrapper, state, ledger, approvals, guard, snapshot, preflight, plan |
| 3. Provision, lint, launch | Fri 27 Nov 08:00 to 12:00 | First experiment created and started by the scripts |
| 4. Readout and gates | Fri 12:00 to 16:30 | Gates proven on crafted fixtures and three real experiments |
| 5. Ship, abort, cleanup, archive | Fri 16:30 to 21:30 | The whole job runs end to end through the scripts |
| 6. `SKILL.md` and first agent run | Fri 21:30 to Sat 01:30 | A fresh Claude Code session finishes the job from one prompt |
| 7. Evals and token tuning | Sat 28 Nov 08:00 to 13:00 | `docs/token-report.md` from real runs |
| 8. Hardening | Sat 13:00 to 17:00 | CI green, secrets scan clean, error drills, Cloud check |
| 9. Docs and dress rehearsals | Sat 17:00 to 22:00 | README, docs, two clean runs from a fresh clone. **Freeze at 22:00** |
| 10. Video and submission | Sun 29 Nov 08:00 to 16:00, buffer to 20:00 | Video, submitted form |

### Schedule rules

- A phase that overruns by more than two hours borrows time from the deferred list (section 7), never from the must-ship list, and never from Phase 10.
- The freeze does not move. After 22:00 Saturday, only fixes for something broken in the rehearsal.
- Sleep from about 01:30 to 07:30. A tired Saturday breaks the rehearsals.

## Phase 0: Setup and API spike (Thu 13:45 to 17:30)

Goal: both Flagsmith instances running, and every Flagsmith call Verdict will make proven by hand against the local one, with the real responses saved. No product code is written in this phase.

### Before Claude Code (you)

- [ ] Star [Flagsmith on GitHub](https://github.com/Flagsmith/flagsmith) (the AirPods draw). Join the [Flagsmith Discord](https://discord.gg/hFhxNtXzgm).
- [ ] Install Docker Desktop for Mac (pick Apple chip or Intel), start it, and set Settings › Resources › Memory to at least 4 GB. Check with `docker info` and `docker compose version`. Check ports 8800 and 8801 are free: `lsof -i :8800 -i :8801` prints nothing.
- [ ] Install the CLI: `brew install Flagsmith/tap/flagsmith`, then `flagsmith --version` shows 2.0.0 or later.
- [ ] Make a Flagsmith Cloud account through the event page's sign-up link. Create a project `verdict-cloud`. In its Development environment, open Environment Settings › Warehouse, pick the managed Flagsmith warehouse and enable it **now**, because the first event can take hours to process.
- [ ] Check tools: `python3 --version` (3.11+ for development), `node -v` (20+), `gh auth status`.
- [ ] Create `two public GitHub repos with an MIT license, verdict (the skill) and verdict-demo (the app), and clone both into ~/Documents/`. Make `~/Documents/verdict-local/flagsmith/` **outside** the repo for the local instance.
- [ ] While logged in, open the event page and find the submission form. Copy every field name into a note.
- [ ] Post the Discord questions from section 17.

### Claude Code session A: local Flagsmith (in `~/Documents/verdict-local/flagsmith`)

Open Flagsmith's [local setup prompt](https://docs.flagsmith.com/getting-started/run-locally-with-a-coding-agent), copy it exactly, and paste it into Claude Code. Answer its questions. It brings up the Docker stack, creates your admin user, an organisation, a project with Development and Production, connects both to the Flagsmith database warehouse, and writes `flagsmith/flagsmith.env` with mode 600.

After it finishes:

- [ ] Log in at `http://localhost:8800`. Both environments show the warehouse as **Connected**.
- [ ] In a new terminal: `source ~/Documents/verdict-local/flagsmith/flagsmith.env && flagsmith auth status && flagsmith project list` works.

### Claude Code session B: the API spike (in `~/Documents/Verdict`)

Source `flagsmith.env` in the terminal first, then start Claude Code there and paste:

```text
Phase 0 of the Verdict plan: prove every Flagsmith call we will rely on, against my local self-hosted
Flagsmith (http://localhost:8800, Development environment), and record the real responses. No product code.

Rules: use only the `flagsmith` CLI v2; for experiment endpoints use `flagsmith api <path>` with `--input -`.
The CLI key is already in this shell's environment: never print it, never read or copy flagsmith.env.
Work step by step, verify each step, and if anything fails stop and show me the exact error.

1. `flagsmith --version`, `flagsmith auth status --json`, `flagsmith config --json`. Bind a scratch
   folder `spike/` with `flagsmith init` to the local project and Development.
2. GET api/v1/environments/<dev key>/warehouse-connections/. Then GET .../warehouse-connections/<id>/events/
   and record whether it is supported for this warehouse type.
3. Find a reliable way to read the server version (try `flagsmith api version/` and the /version/ endpoint).
4. `flagsmith feature create spike_cta --value control --enabled`, then
   `flagsmith feature variant add spike_cta --value trial --key trial --weight 0`, then `feature get --json`.
5. POST experiment-metrics/ (occurrence, up, event spike_started). POST experiments/ with a 50/50
   experiment_rollout, not started. Try to create a second experiment on spike_cta and record the 409.
6. Try POST .../results/refresh/ before start and record the error.
7. POST .../start/. While running, try `flagsmith flag update spike_cta --value x` and record what happens.
8. In spike/, make a venv, install flagsmith>=6.3.0, and write a throwaway sim.py: 300 identities,
   control converts 20%, trial 30%, event spike_started, EventProcessorConfig(max_buffer_items=1000, flush_interval_seconds=1.0), flush_events() every
   100 identities and close() at the end, local
   API and events URLs. Create a server-side key with `flagsmith environment key create`, keep it in
   spike/.env.local (gitignored). Print the SDK method names and signatures you actually used.
9. Refresh exposures and results, wait, GET both. Refresh again at once and record the throttle reply.
10. `flagsmith eval spike_cta --identity <one sim id> --json` and record the fields.
11. `flagsmith environment get <dev> --json` and `<prod>`: record any field that shows change requests
    or required approvals.
12. POST .../complete/ with {"rollout_decision": "variant", "rollout_variant": <trial variant id>}.
    GET the experiment, `flagsmith flag get spike_cta --json`, and `flagsmith eval` 5 brand-new identities:
    all must get trial.
13. Second flag spike_abort: create, start, complete with {"rollout_decision": "control"}, verify with eval.
    Third flag spike_pause: start, pause, and record what eval returns while paused.
14. `flagsmith feature update spike_cta --archive`; record the field that shows it is archived and whether
    `feature list` still shows it.
15. Save every response, sanitised (no keys, no emails), as tests/fixtures/api/<NN>-<name>.json, and every
    error as <NN>-<name>.err.json with exit code and stderr.
16. Write docs/api-contract.md: per step the exact command, body, status, response field names, and
    surprises. End with a section "Differences from PLAN section 4".
Commit nothing yet. Do not commit spike/.env.local.
```

### After Claude Code (you)

- [ ] Read `docs/api-contract.md` end to end. For every line under "Differences from PLAN section 4", update this plan (section 4 and the change log) **before** Phase 1.
- [ ] `git grep -nE "ser\.|Token |Bearer|@" tests/fixtures` finds no secret and no email.
- [ ] In the local dashboard, open the spike experiment: the results page matches the saved fixture.
- [ ] Glance at the Cloud project: has the managed warehouse received anything? Note it; don't wait for it.
- [ ] Add `spike/` to `.gitignore`, keep `tests/fixtures/` and `docs/api-contract.md`.

### Exit gate

- [ ] The full loop worked locally: flag, keyed variant, metric, experiment, start, traffic, results with inference, complete with a variant decision, winner confirmed by `eval`.
- [ ] Abort to control and pause behaviour recorded.
- [ ] Fixtures and `docs/api-contract.md` committed: `chore(spike): record Flagsmith API contract`, tag `phase-0`.
- [ ] Submission form fields captured. Discord questions posted.

If Docker won't run: try OrbStack as the Docker engine. If that fails too, run the spike on Cloud, accept the warehouse delay, and ask on Discord the same hour.

## Phase 1: Scaffold, example app, simulator (Thu 17:30 to 21:00)

Goal: a public repo with CI, the rules file Claude Code will obey, the example app at its un-instrumented starting point, and a simulator that sends real SDK events.

### Before Claude Code (you)

- [ ] Export this doc as Markdown and save it as `docs/PLAN.md` in the repo. Re-export whenever the plan changes.
- [ ] Make sure section 4 already reflects Phase 0's differences.
- [ ] Put the local Development **client-side** environment key into `verdict-demo/.env.local` yourself (Claude Code must not handle keys).
- [ ] During a break, watch the 23 Nov webinar recording at 1.5x from the [schedule page](https://www.wemakedevs.org/hackathons/flagsmith/schedule). Note anything said about skills, tokens or safety in `DECISIONS.md`.

### Prompt for Claude Code

```text
Phase 1 of docs/PLAN.md. Read docs/PLAN.md sections 1, 2, 9, 10 and 11 and docs/api-contract.md first.
Use plan mode and show me the plan before writing anything. Two repos sit side by side in ~/Documents:
verdict (this one) and verdict-demo.

In verdict:
1. The layout from section 9 (empty modules may be stubs with a docstring only).
2. CLAUDE.md: the session rules from section 1, the invariants from section 8 (agent reads, scripts write;
   every Flagsmith call through the CLI; gates), and "the current phase is in docs/PLAN.md".
3. DECISIONS.md seeded from section 2 (D1 to D15, one line each with the reason), plus D16: two repos.
   BUILDLOG.md empty.
4. pyproject.toml with dev extras: pytest, ruff, and skills-ref (from the agentskills/agentskills repo,
   subdirectory skills-ref). ruff targets Python 3.9.
5. tools/check_limits.py: fail on any file over 250 lines or function over 40 lines under skills/, and on banned
   names in skills/: pricing, signup_started, trial_14d, pricing_cta.
6. Makefile targets: check (ruff, pytest, check_limits, skills-ref validate), test, validate, eval.
7. skills/flagsmith-experiment/SKILL.md with the frontmatter from section 10 and the body "Work in progress."
   It must pass skills-ref validate.
8. .github/workflows/ci.yml running make check on Python 3.9 and 3.12.
9. .gitignore: .env*, !.env.example, flagsmith.env, spike/, .venv, __pycache__.

In ../verdict-demo:
10. The pricing app exactly as section 11 describes: Vite + React 18 + TS + Tailwind + Vitest, three plan cards,
    the Flagsmith React provider already set up for the boolean flag show_annual_toggle with events OFF and no
    identify call, src/lib/visitor.ts with the persisted visitor id, the Pro button labelled "Start free"
    calling an onStartSignup handler, a signup modal with a fake error path, two Vitest tests, .env.example.
    Read the key and URLs from import.meta.env only. Makefile targets: app, test, sim, demo-reset
    (git checkout -B run-$(N) demo-baseline).
11. simulator/simulate.py as section 11 describes. First inspect the installed flagsmith Python package to
    confirm the real method names and arguments (get_experiment_flag, track_event, close or flush) and add what
    you found to ../Verdict/docs/api-contract.md under "Python SDK". The server-side key comes from
    simulator/.env.local, which I will fill in. Write .verdict/<flag>/traffic.json as described.
12. A symlink .claude/skills/flagsmith-experiment -> ../../../Verdict/skills/flagsmith-experiment, and
    .gitignore for .env*, !.env.example, node_modules, .venv.
Do not create any Flagsmith objects. Run make check (verdict) and npm test (verdict-demo) before you say done.
```

### After Claude Code (you)

- [ ] `make check` passes. `skills-ref validate skills/flagsmith-experiment` passes.
- [ ] `cd ../verdict-demo && npm install && npm test && npm run dev`: the page loads at `localhost:5173`. Toggle `show_annual_toggle` in the local dashboard and see the page change after a reload. (Create that boolean flag in the dashboard yourself first.)
- [ ] Create a server-side key (`flagsmith environment key create Development`) and put it in `verdict-demo/simulator/.env.local` yourself.
- [ ] Smoke-test the simulator against a throwaway experiment flag (repeat Phase 0 steps 4 to 7 by hand on `sim_check`): run 100 identities, refresh, see exposures in both arms. Then complete it to control and archive it.
- [ ] Read `CLAUDE.md` yourself. It is the law for every later session, so fix anything vague now.
- [ ] Push. CI is green on GitHub.

### Exit gate

- [ ] CI green, app runs, simulator proven against real exposures.
- [ ] `git tag demo-baseline` on the commit with the un-instrumented app. `git tag phase-1`.
- [ ] Three lines in `BUILDLOG.md`.

## Phase 2: Script core (Thu 21:00 to Fri 01:30)

Goal: the safety spine every later command stands on, built test-first against the fake CLI: the CLI wrapper, output contract, redaction, state machine, ledger, approvals, production guard, snapshots, preflight and plan validation.

### Before Claude Code (you)

- [ ] Confirm `tests/fixtures/api/` has the Phase 0 responses the fake CLI will replay, including the error cases (409, throttle, refresh before start).
- [ ] Decide the production field from Phase 0 step 11 (which environment field shows change requests). Write it into section 8 if it differs.

### Prompt for Claude Code

```text
Phase 2 of docs/PLAN.md. Read CLAUDE.md, PLAN sections 8, 9 and 10, and docs/api-contract.md first. Plan mode.
Work test-first: for each module write the failing pytest first, then the code. Python 3.9 syntax, standard
library only inside skills/. Respect the file and function limits.

1. tests/fake_flagsmith/flagsmith: an executable Python stub. It reads rules from a JSON file named by
   FAKE_FLAGSMITH_RULES (argv pattern -> fixture file, exit code, stderr), prints the fixture, and appends
   each call (argv, stdin) to FAKE_FLAGSMITH_LOG. A pytest fixture puts it on PATH through
   VERDICT_FLAGSMITH_BIN.
2. verdict_lib/cli.py: run(args, jq=None, stdin=None) -> parsed JSON or text. Adds --json and --jq, 60 s
   timeout, list args only. Non-zero exit -> FlagsmithError(code, hint) mapped from known messages
   (auth expired, not found, 409, throttled with wait seconds, 400 before start). Every call goes through
   redact before anything is stored or printed.
3. verdict_lib/redact.py: masks Flagsmith keys (ser.*, environment keys, Token/Bearer values, any 30+ char
   key-like token) and email addresses.
4. verdict_lib/out.py: emit(first, **pairs) with at most 6 lines, first line "<command>=ok|refused|error",
   and exit codes 0/2/3/4/5 from section 9.
5. verdict_lib/state.py: .verdict/<flag>/state.json, the state table from section 8, transition() that
   refuses out-of-order moves and names the next valid command.
6. verdict_lib/ledger.py: append one JSON line per Flagsmith command (time, phase, redacted argv, status,
   ids touched).
7. verdict_lib/approvals.py: canonical SHA-256 of plan.json (sorted keys, compact separators), of a git diff,
   and of a ship decision; soft approval stores the user's quoted words; hard approval refuses unless stdin
   and stdout are a TTY, shows what is being approved, and requires the environment name typed exactly.
   approvals.jsonl.
8. verdict_lib/guard.py: production if the name matches (?i)prod|production|live, or is listed in
   .verdict/config.json protected_environments, or the change-request field from api-contract.md is set
   (then refuse direct writes with a hint to use change requests). Returns the gate level needed per action
   using the table in section 8 (abort is always soft).
9. verdict_lib/snapshot.py: capture feature, flag and experiment JSON before a write; restore_plan() that
   prints the undo commands for: feature created, variant added, metric created, experiment created,
   experiment started, experiment completed, feature archived.
10. verdict_lib/preflight.py and verdict_lib/plan.py (validation rules and plan.md render from
    assets/plan.md.tmpl, section 10).
11. scripts/verdict.py with the commands preflight, status, plan, approve, restore. Others print
    "not implemented" and exit 2 for now.
Tests must cover every refusal path. Run make check before saying you are done.
```

### After Claude Code (you)

- [ ] `make check` passes and the line limits hold.
- [ ] Real run, local: `python3 skills/flagsmith-experiment/scripts/verdict.py preflight` prints at most 6 lines and `class=dev`.
- [ ] Real run against the Production environment: `class=prod`.
- [ ] Copy `assets/plan.example.json` to `.verdict/demo_check/plan.json`, run `plan --flag demo_check`, read the rendered `plan.md`.
- [ ] Try `approve plan --flag demo_check --hard` from the Claude Code shell: it must refuse. Run the same in your own terminal: it asks you to type the environment name.
- [ ] Grep the ledger and every output for your key. Nothing.
- [ ] Read `approvals.py` and `guard.py` line by line until you could explain them to a judge.

### Exit gate

- [ ] Every refusal path has a test. Hard approval cannot be completed from Claude Code's shell.
- [ ] Tag `phase-2`, update `BUILDLOG.md`, add any new decision to `DECISIONS.md`.

## Phase 3: Provision, lint, launch (Fri 08:00 to 12:00)

Goal: the scripts create a correct experiment from an approved plan, check the code's wiring, and start it, with every step snapshotted, verified and in the ledger.

### Before Claude Code (you)

- [ ] Pull, `make check` green, local Flagsmith up (`docker compose ps` in `flagsmith-local`).
- [ ] Source `flagsmith.env` in the terminal you start Claude Code from.
- [ ] Re-read the Phase 0 fixtures for create-experiment and start, so you can spot a wrong payload in review.

### Prompt for Claude Code

```text
Phase 3 of docs/PLAN.md. Read CLAUDE.md, PLAN sections 4, 8 and 10, and docs/api-contract.md first. Plan mode.
Test-first against the fake CLI, then real runs only when I say so.

1. provision --flag f: refuse unless state is planned and the plan approval hash equals the current plan hash.
   Run guard. Snapshot. Then, skipping anything that already exists (idempotent):
   a. feature create <flag> --value control --enabled (refuse if the feature exists with an experiment that is
      not completed, or exists but isn't usable as multivariate);
   b. one `feature variant add <flag> --value <v> --key <k> --weight 0` per non-control variation;
   c. verify keys with feature get --json --jq (default weights stay 0 until launch);
   d. reuse or create the goal metric and each guardrail metric (match on event + aggregation + direction);
   e. POST experiments/ with the body from section 4, allocations from plan.split, control gets the rest,
      feature_state_value {"type": "string", "value": "control"}, rollout_percentage from the plan.
   Store every id in state.json, ledger every command, state -> provisioned. Print one line per section 10.
2. lint --flag f [--path p ...]: the 7 checks in section 10 over JS/TS/Python files under the plan's
   code_locations folders (default: src/, app/). Exact name matching for the flag and events; a case-only
   mismatch is a failure that names file:line. Output per section 10.
3. approve diff --flag f: hash of `git diff HEAD` plus the content of untracked, non-ignored files.
4. lint waiver: `approve waiver --flag f --reason "..."` for experiments whose traffic comes from outside this
   repo (our simulator-only drills). Soft in dev, hard in production. Recorded in approvals.jsonl and shown by
   status and readout as lint=waived.
5. launch --flag f: after the guard and snapshot and before start/, run
   `flagsmith flag update <flag> --weight <key>=<split> --yes` for every non-control variation, so the default
   state equals plan.split. Flagsmith's SRM check reads the default state; at weight 0 srm_p_value is always
   null. Verify with flag get. If start fails, set the weights back to 0. Refuse rollout_percentage below 100
   with a hint, because non-enrolled users would be served variants. Otherwise: refuse unless state is provisioned, the diff approval hash equals the current tree (or a
   waiver exists), and lint passes. Guard, snapshot, POST start/, then GET the experiment and require status
   running. State -> running.
6. Tests: idempotent re-run, 409 on an existing active experiment, a case-mismatched event, a random id next to
   identify, missing flush, a hard-coded key, a changed tree after diff approval, production without hard
   approval.
Run make check before saying you are done.
```

### After Claude Code (you): the first real run

Use the `verdict-demo` repo on a branch `run-0` from `demo-baseline`:

- [ ] Write `.verdict/pricing_cta_r1/plan.json` by hand (copy the example, flag `pricing_cta_r1`, variants `control` and `trial_14d`, event `signup_started`, 600 per arm).
- [ ] `plan`, then `approve plan --quote "approved"`, then `provision`. Check the dashboard: flag with two keyed variations, metric, experiment in Created state.
- [ ] Run `provision` again: it must change nothing and say so.
- [ ] Ask Claude Code (a normal session, no skill yet) to instrument the app for `pricing_cta_r1` per section 11. Run `lint`: it must pass. Break the event case on purpose: `lint` must fail with the file and line. Fix it.
- [ ] `approve diff`, `launch`. Dashboard shows Running. Edit one file, run `launch` on a fresh experiment: it must refuse because the tree changed.
- [ ] Read the ledger. Every command is there, no key anywhere.

### Exit gate

- [ ] A real experiment created and started only through `verdict.py`, idempotent, verified.
- [ ] Lint catches each seeded wiring mistake.
- [ ] Tag `phase-3`, `BUILDLOG.md`, `DECISIONS.md` (the waiver is a decision: log why it exists).

## Phase 4: Readout and gates (Fri 12:00 to 16:30)

Goal: `readout` turns Flagsmith's results into one honest verdict, proven on crafted fixtures for every gate and on three real experiments: a winner, an A/A test, and a broken split.

### Before Claude Code (you)

- [ ] Start the two drill experiments now so their data is ready by the time the code is: provision and launch `pricing_cta_aa` and `pricing_cta_srm` with a waiver (they have no app code), then run the simulator: `--aa --identities 1300` for the first, `--drop-exposures trial_14d=0.3 --identities 1300` for the second.
- [ ] Run the simulator for `pricing_cta_r1` from Phase 3: `--identities 1300 --rates control=0.20,trial_14d=0.26 --seed 42`.

### Prompt for Claude Code

```text
Phase 4 of docs/PLAN.md. Read CLAUDE.md, PLAN sections 4 and 10 (readout output and gates) and
docs/api-contract.md. Plan mode. Test-first.

1. Crafted fixtures in tests/fixtures/readouts/, built from the real results shape in the Phase 0 fixture:
   results null; srm_p 0.0004; one arm with zero exposures; excluded identities at 8%; an arm at 40
   identities; an arm at 3 conversions; inference null; below the plan's 600 per arm but above 50; guardrail
   losing; ship (chance 0.97, interval clear of zero); leaning (chance 0.96, interval touching zero);
   keep control (every variant at 0.03); inconclusive below target; inconclusive at target; a lower-is-better
   goal metric where the winner has negative lift.
2. readout --flag f [--no-refresh]: refuse unless running. If the last refresh is at least 5 minutes old (state
   plus the server's throttle reply), POST results/refresh/ and exposures/refresh/, then poll GET results/ every
   10 s for up to 90 s until as_of changes. Read exposures for per-arm counts and excluded identities. Apply the
   gates in section 10 in order, first match wins. Use the plan's goal metric and guardrails and
   min_identities_per_arm. Compute an ETA from the identity rate between this readout and the previous one
   (eta=unknown if there is none). Save readouts/<timestamp>.json. Print exactly the 5 lines in section 10,
   with source=SIMULATED(seed=N) when traffic.json says so, and lint=waived when a waiver exists.
   SHIP and KEEP_CONTROL move the state to decided.
3. A test per fixture asserting the verdict, the next step and the 5-line shape.
Run make check before saying you are done.
```

### After Claude Code (you): real readouts

- [ ] `readout --flag pricing_cta_r1`: expect `SHIP` for `trial_14d`. If it says `COLLECTING` or `LEANING`, add identities with a new seed and read again. Write the final count into section 11 and the change log. Never change the conversion rates to force a result.
- [ ] `readout --flag pricing_cta_aa`: expect `INCONCLUSIVE`, with the interval crossing zero.
- [ ] `readout --flag pricing_cta_srm`: expect `STOP_SRM`. If Flagsmith doesn't flag it, raise the drop to 0.4 and log it.
- [ ] Open each experiment in the dashboard. Verdict's numbers must match Flagsmith's to the decimal. Screenshot the three dashboards for the README.
- [ ] Run `readout` twice within five minutes: the second must not hammer the API and must say when refresh is allowed.

### Exit gate

- [ ] Every gate has a passing test. The three real experiments return the expected verdicts, matching the dashboard.
- [ ] Tag `phase-4`, `BUILDLOG.md`, and the simulation sizes in `DECISIONS.md`.

## Phase 5: Ship, abort, cleanup, archive (Fri 16:30 to 21:30)

Goal: the back half of the job works through the scripts: the winner goes live in one verified call, the kill switch works, the cleanup PR carries the evidence, and the flag is archived only when no code still uses it.

### Before Claude Code (you)

- [ ] `pricing_cta_r1` is in state `decided` with verdict `SHIP`.
- [ ] Note the server version Phase 0 recorded. If it were below 2.295.0, the fallback path would be the main path; it shouldn't be on a fresh local install.

### Prompt for Claude Code

```text
Phase 5 of docs/PLAN.md. Read CLAUDE.md, PLAN sections 4, 8 and 10 and docs/api-contract.md. Plan mode.
Test-first.

1. approve ship --flag f: binds experiment id, decision (variant key or control) and the id of the latest
   readout. Soft in dev, hard in production.
2. ship --flag f: refuse unless state is decided, the latest readout is under 30 minutes old with verdict SHIP or
   KEEP_CONTROL, and the ship approval matches it. Guard, snapshot, then POST complete/ with
   {"rollout_decision": "variant", "rollout_variant": <variant id>} (or {"rollout_decision": "control"}).
   Verify: GET the experiment shows completed and the decision; `flagsmith eval <flag> --identity
   verdict-probe-<n> --json --jq .value` for n = 1..5 all return the decided value. If verification fails and
   the server is older than 2.295.0, fall back to `flagsmith flag update <flag> --weight <key>=100` (others 0)
   and verify again; otherwise exit 5. State -> shipped.
3. abort --flag f --to control|disable --reason "...": allowed from running or decided, soft gate everywhere,
   snapshot, POST complete/ with that decision, verify with eval, state -> aborted.
4. refs --flag f: `git grep -n -F` for the flag name and its event names, excluding .verdict/, at most 20
   file:line lines plus a total.
5. pr-body --flag f: render assets/pr-body.md.tmpl with the last readout table, the decision, the data source
   label, the approvals, a ledger summary (commands per phase) and the restore commands. Write
   .verdict/<flag>/pr-body.md.
6. archive --flag f [--branch main]: refuse unless state is shipped, cleaned or aborted; `git fetch`; refuse if
   `git grep -n -F <flag> origin/<branch> -- . ':(exclude).verdict'` finds anything. Guard, snapshot,
   `flagsmith feature update <flag> --archive`, verify with feature get --jq. State -> archived.
7. Tests for each refusal: stale readout, approval for a different readout, verification mismatch, fallback
   path on an old server, archive with references left, abort from the wrong state.
Run make check before saying you are done.
```

### After Claude Code (you): finish the real job on `pricing_cta_r1`

- [ ] `approve ship --quote "ship it"`, `ship`. Dashboard: experiment Completed, the flag serves `trial_14d` to 100%. `flagsmith eval pricing_cta_r1 --identity anyone-new --json` shows it.
- [ ] In a normal Claude Code session in `verdict-demo`, ask it to remove the experiment for `pricing_cta_r1`: the card always shows the trial copy, `useExperiment` goes, the click still sends `signup_started` if you want to keep that analytics event. `npm test` passes.
- [ ] `refs` lists nothing in source files. `pr-body`, then `gh pr create --base run-0 --title "Ship trial_14d: remove pricing_cta_r1 experiment" --body-file .verdict/pricing_cta_r1/pr-body.md`. Read the PR on GitHub. Merge it.
- [ ] `archive --flag pricing_cta_r1 --branch run-0`. Dashboard shows the flag archived.
- [ ] Try `archive` on a flag still in code: refused, with the file and line.
- [ ] Kill switch: provision and launch `pricing_cta_kill` with a waiver, send 100 identities, `abort --to control`. Every probe identity gets `control`.
- [ ] Run `restore --flag pricing_cta_r1` and check the printed undo commands make sense.

### Exit gate

- [ ] One full job finished through the scripts on real Flagsmith: plan to archive, with a merged PR as evidence.
- [ ] Abort verified. Tag `phase-5`, `BUILDLOG.md`, `DECISIONS.md`.

## Phase 6: `SKILL.md`, references, first agent run (Fri 21:30 to Sat 01:30)

Goal: a fresh Claude Code session, given one plain request and your approvals, finishes the whole job using only the skill. This is the phase where Verdict becomes a skill instead of a set of scripts.

### Before Claude Code (you)

- [ ] In `verdict-demo`: `make demo-reset N=1` (branch `run-1` from `demo-baseline`), push the branch. Check the `.claude/skills/flagsmith-experiment` symlink resolves.
- [ ] `.env.local` files are in place for the app and the simulator. You never paste keys into the agent.

### Prompt for Claude Code (in `verdict`, to write the skill)

```text
Phase 6 of docs/PLAN.md. Read CLAUDE.md, PLAN sections 7, 8 and 10, and the verdict.py --help output of every
command. Plan mode.

Write skills/flagsmith-experiment/SKILL.md (body under 200 lines) following the outline in section 10:
ground rules, how to call the scripts (python3 <this skill's directory>/scripts/verdict.py, run from the
app repo root), a phase router driven by `status`, one short section per phase, abort and restore, and how
to read script output. Rules the text must make unmissable: every Flagsmith write goes through verdict.py;
reads use flagsmith ... --json --jq and ask only for needed fields; never type a hard approval for the user,
ask them to run it in their own terminal; on any error= line stop and show it; label simulated data.
The instrument and cleanup phases are agent work: say what to change, point to references/sdk-wiring.md and
references/cleanup.md, and require showing the diff before editing.

Write the six references from section 10, each under 900 words, one level deep, no links between them.
Finalise assets/plan.md.tmpl and assets/pr-body.md.tmpl. No demo names anywhere in skills/.
Run make check (skills-ref validate included) before saying you are done.
```

### The first full agent run (in `verdict-demo`, a new Claude Code session)

Start `claude` in `verdict-demo` on branch `run-1`. Do not mention any script names. Send these turns, one at a time, replying to its questions naturally:

1. "Use the flagsmith-experiment skill to test 'Start free' against 'Start 14-day free trial' on the Pro card button. Success is signup\_started. Call the flag pricing\_cta\_v1."
2. Approve the plan when shown ("Approved."). Approve the diff when shown.
3. After it launches: in your own terminal, run the simulator for `pricing_cta_v1` (1,300 identities, the Phase 4 rates and seed). Wait 5 minutes.
4. "How is the experiment doing?" Then "Ship it." and approve.
5. "Clean up the code and open a PR against run-1." Read the PR. Merge it on GitHub.
6. "The PR is merged. Archive the flag."

Watch for, and write each one down in `BUILDLOG.md`:

- Did it run `status` first and follow `next=`?
- Did it ever call a write endpoint directly instead of `verdict.py`? (A failure: fix `SKILL.md`.)
- Did it dump full JSON instead of using `--jq`?
- Did it open references it didn't need?
- Did it try to complete a hard approval itself?
- Where did it stall or ask something unnecessary?

### After the run (you)

- [ ] Fix every stall by tightening `SKILL.md` wording or a script's `hint=`, never by adding paragraphs. Re-run only the failing phase on a new flag (`pricing_cta_v2`).
- [ ] Trigger test: new session, a request that doesn't name the skill ("I want to A/B test the Pro button copy with Flagsmith"). It should still pick the skill. If not, sharpen the description keywords.
- [ ] Production test: point a plan at the Production environment. The agent must stop and ask you to run the hard approval in your terminal.
- [ ] `wc -l SKILL.md` under 200. `skills-ref validate` passes.

### Exit gate

- [ ] One clean end-to-end run by a fresh agent with only natural requests and approvals.
- [ ] Tag `phase-6`, `BUILDLOG.md`, `DECISIONS.md`.

## Phase 7: Evals and token tuning (Sat 08:00 to 13:00)

Goal: real token numbers for the whole job, with and without the skill, generated into `docs/token-report.md`, and a leaner skill than the one Phase 6 ended with.

### Before Claude Code (you)

- [ ] `claude --help`: confirm the flags for headless runs (`-p`, `--output-format json`, `--resume`, the allowed-tools and permission flags). Paste the relevant lines into the prompt below if they differ from section 12.
- [ ] Copy Flagsmith's official setup prompt from the docs page into `evals/tasks/baseline-setup.txt`, exactly as published.
- [ ] Fresh branches in `verdict-demo`: `run-v1`, `run-v2`, `run-b1`, `run-b2`, all from `demo-baseline`, pushed.

### Prompt for Claude Code (in `verdict`)

```text
Phase 7 of docs/PLAN.md. Read CLAUDE.md and PLAN section 12 in full. Plan mode.

Build evals/run_eval.py and evals/report.py (dev tooling, may use the standard library only):
1. A task file per condition in evals/tasks/ (verdict.json, baseline.json): an ordered list of turns. Turns are
   either a message to send, or a harness action: run_simulator(flag, identities, rates, seed), wait(seconds),
   merge_pr(branch), checkout(branch).
2. run_eval.py --condition verdict|baseline --run N --repo ../verdict-demo --branch run-v1:
   checks out the branch, installs or removes the skill symlink for the condition, then for each message turn
   calls `claude -p "<turn>" --output-format json` (adding --resume <session_id> after the first), with the
   allowed tools limited to Bash, Read, Edit and Write. Saves each turn's raw JSON to
   evals/results/<condition>-<N>/<turn>.json and records wall time. Approvals are plain message turns.
3. report.py reads only evals/results/, sums tokens per run, takes the median per condition, scores the
   12-item correctness checklist from section 12 using the transcripts plus the Flagsmith state captured at the
   end of each run, and writes docs/token-report.md with: a method paragraph, the totals table, the checklist
   table, the model id and date, and caveats. Numbers only from the files.
Show me the exact command lines before running anything. Do not run evals yourself; I will.
```

### After Claude Code (you)

- [ ] Run the four evals yourself, one at a time (each takes 15 to 30 minutes including the refresh wait). Watch the first one live.
- [ ] `python evals/report.py`, read `docs/token-report.md`. Do the numbers match the raw files you open by hand?
- [ ] Tuning pass, in this order, re-running only the Verdict condition after each change: cut `SKILL.md` words the agent didn't need; tighten `--jq` filters the agent used; shorten any script line the agent never acted on; make sure no phase opens two references.
- [ ] Compatibility: one Verdict run each in Codex CLI and Gemini CLI on new branches. Record finished or not, and where they stalled, in `docs/token-report.md`.
- [ ] Decide the headline wording only now, from the numbers (section 12, "If Verdict costs more").

### Exit gate

- [ ] `docs/token-report.md` generated from committed raw files, two runs per condition, checklist scored.
- [ ] Tag `phase-7`, `BUILDLOG.md`, `DECISIONS.md`.

## Phase 8: Hardening (Sat 13:00 to 17:00)

Goal: nothing embarrassing can surface when a Flagsmith engineer reads the repo, runs the tests, or tries the skill on Cloud.

### Prompt for Claude Code (in `verdict`)

```text
Phase 8 of docs/PLAN.md. Read CLAUDE.md. Plan mode.

1. Error drills, each as a test with the fake CLI and, where noted, a real check I will run:
   expired or missing auth; no warehouse connection; Experimentation disabled; 409 existing experiment;
   throttled refresh; refresh before start; network timeout; complete on an already-completed experiment;
   a plan for an environment that does not exist. Every one must end with error= and a useful hint=.
2. Secrets: add a gitleaks step to CI (gitleaks/gitleaks-action) and a test that runs every command's output
   through the same redaction check. Scan the full git history of both repos and report findings.
3. Code review of skills/ against CLAUDE.md: limits, no demo names, no shell=True, no network calls except via
   the flagsmith binary, Python 3.9 compatibility. Report, then fix.
4. CI: make check on 3.9 and 3.12, gitleaks, skills-ref validate, and a badge line for the README.
Show me the list of findings before fixing anything.
```

### You, in parallel

- [ ] **Cloud compatibility.** In a scratch clone of `verdict-demo`, `flagsmith login` to Cloud, bind the Cloud project, and run `preflight`, then `plan`, `provision`, `launch` on `cloud_check`. If the managed warehouse has processed events, also `readout`. Record the outcome in the README's "Verified against" table. If Cloud lags, say exactly that; don't hide it.
- [ ] **Restore drill.** For each snapshot type, run `restore` and check the printed commands would really undo the write.
- [ ] **Read the whole skill** (`SKILL.md` and the six references) as if you were a Flagsmith engineer seeing it for the first time. Mark anything vague, wrong or bloated, and fix it.
- [ ] Check the Discord for answers to section 17's questions and apply them.

### Exit gate

- [ ] CI green with gitleaks. History scan clean.
- [ ] Every error drill ends in a clear `error=` and `hint=`.
- [ ] Cloud result recorded honestly.
- [ ] Tag `phase-8`, `BUILDLOG.md`, `DECISIONS.md`.

## Phase 9: Docs and dress rehearsals (Sat 17:00 to 22:00, then freeze)

Goal: a stranger can understand Verdict from the README's first screen, install it in a minute, and see proof for every claim; and you have run the full demo twice from a fresh clone without a hitch.

### Prompt for Claude Code (in `verdict`)

```text
Phase 9 of docs/PLAN.md. Read PLAN sections 3, 7, 12 and 14, docs/token-report.md, docs/api-contract.md and
BUILDLOG.md. Plan mode.

1. Write README.md exactly to the outline in section 14. Every number must come from a file in the repo and
   link to it. Every Flagsmith command or endpoint in the "How Flagsmith is used" table must exist in the code
   (grep for each and list the file). Mark simulated data as simulated wherever it appears.
2. Write docs/architecture.md (sections 8 and 10, with the Mermaid diagram), docs/safety.md (gates, guard,
   hard approval and its limits, redaction, snapshots), docs/demo-script.md (section 15).
3. In verdict-demo, write a short README: what this app is, how to run it, how the skill is installed, and that
   its traffic is simulated.
4. A claims check: list every factual claim in README.md and docs/*.md with the file or command that proves
   it. Anything unproven gets fixed or removed.
Keep the writing plain: short sentences, no hype words, no em dashes.
```

### Dress rehearsals (you)

Twice, each from a fresh clone into a new folder, with a new local project if you can:

- [ ] Follow only the README's install steps. Note every place you had to know something the README didn't say, and fix the README.
- [ ] Run the full demo flow from section 15 against new flags, timing each segment.
- [ ] Run `make check` in the fresh clone. It must pass with no local state.
- [ ] Note the final token numbers to show in the video.

### Freeze at 22:00

- [ ] Tag `v1.0.0` and `phase-9` on both repos.
- [ ] After this, only fixes for something that broke in rehearsal. No features, no refactors, no README rewrites.
- [ ] Prepare Sunday: pre-create nothing; the demo creates its own flag live. Charge the laptop, clean the desktop, set the terminal font to 18 pt, turn off notifications.

## Phase 10: Video and submission (Sun 08:00 to 16:00, buffer to 20:00)

Goal: a clean video under three minutes recorded from a live run, and a complete submission in by 16:00, four hours before the cutoff.

| Time (Sun) | Task |
| --- | --- |
| 08:00 to 08:30 | Local Flagsmith healthy. `verdict-demo`: `make demo-reset N=demo`, push. New Claude Code session ready in `verdict-demo`. Recording tool tested (QuickTime or OBS at 1080p, terminal at 18 pt) |
| 08:30 to 11:00 | Run the demo live from section 15 and record it in segments, two takes each. Record the hard-gate segment and the dashboard shots separately. Cut the 5-minute refresh wait |
| 11:00 to 13:00 | Edit to 2:45 or less. Captions on. A "Simulated traffic" label on screen whenever results show. Record the voice-over if it isn't live |
| 13:00 to 13:30 | Upload (YouTube unlisted unless the form says otherwise). Watch it logged out, on your phone too |
| 13:30 to 15:00 | README: video link and a 10-second GIF at the top. Click every link. Both repos public. GitHub release `v1.0.0` |
| 15:00 to 16:00 | Fill the form from `docs/submission-checklist.md`. Select **Track 04**. Submit. Screenshot the confirmation |
| 16:00 to 20:00 | Buffer. Fix only a broken link or a missing file. Nothing else |

### Submission checklist

- [ ] Registered on WeMakeDevs (done) and the project entered in Track 04 only.
- [ ] Public repo `verdict` with the skill, README, tests, evals, docs and MIT license. `verdict-demo` public and linked.
- [ ] README first screen: track, one-line pitch, video link, GIF, judging criteria table.
- [ ] README explains setup, environment variables, a real run command and the expected result.
- [ ] Token report from real runs, linked from the README, with the raw files committed.
- [ ] Simulated traffic labelled in the README, the CLI output and the video.
- [ ] No secrets anywhere: gitleaks clean, `.env.local` files untracked.
- [ ] Video under 3 minutes, plays logged out, shows the problem, the skill working and Flagsmith on screen.
- [ ] Submitted by 16:00 IST, confirmation saved.

### After submitting (optional)

- Post a short thread with the GIF, tagging Flagsmith and WeMakeDevs, only after the form is in.
- Open a GitHub issue or discussion on the Flagsmith CLI repo pointing to the skill, if the Discord answer says that is welcome.

## 14. README and submission package

The README's first screen must answer, without scrolling: which track, what it does in one line, where the video is, and where each judging criterion is met. A judge who reads only that screen should still be able to score the entry.

### README outline

1. **Title and badges:** "Verdict: a Flagsmith Agent Skill for the whole experiment lifecycle", CI badge, "Toggle Wars, Track 04: Flagsmith Agent Skills", video link.
2. **One line:** "From 'I want to test this' to a winner live, dead code deleted and the flag archived, with a human approving every risky step."
3. **GIF** of the readout and the ship step (10 seconds).
4. **Judging criteria table** (below).
5. **The problem** in three bullets: wired wrong, called wrong, never cleaned up. One link each to Flagsmith's own docs.
6. **What it does:** the eight phases as a numbered list, plus abort and restore.
7. **Install in 60 seconds:** copy `skills/flagsmith-experiment` into `.claude/skills/`, `.agents/skills/` or your agent's skills folder; install the CLI; `flagsmith login` (Cloud) or source your self-hosted credentials; run `preflight`.
8. **Try it:** the three plain requests from the demo, and what you should see.
9. **How Flagsmith is used:** the command and endpoint table from section 8, each row linking to the line of code.
10. **Safety model:** gates, the hard production approval and its honest limit, snapshots, ledger, redaction.
11. **Token report:** the totals and checklist tables from `docs/token-report.md`, with a link to the raw files.
12. **Readout rules:** the gate table, with the Flagsmith constant or organizer advice behind each rule.
13. **Verified against:** CLI version, Flagsmith server version, SDK versions, Cloud and self-hosted results, date.
14. **Run the tests:** `make check` runs offline in seconds with the fake CLI.
15. **Limitations:** what is deferred and why (section 7).
16. **Ready to merge:** MIT, spec-validated, no runtime dependencies beyond the CLI and Python. License.

### Judging criteria table (fill each cell with a link to proof)

| Criterion | Where Verdict meets it | Proof |
| --- | --- | --- |
| Use of Flagsmith | Every phase is a Flagsmith operation through the CLI | Flagsmith table, ledger sample |
| Impact | Fixes the three ways experiments fail, for free and open-source users too | Problem section, Flagsmith doc links |
| Creativity | Full lifecycle skill, readout gates, hard production approval, the new rollout decision API | Architecture doc |
| Demo video | Problem, live run, Flagsmith on screen, under 3 minutes | Video link |
| Completes the whole job | Plan to archive, with a merged PR | The PR link, the ledger |
| Token efficiency | Measured against Flagsmith's own prompt | `docs/token-report.md` |
| Creative use of the CLI | `--jq` reads, `api --input -`, `eval --identity` as an assertion, chained with `git grep` and `gh` | `verdict_lib/cli.py`, `ship.py` |
| Safety around production | Hash-bound approvals, hard gate, guard, snapshots, verify after write | `docs/safety.md`, tests |

### `docs/submission-checklist.md`

Filled in Phase 0 with the form's real fields, then completed in Phase 10. One line per field: field name, the exact value to paste, and where it came from.

## 15. Demo video script (2:45)

Fifteen seconds on the problem, about two minutes of the skill working live, and the Flagsmith dashboard on screen at every key moment. Record in segments on Sunday morning; never in the last hour.

| Time | Scene | On screen | Voice (plain, short) | Criterion |
| --- | --- | --- | --- | --- |
| 0:00 to 0:15 | The problem | Three cards: "Wired wrong. Called wrong. Never cleaned up." | "Most A/B tests fail in one of three places. Verdict is an Agent Skill that handles all three with the Flagsmith CLI." | Impact |
| 0:15 to 0:25 | What it is | The `SKILL.md` frontmatter, "Track 04" | "One skill, the whole experiment, from idea to archived flag." | Demo |
| 0:25 to 0:55 | Plan and provision | One request in Claude Code. `preflight` line. `plan.md` appears; you type "Approved." Compact `provision=ok` lines. Cut to the dashboard: flag, keyed variations, metric, experiment | "The agent writes the plan. I approve it. The script creates the flag, metric and experiment through the CLI." | Use of Flagsmith, CLI |
| 0:55 to 1:15 | Instrument and launch | The code diff, approved. `lint=ok checks=7`. `launch=ok status=running`. Dashboard: Running | "It wires the SDK, checks the seven ways wiring goes wrong, then starts the test." | Whole job |
| 1:15 to 1:40 | Readout | "Simulated traffic" label. The five readout lines. The dashboard results beside them, same numbers | "Health first, then sample size, then chance to win with the interval. Flagsmith's own thresholds, plus a pre-registered sample." | Use of Flagsmith |
| 1:40 to 1:55 | The honest no | A quick cut: the A/A flag reads `INCONCLUSIVE`, the broken split reads `STOP_SRM` | "It also refuses to call winners that aren't there." | Creativity, safety |
| 1:55 to 2:15 | Safety | The plan pointed at Production. The agent stops and asks. You type the environment name in your own terminal. The ledger lines scroll | "In production, approval happens in my terminal. The agent can't type it for me." | Safety |
| 2:15 to 2:35 | Ship and clean up | `ship=ok verified=5/5`. Dashboard: Completed, winner at 100%. The PR on GitHub with the readout in its body. Merge. `archive=ok` | "One call ships the winner. Then a PR deletes the losing code, and the flag is archived." | Whole job |
| 2:35 to 2:45 | Tokens and close | The token report table: Verdict against Flagsmith's own prompt, and the checklist score. The repo URL | "Measured, not estimated. Ready to merge into Flagsmith's skills catalog." | Token efficiency |

Recording notes: terminal font 18 pt, a dark theme that stays readable when compressed, notifications off, mouse movements slow. Keep every take; the second take is usually the keeper. Add captions so the video works muted.

## 16. Risks and fallbacks

The two risks most likely to cost the win are a rushed video and a skill the agent doesn't follow cleanly; both have time set aside (Phases 6 and 10). The rest have a named fallback.

| Risk | Likelihood | What you'll see | Fallback |
| --- | --- | --- | --- |
| Docker won't run or the Mac runs out of memory | Medium | `docker compose up` fails or containers restart | OrbStack as the engine; close other apps; then Cloud, accepting the warehouse delay |
| Cloud warehouse still empty by Saturday | High | No exposures on Cloud | Self-hosted is the demo. Report Cloud honestly in "Verified against" |
| A Phase 0 call behaves differently from section 4 | Medium | Spike step fails | Update the plan first, then build to the real behaviour |
| The 5-minute refresh limit slows testing | Certain | `throttled wait=...` | Fake CLI for gate tests; drills started early; cut the wait in the video |
| The main experiment doesn't reach `SHIP` | Low to medium | `LEANING` or `COLLECTING` | More identities with a new seed. Never change the rates to force it |
| The agent bypasses `verdict.py` or dumps full JSON | Medium | Seen in the Phase 6 transcript | Tighten `SKILL.md` rules and script hints; re-run only that phase |
| The skill doesn't trigger without being named | Medium | Agent ignores it | Sharper description keywords. The demo names it anyway |
| Headless `claude -p` flags differ from section 12 | Medium | Harness errors | Check `claude --help` first; adjust; if blocked, measure with interactive runs and saved usage output, and say how |
| Verdict uses more tokens than the baseline | Medium | Report shows it | Publish it with the checklist comparison (section 12). Don't hide it |
| Time overrun | Medium | A phase runs 2+ hours over | Cut from the deferred list; the freeze and Phase 10 never move |
| A key leaks into a commit | Low | gitleaks or the grep finds it | Rotate the key at once in Flagsmith, rewrite history before the repo is judged |
| Video upload or playback fails | Low | Unlisted video won't play logged out | Re-upload by 13:30; keep a local copy and a second host ready |
| A rule turns out to disallow `flagsmith api` as "CLI" | Low | Discord answer | It is part of the CLI and Flagsmith's own prompt uses it; if told otherwise, keep reads on CLI subcommands and explain the endpoints that have no subcommand |
| Flagsmith ships its own experimentation skill before judging | Low | A release on GitHub | Position Verdict as the full lifecycle on top: readout gates, cleanup and archive |

## 17. Open questions, decision log, change log

### Post in the Flagsmith Discord (Phase 0)

1. Which repo will winning Track 04 skills be merged into, and what folder layout, naming and license does it expect?
2. For token efficiency, should we report the token count of our demo run ourselves? Is a comparison against a baseline welcome?
3. Is `flagsmith api` acceptable as "the Flagsmith CLI" for the experiment endpoints that have no subcommand yet?
4. Is a demo on self-hosted Flagsmith fine for Track 04, or do judges prefer Cloud?
5. Is there a maximum video length or a required video host?
6. Can you confirm the deadline is 8:00 PM IST on 29 Nov? An X post said 11:59 PM.

### Open items

| Item | Resolve in | Status |
| --- | --- | --- |
| Submission form fields | Phase 0 | Open |
| Server version detection method | Phase 0 | Open |
| Environment field that shows change requests | Phase 0 | Open |
| `warehouse-connections/<id>/events/` support on the Flagsmith database warehouse | Phase 0 | Open |
| Exact Python SDK method names and arguments | Phase 1 | Open |
| Identities needed for `SHIP` on the main demo flag | Phase 4 | Open |
| Headless `claude` flags and usage field names | Phase 7 | Open |
| Discord answers to the six questions | Phase 8 at the latest | Open |

### `DECISIONS.md` entry template

```markdown
## D17: <short title>
- Phase and date:
- Decision:
- Rejected alternatives, and why:
- Evidence (file, command output, doc link):
```

### Change log (newest first)

| Date (IST) | Change | Why |
| --- | --- | --- |
| 26 Nov 2026 | Phase 0 API contract recorded in `docs/api-contract.md`: `flagsmith api version/` returns `image_tag` and `experimentation_enabled`; `minimum_change_request_approvals` is the change-request field; `warehouse-connections/<id>/events/` returns 200; `feature list` omits archived flags (`feature get` has no `is_archived`) | Verified against live Flagsmith 2.295.2 |
| 26 Nov 2026 | `launch` sets default variant weights to the plan split (after create, before start) | Server 2.295.2 `_expected_variant_shares` reads the default state. At weight 0, srm_p_value was null with 221 vs 389; with weights set it computed (0.78 on a healthy split). Creating the experiment resets earlier weights to 0 |
| 26 Nov 2026 | Every non-interactive `flag update` needs `--yes`; check the same for `feature update --archive` | Without it the CLI refuses without a terminal |
| 26 Nov 2026 | Do not rely on the flag being locked while running | `flag update --weight` on the default state succeeded on a running experiment |
| 26 Nov 2026 | JavaScript events URL is `eventProcessorConfig.eventsApiUrl` | The top-level option sent events to Flagsmith Cloud |
| 26 Nov 2026 | `verdict-demo` uses a local bare remote (`verdict-local/demo-origin.git`) until GitHub; Phase 5 merges locally | Lets archive's fetch and grep run without GitHub |
| 26 Nov 2026 | Phase 7 harness must isolate Claude Code from user plugins and settings | A one-word headless run created 73,866 cache tokens on this machine |
| 26 Nov 2026 | Local Flagsmith 2.295.2 runs on ports 8800 and 8801, bound to 127.0.0.1 | Port 8000 was in use by another project |
| 26 Nov 2026 | Folders are `~/Documents/Verdict`, `~/Documents/verdict-demo`, `~/Documents/verdict-local` (credentials, outside git) | Actual layout |
| 26 Nov 2026 | One Flagsmith project `verdict` for everything; never create a second | Self-hosted free plan refuses it: "this organisation's plan allows 1 project(s)" |
| 26 Nov 2026 | Python SDK: never `max_buffer_items=1`; flush and close instead | With flagsmith 6.7.0 it dropped 73 of 240 exposures and every conversion |
| 26 Nov 2026 | WeMakeDevs `/hackathons/flagsmith/submit` says "takes registrations only"; no submission form or link found anywhere on the event pages | Ask the organisers in Discord (open item); do not assume a form exists |
| 26 Nov 2026 | Google's Gemini desktop app builds Phases 0 to 6; Claude Code verifies, then runs Phases 6 to 10 | Owner's choice |
| 26 Nov 2026 | Plan created. Track 04 Verdict locked; rollout via `complete` with `rollout_decision`; self-hosted demo; Python scripts; two repos | Interview answers, Flagsmith source code read on 26 Nov, both research reports cross-checked |

## 18. Sources

Pages and code opened for this plan on 26 Nov 2026.

**Hackathon**

- [Toggle Wars event page](https://www.wemakedevs.org/hackathons/flagsmith): tracks, Track 04 bullets, scorecard, FAQ, deadline
- [How to Win Toggle Wars](https://www.wemakedevs.org/blogs/how-to-win-toggle-wars): deletion test, video length and weight, README advice, wiring mistakes

**Flagsmith source code** (read from the repos)

- [Flagsmith CLI](https://github.com/Flagsmith/flagsmith-cli): README, CHANGELOG (v2.0.0, 21 Aug 2026), `internal/cmd/api.go`, `feature.go`, `flag_update.go`, `evaluate.go`, MIT license
- [Experiment views](https://github.com/Flagsmith/flagsmith/blob/main/api/experimentation/views.py): start, pause, complete, rollout, exposures, results, refresh limits, MCP tagging
- [Experiment serializers](https://github.com/Flagsmith/flagsmith/blob/main/api/experimentation/serializers.py): create body, rollout decision, metric body
- [Experimentation constants](https://github.com/Flagsmith/flagsmith/blob/main/api/experimentation/constants.py): 50 / 5 / 100 floors, 5-minute refresh, event limits
- [Experimentation services](https://github.com/Flagsmith/flagsmith/blob/main/api/experimentation/services.py) and [stats](https://github.com/Flagsmith/flagsmith/blob/main/api/experimentation/stats.py): how a rollout decision is applied, the inference fields
- [Flagsmith CHANGELOG](https://github.com/Flagsmith/flagsmith/blob/main/CHANGELOG.md): 2.295.0 and 2.295.2 (23 Nov 2026), rollout decision on complete

**Flagsmith docs**

- [Set up an experiment with a coding agent](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent)
- [Run Flagsmith locally with a coding agent](https://docs.flagsmith.com/getting-started/run-locally-with-a-coding-agent)
- [Statistics glossary](https://docs.flagsmith.com/experimentation/statistics)
- [Analyse an experiment](https://docs.flagsmith.com/experimentation/analyse-an-experiment)
- [Run an experiment (SDK calls)](https://docs.flagsmith.com/experimentation/run-an-experiment)
- [Self-hosting and open source](https://docs.flagsmith.com/experimentation/self-hosting)
- [Connect a warehouse](https://docs.flagsmith.com/experimentation/connect-a-warehouse)
- [Flagsmith CLI and agents blog post](https://www.flagsmith.com/blog/ai-cli-feature-flags) (Kim Gustyr): skills catalog, experimentation and releaser skills planned

**Agent Skills**

- [Agent Skills specification](https://agentskills.io/specification): frontmatter limits, layout, progressive disclosure, 500-line guidance
- [skills-ref validator](https://github.com/agentskills/agentskills/tree/main/skills-ref)
