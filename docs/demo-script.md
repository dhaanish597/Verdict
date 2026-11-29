# Verdict Demo Video: Voice Script, Shot List, and FFmpeg Assembly (Target: 2:40)

Status: Recorded on 29 Nov 2026 as `docs/media/verdict-demo-live.mp4` (2:39). The terminal footage is rendered from the live Claude Code session log (stream-json) of one run in `verdict-demo` on `run-1`; every approval in it was typed by the author and forwarded word for word. Dashboard, app and pull request footage are screenshots taken during that run. The Production approval was typed by the author in their own terminal and recorded with `script -r`. Narration uses the author's own cloned voice (VoiceStudio). The demo run used 3,326,165 tokens (`evals/session_tokens.py`).

## Recording setup (before take 1)

- Resolution and layout: 1920x1080 (1080p), 30fps, Do Not Disturb ON, clean desktop.
- Terminal: 18 pt monospace font, high-contrast dark theme, ~100x28 window so output stays readable under video compression.
- Browser tabs ready:
  1. `verdict-demo` live pricing app on local Vite dev server (port 5173, started with `npm run dev`).
  2. Local Flagsmith dashboard on port 8800 (logged in, Development environment open).
  3. Cleanup PR tab in `verdict-demo` (after Segment 7).
- Audio: record real human narration (live or as a separate voice-over track synced in post). Never pass synthetic speech off as a human.
- Label rule: keep a visible `"Simulated traffic"` badge on screen whenever simulated experiment results appear (Segments 5 and 6).

## Shot list & exact human voice-over script (2:40 total)

| Time | Segment | Exact on-screen capture (what to record) | Exact human narration (read verbatim) | Criterion |
| --- | --- | --- | --- | --- |
| 0:00–0:15 | **1. The Problem** | Split screen: `verdict-demo` pricing page ("Start free" Pro CTA) beside a title card: *"Wired wrong. Called wrong. Never cleaned up."* | "Most A/B tests fail in one of three places: they get wired wrong, they get called wrong, or they never get cleaned up. Verdict is a Flagsmith Agent Skill that handles all three through the Flagsmith CLI." | Impact |
| 0:15–0:25 | **2. What Verdict Is** | Editor/terminal showing `skills/flagsmith-experiment/SKILL.md` frontmatter (`name: flagsmith-experiment`, `121` lines) and `skills-ref validate` passing. | "One spec-validated skill takes a coding agent from hypothesis to a shipped winner, deleted dead code, and an archived flag." | Track 04 / Demo |
| 0:25–0:55 | **3. Plan & Provision** | Terminal running Claude Code in `verdict-demo` (`run-1`): paste the plain request (*"Use the flagsmith-experiment skill to test 'Start free' against 'Start 14-day free trial'..."*). Show `preflight=ok`, rendered `plan.md` with SHA-256, typing `"Approved."`, and `provision=ok`. Cut to Flagsmith dashboard showing the new multivariate flag, keyed variations, metric, and experiment in Created state. | "I give Claude Code one plain request. The agent plans the test and waits for my approval. Then Verdict's script creates the multivariate flag, keyed variations, metric, and experiment through the Flagsmith CLI." | Use of Flagsmith, CLI |
| 0:55–1:15 | **4. Instrument, Lint & Launch** | Show the React SDK code diff (`useExperiment`, `identify`, `trackEvent`, `flushEvents`), approve it, show `lint=ok checks=7 warnings=0`, and `launch=ok status=running`. Cut to Flagsmith dashboard showing **Running**, and reload the live app showing the Pro button. | "Next, the agent wires the React SDK behind my approval. Verdict's seven-check linter catches common bugs like case-mismatched events before launch starts the experiment." | Completes whole job |
| 1:15–1:40 | **5. Readout (`SHIP`)** | **On-screen overlay: `Simulated traffic (seed=42)`**. Cut the 5-minute refresh wait. Show `verdict.py readout` 5-line output (`verdict=SHIP`, `srm_p=0.5791`, `99.9%`, `lift=+50.6%`, `ci=[+18.8%,+82.5%]`) beside the Flagsmith dashboard results page showing matching numbers. | "Using simulated SDK traffic, Verdict checks sample ratio health first, then pre-registered sample floors, then Flagsmith's chance to win and credible interval." | Use of Flagsmith |
| 1:40–1:55 | **6. The Honest No** | **On-screen overlay: `Simulated traffic`**. Quick cut of two terminal readouts + Flagsmith dashboard: `pricing_cta_aa` returning `INCONCLUSIVE` (CI crosses zero) and `pricing_cta_srm` returning `STOP_SRM` (`srm_p=0.0000`). | "It also refuses to call winners that are not there: an A/A test returns inconclusive, and a broken split triggers an immediate SRM stop." | Creativity, Safety |
| 1:55–2:12 | **7. Production Safety** | Terminal showing a non-TTY shell attempting `approve ship --hard` -> `approve=refused error=tty_required` (exit 3). Switch to your own terminal typing `Production` to approve. Scroll 3 lines of redacted `ledger.jsonl`. | "In production, the agent cannot self-approve. A hard TTY gate requires me to type the environment name in my own terminal, and every write is snapshotted and redacted in the ledger." | Safety around production |
| 2:12–2:30 | **8. Ship, Cleanup PR & Archive** | Terminal: `ship=ok decision=variant:trial_14d verified=5/5`. Cut to Flagsmith dashboard: Completed, winner at 100%. Cut to cleanup PR showing `.verdict/<flag>/pr-body.md` and passing checks, merge it, then terminal: `archive=ok archived=true`. | "One audited call ships the winner and verifies five probe identities with flagsmith eval. Then the agent removes the experiment code in a PR, and Verdict archives the flag only after zero references remain." | Completes whole job |
| 2:30–2:40 | **9. Measured Tokens & Close** | Terminal/browser showing `docs/token-report.md` (measured Verdict vs baseline tokens and 12-item checklist score) and the public Verdict repository. | "Token efficiency is measured against Flagsmith's own setup prompt, not estimated. Verdict is MIT-licensed and ready for Flagsmith's skills catalog." | Token efficiency |

## Post-production FFmpeg commands (after recording raw segments)

Record each segment as `seg01.mov` .. `seg09.mov` (1920x1080, 30fps) plus `narration.m4a`:

```bash
printf "file '%s'\n" seg01.mov seg02.mov seg03.mov seg04.mov seg05.mov seg06.mov seg07.mov seg08.mov seg09.mov > concat.txt
ffmpeg -y -f concat -safe 0 -i concat.txt -i narration.m4a \
  -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p" \
  -c:v libx264 -crf 20 -preset medium -r 30 -movflags +faststart \
  -c:a aac -b:a 192k -shortest \
  docs/media/verdict-demo-live.mp4

ffmpeg -y -ss 00:01:15 -t 10 -i docs/media/verdict-demo-live.mp4 \
  -vf "fps=10,scale=960:-1:flags=lanczos,split[s0][s1];[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse" \
  docs/media/verdict-demo.gif
```
