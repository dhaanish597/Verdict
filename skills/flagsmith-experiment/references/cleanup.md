# Cleanup & Archive Reference

After `ship` (or `abort`) completes an experiment and verifies 5/5 probe identities, remove the experiment branch from application code before archiving the flag.

## Step-by-Step Workflow

1. **Find all references:** Run `python3 <skill_dir>/scripts/verdict.py refs --flag <flag>`. This runs `git grep -n -F` for the flag and its metric event names while excluding `.verdict/`.
2. **Create a cleanup branch:** Cut a short-lived branch (for example `cleanup/<flag>`) from the active base branch.
3. **Collapse the experiment branch to the winner:**
   - **React / JS:** Remove `useExperiment('<flag>')` or `getExperimentFlag('<flag>')` and any unused imports. Replace conditional rendering with the winning variation's path directly (or the original control path after `KEEP_CONTROL` / `abort`).
   - **Python / Node:** Remove `get_experiment_flag('<flag>', ...)` and the losing code path; keep only the winning branch.
4. **Keep business analytics events:** Do **not** delete `trackEvent(...)` / `track_event(...)` calls that measure durable product funnel events (such as checkout starts) unless the user explicitly asks to remove them. Removing the flag read is required; removing durable analytics is optional.
5. **Show diff and run tests:** Show the code diff to the user and run the repository's unit tests, type checker, and production build.
6. **Generate PR body:** Run `python3 <skill_dir>/scripts/verdict.py pr-body --flag <flag>`. This renders `.verdict/<flag>/pr-body.md` containing the final readout table, decision, data source label, approvals, ledger summary, and restore commands.
7. **Commit and open PR:** Commit both the cleaned application code and `.verdict/<flag>/` (so git holds the full audit trail), then open the PR using `--body-file .verdict/<flag>/pr-body.md` (or merge locally into the run branch when working against a local remote).
8. **Archive after merge:** Once merged and pushed to `origin/<base>`, record archive approval (`approve archive`) and run `python3 <skill_dir>/scripts/verdict.py archive --flag <flag> --branch <base>`.

## Archive Safety Check

`archive` runs `git fetch origin` and `git grep -n -F <flag> origin/<base> -- . ':(exclude).verdict'`. If any reference to `<flag>` still exists in code on `origin/<base>`, `archive` refuses with exit code 3 and prints the exact `file:line`. After archiving, `archive` confirms the flag no longer appears in `flagsmith feature list`.
