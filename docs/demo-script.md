# Verdict Demo Video Script (Target: 2:45)

Record in segments at 1080p, terminal font 18 pt, dark theme, notifications off. Keep every take; add captions so the video works muted. Show a "Simulated traffic" label on screen whenever simulated results appear.

| Time | Scene | On screen | Voice (plain, short) | Criterion |
| --- | --- | --- | --- | --- |
| 0:00 to 0:15 | The problem | Three cards: "Wired wrong. Called wrong. Never cleaned up." | "Most A/B tests fail in one of three places. Verdict is an Agent Skill that handles all three with the Flagsmith CLI." | Impact |
| 0:15 to 0:25 | What it is | `SKILL.md` frontmatter, "Track 04" | "One skill, the whole experiment, from idea to archived flag." | Demo |
| 0:25 to 0:55 | Plan and provision | One request in Claude Code. `preflight=ok`. `plan.md` appears; type "Approved." `provision=ok`. Cut to Flagsmith dashboard: flag, keyed variations, metric, experiment. TODO(dashboard screenshot/clip) | "The agent writes the plan. I approve it. The script creates the flag, metric and experiment through the CLI." | Use of Flagsmith, CLI |
| 0:55 to 1:15 | Instrument and launch | Code diff, approved. `lint=ok checks=7`. `launch=ok status=running`. Dashboard: Running. | "It wires the SDK, checks the seven ways wiring goes wrong, then starts the test." | Whole job |
| 1:15 to 1:40 | Readout | "Simulated traffic" label. The five readout lines (`verdict=SHIP`). Dashboard results beside them showing matching numbers. TODO(dashboard screenshot/clip) | "Health first, then sample size, then chance to win with the interval. Flagsmith's own thresholds, plus a pre-registered sample." | Use of Flagsmith |
| 1:40 to 1:55 | The honest no | Quick cut: A/A flag reads `INCONCLUSIVE`, broken split reads `STOP_SRM`. TODO(dashboard screenshots) | "It also refuses to call winners that aren't there." | Creativity, safety |
| 1:55 to 2:15 | Safety | Plan pointed at Production. Agent stops and asks. Human types `Production` in their own terminal. Ledger lines scroll. | "In production, approval happens in my terminal. The agent can't type it for me." | Safety |
| 2:15 to 2:35 | Ship and clean up | `ship=ok verified=5/5`. Dashboard: Completed, winner at 100%. Cleanup PR on GitHub with readout in body. Merge. `archive=ok`. | "One call ships the winner. Then a PR deletes the losing code, and the flag is archived." | Whole job |
| 2:35 to 2:45 | Tokens and close | Token report table (`docs/token-report.md`): TODO(final Verdict vs baseline token numbers and checklist score from Phase 7). Repo URL. | "Measured, not estimated. Ready to merge into Flagsmith's skills catalog." | Token efficiency |
