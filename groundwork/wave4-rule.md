# Wave 4 to 6 rule: agents do the teammates' work (decision D-037)

> Written on 2026-11-19 on `main`, after the user said the four teammates dropped out. It changes who does the work and where, not what the work is. Every task goal, limit and proof stays as the user decided it.

## What changed
- The four teammates are gone. Lanes LN-10 to LN-17 and LN-19 are done by agents in the repository, one branch and one worktree per lane (`gw/LN-x`).
- The report (T-029, LN-18) stays with the user. The new-person test (T-031) and the notebook sign-offs need a person and stay with the user.
- The story page (T-028) and the pitch (T-030) are first drafts by an agent. The user then works on them back and forth.
- The Colab folder hand-over (D-032, D-034) is no longer how the work is done. The notebooks must still run top to bottom on Google Colab, because that is the quality bar of the brief.

## What a topic task may touch
The wave 4 tasks listed only the topic's code folder, because the plan expected a person editing a notebook in Colab. An agent doing the same task also needs the files that person would have changed. So each wave 4 task now lists, under "May touch":
- the topic's own notebook in `pipeline/analysis/notebooks/` (edited directly, never regenerated with the builder: R-15),
- the tables that notebook saves in `pipeline/analysis/handoff/`,
- the topic's own file, or its own columns of File_2, in `pipeline/analysis/files/`,
- the topic's own assumptions files in `pipeline/register/assumptions/` (never the register itself: R-04),
- `pipeline/settings/settings.py`, only to add a named value that replaces a typed-in number,
- new test files for the task in `pipeline/tests/`.

Nothing else. A topic agent never edits another topic's notebook, tables, file or assumptions.

## Acceptance checks whose script is not built yet
Several proofs name a check script that task T-025 writes in the same wave. A topic agent does not write that script (a check must be independent of the code it checks: R-10). The topic agent prints the measured result in its notebook and states it in its report. The proof itself runs on the integration branch, after T-025 is merged there. A task whose proof then fails goes back to its topic.

## Where the work is joined
- Lanes are merged into the branch `gw/integration`, in the order Lines, Depots, The plan, then Benchmark, NB4 and Checks. They are not merged into `main`.
- Waves 5 and 6 (register, final replay and freeze, story page, pitch) run on `gw/integration`.
- `main` receives `gw/integration` only after the user has judged the result.
- Where two lanes changed the same saved table, file or executed notebook, the conflict is settled by running the notebooks again in chain order (task T-027), never by picking one side by hand.

## What stays banned
- Signing off a notebook on a person's behalf.
- Recording a new-person test answer nobody gave.
- Marking a brief requirement as met without evidence.
- Inventing a number: a missing value is a sourced value or a labelled assumption.
- Changing the conversion order to make a check pass, reducing the number of random draws, changing what the day replay measures, adding a third bus type.
