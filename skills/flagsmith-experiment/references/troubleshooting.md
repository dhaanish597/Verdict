# Troubleshooting Experiments Reference

Use this guide when `readout` returns `STOP_SRM`, `STOP_WIRING`, or `WAITING`, or when exposures or conversions stay at zero.

## 1. `STOP_SRM` (`srm_p_value < 0.001`)

Sample Ratio Mismatch means observed arm counts diverge from the planned split far beyond random chance. **Do not ship or act on the results.**

Common causes:
- **Dropped exposures in one arm:** Client crashes, ad blockers, or conditional rendering that only fires `useExperiment` / `getExperimentFlag` in one branch.
- **Unstable identifier:** Calling `identify(crypto.randomUUID())` or generating a new ID per request splits one user across arms.
- **Default weight mismatch:** On Flagsmith 2.295.x, `_expected_variant_shares` reads the flag's default multivariate weights. Verdict sets these during `launch`; verify `flagsmith flag get <flag> --json` matches `plan.split`.
- **Bot or cached SSR traffic:** CDN caching a variant response serves one arm disproportionately.

Action: Run `verdict.py abort --flag <flag> --to control --reason "SRM detected"`, fix the wiring bug, and start a fresh experiment.

## 2. `STOP_WIRING` (Zero Exposures or Excluded > 5%)

- **Zero exposures in an arm:** Check that every non-control variation has a `key` (`flagsmith feature get <flag> --json`). Variations created without a key never record `$flag_exposure`.
- **Zero exposures across all arms (JS/React self-hosted):** Ensure `enableEvents: true` AND `eventProcessorConfig: { eventsApiUrl }` are set. Top-level `eventsApiUrl` is ignored by `@flagsmith/flagsmith` and posts to Cloud (403).
- **High excluded identities (> 5%):** Identities seen in two different variants are quarantined by Flagsmith. Verify the identity is persisted before `useExperiment` runs and does not change mid-session (for example anonymous -> logged-in without consistent ID).

## 3. Zero Conversions (Exposures OK, Conversions Flat)

- **Case mismatch:** Event names are case-sensitive (`checkout_started` != `Checkout_Started`). Run `verdict.py lint --flag <flag>` to catch case-only mismatches with `file:line`.
- **Identifier mismatch:** `get_experiment_flag` and `track_event` must pass the exact same `identifier`.
- **Unflushed events:** Short-lived scripts or page navigations drop buffered events unless `flushEvents()` / `flush_events()` + `close()` is called. Never use `max_buffer_items=1` in Python under high throughput.

## 4. `WAITING` or `throttled`

- Warehouse computation takes ~30–60 seconds on self-hosted Postgres (`flagsmith_database`) and up to a few hours on Flagsmith Cloud's managed warehouse.
- Flagsmith enforces a 5-minute cooldown between `refresh/` requests. Use `readout --flag <flag> --no-refresh` to inspect the latest cached snapshot without waiting.
