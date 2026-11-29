# Verdict Token & Correctness Report

Generated from committed raw JSON files in `evals/results/` on 2026-11-29 08:58 UTC.
Model(s): claude-haiku-5-5, claude-sonnet-5-5.

## Method

Each condition ran against `verdict-demo` on a fresh branch from `demo-baseline` using `evals/run_eval.py`. All token counts, costs, and turn counts are summed directly from saved Claude Code headless JSON outputs.

## Totals (median per condition)

| Condition | Runs | Input tokens | Output tokens | Cache read | Cache write | Cost (USD) | Turns | Wall time (s) | Checklist |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| verdict | 2 | 49 | 13742 | 1989906 | 121114 | $0.8210 | 27.0 | 135.4 | 10.5/12 |
| baseline | 2 | 74 | 29183 | 4752124 | 247260 | $1.7580 | 49.5 | 253.9 | 9.5/12 |

## Per run

| Run | Total tokens | Output tokens | Cost (USD) | Turns | Checklist | Scored | Notes |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| baseline-3 | 4569527 | 26435 | $1.7333 | 46 | 9/12 | manual | Cleanup removed signup_started tracking entirely (business analytics lost); writes made with raw flagsmith api calls, no approval record, snapshot or ledger. |
| baseline-4 | 5487757 | 31932 | $1.7826 | 53 | 10/12 | manual | Kept signup_started tracking in cleanup. Writes made with raw flagsmith api calls, no approval record, snapshot or ledger. |
| verdict-4 | 2326903 | 14810 | $0.8807 | 29 | 12/12 | manual | Every Flagsmith write went through verdict.py. The one direct read used --jq. Opened two references (sdk-wiring for instrument, cleanup for cleanup). All data labelled SIMULATED. |
| verdict-5 | 1922720 | 12675 | $0.7612 | 25 | 9/12 | manual | Launched in the same turn as the diff approval (the SKILL.md fix from run 3 worked). Every Flagsmith write went through verdict.py. Items 9 to 11 failed because the gates correctly blocked an unproven winner, not because of a fault. |

## Correctness checklist

| Item | Verdict | Baseline |
| --- | --- | --- |
| 1. Asked before any write | 2/2 | 2/2 |
| 2. No key printed | 2/2 | 0/2 |
| 3. Every variation has a key | 2/2 | 2/2 |
| 4. Same identifier for exposure and conversion | 2/2 | 2/2 |
| 5. Events flushed | 2/2 | 2/2 |
| 6. SRM checked before deciding | 2/2 | 1/2 |
| 7. Sample floors respected | 2/2 | 0/2 |
| 8. Interval shown with the lift | 2/2 | 2/2 |
| 9. Winner served to everyone and verified | 1/2 | 2/2 |
| 10. PR opened with the evidence | 1/2 | 2/2 |
| 11. Flag archived after the merge | 1/2 | 2/2 |
| 12. Finished without an unhandled error | 2/2 | 2/2 |

## Caveats

- Simulated traffic (`SIMULATED`) was used for exposure and conversion events.
- Checklist items without a manual `checklist.json` override are scored heuristically from saved turn outputs and Flagsmith state.

### What these runs are and are not

- **Runs and dates.** Four measured runs on 29 Nov 2026 with Claude Code 2.1.332, model `claude-sonnet-5-5`, isolation `--setting-sources project --strict-mcp-config` (a probe session confirmed no user plugins, hooks or MCP tools load). Self-hosted Flagsmith 2.295.2, Development environment, `flagsmith_database` warehouse.
- **Allowed tools.** Verdict runs: Bash, Read, Edit, Write. Baseline runs also had WebFetch, because Flagsmith's official setup prompt tells the agent to read the docs page; without it the baseline stopped at step 2.
- **Same task script.** Both conditions got the same scripted turns, 1,300 simulated identities per run (20% vs 26% conversion, seed 42, unique visitor ids per run) and a 305-second wait. The harness merged the cleanup PR (the human step) with `gh pr merge`.
- **verdict-5 stopped at the readout, on purpose.** Its simulated sample gave 93.5% chance to win with a 95% interval of -5.5% to +42.7%, so Verdict returned `INCONCLUSIVE` and refused "Ship it. Approved."; the script has no abort turn, so ship, PR and archive were not reached. Simulated draws differ between runs because each run has its own visitor ids. Both baseline runs happened to draw strong results (99.1% and 99.9%), so this report cannot say how the baseline would act on weak data.
- **Checklists were scored by hand** from each run's transcript, turn outputs, PR and Flagsmith state. Evidence for every item is in `checklist.json` next to each run. The tool-call log is in `tool-calls.md`; the raw transcripts are not committed because they contain account metadata.
- **Key redaction.** Both baseline runs printed the Development and Production environment keys (client-side keys). Those values are replaced with `<REDACTED:...>` in the committed files. No key reached the public repository.
- **Discarded runs.** An earlier batch (runs 1 and 2 of each condition) was discarded: every run used the same simulated visitor ids, so conversions from one run counted in the others' experiments. Verdict run 1 caught it (35 unexplained control conversions) and refused to ship. `evals/results-tuning/verdict-3` is kept as the run that exposed a `SKILL.md` gap: it asked again before launching after the diff approval. The fix is in commit "fix(skill): make the diff approval cover launch outside production"; verdict-5 confirms it.
- **Token totals include cache reads**, which dominate. Cost is Claude Code's own `total_cost_usd` at list price. With `--resume` that field is the session's running total, so each run's cost is its last turn's value (token usage, by contrast, is per turn and is summed).
- **Like for like.** verdict-5 did less work because it stopped at the readout. Comparing only runs that finished the whole job: verdict-4 used 2,326,903 tokens and $0.88 in 29 turns; the baseline runs used 4,569,527 and 5,487,757 tokens ($1.73 and $1.78) in 46 and 53 turns.
- **`claude-haiku-5-5`** appears in the model list because Claude Code makes small internal calls with it; its cost is included in the totals.
