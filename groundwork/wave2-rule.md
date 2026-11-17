# Wave 2 rule: move and repoint only (decision D-024)

Written on `main` on 2026-11-17 under the user's hand-over (D-017), after three wave 2 lanes stopped on the same problem: every lane moves files that the other lanes' files point at.

This rule narrows tasks T-006 to T-012. Where it and a task's Goal disagree, this rule wins.

## What a wave 2 task does
1. **Move** the files the task owns into the target folders given in the "Current to target mapping" table of `architecture.md`, with `git mv`. File names do not change. Where the mapping says "split" and gives several folders, pick by the file's topic and list your choices in your report.
2. **Repoint path strings** inside the files the task owns, and nothing else in them:
   - a reference to anything that moves in wave 2 (in your lane or another) becomes its **target path** from the mapping table, file name unchanged;
   - a reference to anything that moves in wave 3 (`pipeline/notebooks/`, `pipeline/handoff/`, `pipeline/files/`, `params.json`) stays as it is today. T-013 repoints those, and T-013 may fix any path anywhere under `pipeline/` and in `AGENTS.md`.
3. Because the other lanes are not merged yet, a moved script may not be runnable inside the lane. That is expected. The acceptance checks of the task still have to pass.

## What a wave 2 task does not do (deferred, not dropped)
- Replacing copy-pasted helpers with the shared ones in `pipeline/common/`, and changing any download call to `fetch`.
- Building `merge_register`, the `check` helper, or the single list of expected outputs.
- Changing what any script calculates, prints, writes or asserts; changing any value in any table; re-running any builder or download.
- Removing existing rule violations. The lint baseline allows the existing ones; do not add new ones.
- Touching a file another lane owns, even for a one-line path fix. Name it in your report instead.

## Fixed names other lanes rely on
- Register: `pipeline/register/assumptions_register.csv`. Stage records and verdicts: `pipeline/checks/verdicts/`, file names unchanged. Files a check writes: `pipeline/checks/verdicts/reports/`, file names unchanged. The 27 stage check scripts stay in `pipeline/scripts/` in wave 2 (decision D-025); T-025 moves them.
- Raw downloads: `pipeline/evidence/data_raw/`. Evidence tables: the target the mapping gives for `pipeline/research/`.
- The fetch log: `pipeline/evidence/data_raw/fetch_log.csv` (T-006 changes that one path in `pipeline/common/fetch.py` and its test).
