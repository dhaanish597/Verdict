# Readout Gates & Statistical Interpretation Reference

Verdict never computes custom Bayesian statistics. It reads Flagsmith's server results and applies ordered decision gates (first match wins) built on Flagsmith's constants plus pre-registered sample and credible-interval discipline.

## Ordered Gate Table (First Match Wins)

| # | Condition | Verdict | Next Step |
| --- | --- | --- | --- |
| 0 | Experiment not running or `results` is `null` | `WAITING` | Wait for warehouse computation and refresh |
| 1 | `srm_p_value < 0.001` | `STOP_SRM` | Do not act on results; investigate split wiring |
| 2 | Any arm has `0` exposures, or `excluded_identities > 5%` of total | `STOP_WIRING` | Run `lint` and fix identity / exposure wiring |
| 3 | Any arm `< 50` identities, `< 5` conversions (occurrence metric), `inference` null, or `< min_identities_per_arm` | `COLLECTING` | Keep collecting; check ETA |
| 4 | Best variant has `chance_to_win <= 5%` on any guardrail metric | `HOLD_GUARDRAIL` | Hold ship; recommend `abort --to control` |
| 5 | Best variant has `chance_to_win >= 95%` AND 95% credible interval is clear of zero on the good side | `SHIP` | `approve ship`, then `ship` |
| 6 | Best variant has `chance_to_win >= 95%` AND interval touches or crosses zero | `LEANING` | Keep running; effect size is still uncertain |
| 7 | Every variant has `chance_to_win <= 5%` | `KEEP_CONTROL` | `approve ship` (decision: `control`) |
| 8 | Anything else | `INCONCLUSIVE` | If pre-registered sample is reached, recommend `abort --to control`; otherwise keep running |

## Reading the 5-Line Output

```text
readout=ok verdict=SHIP variant=trial
health=ok srm_p=0.4200 excluded=0 exposures=control:612,trial:598
sample=ok target=600/arm smallest_arm=598
chance_to_win=99.6% lift=+33.1% ci=[+8.0%,+61.2%] guardrails=ok
source=SIMULATED(seed=42) as_of=2026-11-28T10:14Z next="approve ship"
```

- **SRM p-value (`srm_p`):** Chi-square goodness-of-fit test on observed vs expected exposure counts. Flagsmith starts computing SRM at 100 total identities and requires default variant weights to match the planned split. Below `0.001` indicates a broken split; never ship.
- **Excluded identities (`excluded`):** Identities observed in more than one variation are quarantined by Flagsmith. Above 5% indicates an unstable identifier.
- **Chance to win (`chance_to_win`):** Posterior probability that the variant outperforms control. It is a belief, not a standalone pass mark.
- **Relative lift & 95% CI (`lift`, `ci`):** Always report the credible interval alongside the lift. For an `increase` metric, `ci_low` must be strictly above `0.0%` to `SHIP`; for a `decrease` (lower-is-better) metric, `ci_high` must be strictly below `0.0%`.
- **Source label (`source`):** Prints `SIMULATED(seed=N)` whenever `.verdict/<flag>/traffic.json` records simulated traffic, and `live` otherwise.
- **Refresh throttle (`refresh_in`):** Flagsmith limits refreshes to once per 5 minutes. Calling `readout` within the cooldown reads cached results without hammering the API.
