# Verdict: Toggle Wars Submission Checklist

Submission window closes **Sun 29 Nov 2026, 8:00 PM IST** (target submit: **4:00 PM IST**).

## Submission fields

| Field | Value to paste | Source / Proof |
| --- | --- | --- |
| Project name | Verdict | `docs/PLAN.md` (D2) |
| Track | Track 04: Flagsmith Agent Skills | `docs/PLAN.md` (D1), `README.md` |
| Tagline (one line) | From "I want to test this" to a winner live, dead code deleted and the flag archived, with a human approving every risky step. | `README.md` |
| Pitch | Most A/B tests fail in one of three places. They get wired wrong, called wrong, or never cleaned up. Flagsmith's own setup prompt fixes the first. Verdict fixes all three, in one Agent Skill, for any agent that reads Agent Skills. | `docs/PLAN.md` section 7 |
| Primary repo | `Verdict` (public GitHub repo) | TODO(Confirm public URL after push) |
| Companion demo repo | `verdict-demo` (public GitHub repo) | TODO(Confirm public URL after creating and pushing `verdict-demo`) |
| Demo video URL | TODO(YouTube unlisted demo video URL recorded in Phase 10, <= 2:45) | `docs/demo-script.md` |
| Token report | TODO(Summary from `docs/token-report.md` after Phase 7 live evals) | `evals/report.py` |
| License | MIT | `LICENSE` |
| Live submission form fields | TODO(Copy any extra fields from the logged-in WeMakeDevs submission form) | WeMakeDevs Toggle Wars page |

## Pre-submit verification checklist

- [x] `make check` passes offline on Python 3.9 and 3.12 (`48/48` tests, `ruff`, `check_limits.py`, `skills-ref validate`).
- [x] `gitleaks detect` clean on `Verdict` (0 leaks) and `verdict-demo` `main` / `demo-baseline` (0 leaks).
- [x] `SKILL.md` is 121 lines (< 200) and all 6 references are under 900 words, one level deep, zero cross-links, zero demo names.
- [x] Simulated traffic labelled `SIMULATED` in `simulator/simulate.py`, `traffic.json`, `readout` CLI output, `README.md`, and `docs/demo-script.md`.
- [x] Clean evaluation branches (`run-1`, `run-v1`, `run-v2`, `run-b1`, `run-b2`) cut in `verdict-demo`.
- [ ] `Verdict` (`main` + tags) and `verdict-demo` (`main` + `demo-baseline` + `run-1` + `run-v1/v2` + `run-b1/b2`, excluding `run-0`) pushed to public GitHub with green Actions CI (`check` + `secrets`).
- [ ] Phase 6 fresh Claude Code run completed on `run-1` and merged cleanup PR linked in `README.md`.
- [ ] Phase 7 live Claude Code evals (`run-v1`, `run-v2`, `run-b1`, `run-b2`) completed and `docs/token-report.md` generated.
- [ ] Phase 8 Flagsmith Cloud compatibility check recorded in `README.md`.
- [ ] Phase 10 demo video (<= 2:45, captions on, `"Simulated traffic"` label on screen) and 10-second GIF added to `README.md`.
- [ ] Starred `Flagsmith/flagsmith` on GitHub (bonus AirPods draw).
- [ ] Form submitted to Track 04 only before **Sun 29 Nov 2026, 16:00 IST** and confirmation screenshot saved.
