
### How to close an assumption

The assumptions register is the single table of every assumption: `pipeline/register/assumptions_register.csv` (read it, never edit it). Your topic's rows come from your topic's assumptions files in `pipeline/register/assumptions/`, named after the `owner` column. Those files are yours to edit.

For each open row listed above:

1. Read the full row in the register: `variable`, `value_or_range`, `why_it_matters`, `sensitivity_check` and `gate_note` say what was assumed and what test was asked for.
2. Test it in your notebook: add a cell, next to the place the value is used, that changes the value over the range in the row and prints what happens to the result that matters. Keep the cell and its output; the jury reads it.
3. If the result holds, the assumption is tested. If it does not hold, fix or replace the value, give its source or label it as an assumption (evidence tag V, D, P or A), and test again.
4. Write the outcome into the same row of your topic's assumptions file: what you ran, in which notebook section, and what came out.
5. If the row needs a choice by the team and not a test, do not choose. Write the options in one line and send them to the user.

Not decided yet: the exact words to put in the `status` column of a topic's assumptions file. The register itself uses `open`, `tested-holds`, `tested-fails` and `team-decided`. Until the user confirms, write one of those four words followed by a short note.

Do not add a row with an ID another topic uses: the merge into the register stops on a repeated ID.

### Rules everyone follows

- Edit your notebook directly. You are its only editor; do not open another person's notebook to change it. Reading it is fine.
- Do not type a brief value or a CO2 factor as a number; read it from the settings the notebook already loads.
- No accounts, API keys or log-ins; only publicly accessible sources. Never invent a number, a web address or a quote: a missing value is a sourced value or a labelled assumption.
- Every value carries an evidence tag: V verified, D derived, P proxy, A assumption.
- Every step prints what it loaded or saved, with row counts. Every table you save is read back from disk and printed.
- Do not leave "temporary", "hack" or "fix later" comments.
- Before you tell the user a task is done: Runtime, Restart session and run all. The notebook must run from top to bottom with no error cell and every output saved.
- If something in this cell is unclear, missing or contradicts what you find, do not decide it yourself. Ask the user.
