# Rules

> Things the code must never do. Each one is checked by a tool wherever a tool can check it. Every rule is the user's decision.
>
> Draft written by Groundwork on 2026-11-17 from the layers, import rules and nuance bans the user confirmed in architecture.md and the audit findings the user marked "fix". Nothing here is final until the user confirms it at the bottom.

## Rules
<!--
Banned:      the exact thing that is not allowed.
Why:         what goes wrong. Shown in the error message.
Do instead:  the allowed way. Shown in the error message.
Enforced by: the tool or test that catches it (e.g. "ruff banned-api", "import-linter", "pytest tests/test_x.py"),
             or "judgment: <why no tool can check it>". At most 10 judgment rules.
Scope:       where it applies (e.g. "all", "all but src/io/", "notebooks/").
Severity:    error | warning.
Source:      where the rule came from: an audit finding (A-xx), a layer's "Must never" (L-xx),
             "import rules", "nuance ban", or "own experience". Several are allowed, comma-separated.
-->
| ID | Banned | Why | Do instead | Enforced by | Scope | Severity | Source |
|---|---|---|---|---|---|---|---|
| R-01 | Typing a brief value or a CO2 factor as a number in code or notebook text (1.30, 1.85, 300, 240, 615000, 800000, 2.787, 0.1084) | A typed copy keeps the old number when the settings change | Call `load_settings` and use the named value | custom script `groundwork/tools/lint_literals.py` that searches for the listed numbers (300 and 240 only on a line that also mentions range or km) | all but `pipeline/settings/` | error | nuance ban, A-01, A-02 |
| R-02 | Direct web requests (`requests.get`, `urllib`, curl) | Many separate download helpers exist, and notebooks can silently fetch newer data than the data that was checked | Call `fetch`, which saves a dated raw copy with its checksum | ruff banned-api | all but `pipeline/common/fetch.py` | error | nuance ban, A-03, A-14 |
| R-03 | A path to one person's computer or Drive (`C:/Users/`, `/content/drive/MyDrive/`, `~/.codex`) | The project must run on five computers and on Google Colab | Call `project_root` | custom script `groundwork/tools/lint_paths.py` that searches for those path patterns | all but `pipeline/common/paths.py` | error | nuance ban, A-10, A-26 |
| R-04 | Writing the assumptions register | A check script that writes the register changes the thing it is checking, and four copies of the merge logic drift apart | Write your topic's assumptions file; `merge_register` builds the register | custom script `groundwork/tools/lint_register.py` that searches for writes to the register file | all but `pipeline/register/merge_register.py` | error | nuance ban, A-04, A-16, L-05 |
| R-05 | Calculating or typing a number that is shown to the jury inside the page, report or pitch | The brief says the page must show exactly the data of the four files; a number made in a deliverable was never checked | Calculate it in `pipeline/analysis/`, save it in a table, and read it with `read_table` | judgment: no tool can tell a displayed result from a layout number | `pipeline/deliverables/` | error | nuance ban, A-11, A-12, A-13, L-07 |
| R-06 | A layer importing code from a layer it is not allowed to use | When folders depend on each other's code, two people cannot work on them at the same time | Pass results as tables with `read_table` and `write_table`; put shared code in `pipeline/common/` | import-linter contracts | all | error | import rules |
| R-07 | Analysis logic or a number about Madrid inside the shared helpers | Helpers must work for any city, and analysis hidden in a helper is not reviewed as analysis | Put it in the topic's folder under `pipeline/analysis/`, or in the settings file | judgment: no tool can tell analysis from a helper | `pipeline/common/` | error | L-02 |
| R-08 | Running a download or an evidence script from inside a notebook or the story page, or an evidence script writing one of the four files | Results must come from saved and checked data, not from whatever the internet returns that day | Run evidence first through `rebuild_all`; notebooks only read tables | import-linter contract (analysis and deliverables may not import evidence) plus custom script `groundwork/tools/lint_files.py` | `pipeline/evidence/`, `pipeline/analysis/`, `pipeline/deliverables/` | error | L-03 |
| R-09 | Editing a topic folder that belongs to someone else | Two people changing the same topic overwrite each other | Ask the topic's owner, or agree a change to the table that passes between the topics | judgment: who may edit a folder can only be checked at review until the GitHub repository and its owners exist (T-002) | `pipeline/analysis/` | error | L-04 |
| R-10 | A check script that writes project data or imports the code it is checking | A check must be safe to run again and must be independent of what it checks | Write only to the check's own report; recompute the result independently | import-linter contract (checks may not import analysis) plus custom script `groundwork/tools/lint_checks.py` | `pipeline/checks/` | error | L-06, A-16 |
| R-11 | A check that only prints, or that passes when a file is missing or empty | "All checks pass" can be true while an input is absent | Use `check`, which stops the script with an error on any failure | custom script `groundwork/tools/lint_checks.py` (every check file must call `check`) | `pipeline/checks/` | error | A-24, L-06 |
| R-12 | Analysis logic inside the run folder | The rebuild command must only call the steps in order, so that what runs is what was reviewed | Put the logic in the topic's folder and call it from `rebuild_all` | judgment: no tool can tell orchestration from analysis | `pipeline/run/` | error | L-08 |
| R-13 | Code in the settings folder that reads data or calculates a result | Settings must be the same for everyone and must not depend on data | Keep only the settings file and `load_settings` there | custom script `groundwork/tools/lint_settings.py` (only the settings file and its loader may exist there) | `pipeline/settings/` | error | L-01 |
| R-14 | Two builders writing the same notebook file | Build order then decides what the notebook contains, and two people cannot work on it at once | One builder per notebook part, joined by one assemble step | custom script `groundwork/tools/lint_builders.py` | `pipeline/analysis/` | error | A-15 |
| R-15 | Running a notebook's builder script once its owner has started editing the notebook (decision D-030) | The builder regenerates the notebook and overwrites the owner's edits | Edit the notebook directly; `rebuild_all` executes the notebooks and does not regenerate them | judgment: no tool can tell whether an owner has started editing | `pipeline/analysis/notebooks/` | error | L-04 |
| R-16 | Comments that excuse a problem instead of fixing it ("temporary", "hack", "fix later", "TODO", "FIXME", lint-disable comments) | The problem stays in the code and the next person or agent copies it | Fix the problem now, or write it down as a task | ruff flake8-fixme rules plus custom script `groundwork/tools/lint_comments.py` for "temporary", "hack" and lint-disable comments | all | error | own experience |

## Confirmed by you
- [x] I chose every rule, and I can say why each one exists
