# Generation log

> What Groundwork generated in P10, and the proof that it works.
>
> Generated on 2026-11-17. The user's answers before generation: the planning branch is `main` (renamed from `master`); the check tools are installed in `pipeline/.venv`; AGENTS.md gets a pointer line. After the first test run the user asked for four fixes (decision D-015) and made R-09 a reviewer rule (decision D-014); this log describes the setup after those fixes.

## Generated files
<!-- One row per file created or changed outside groundwork/ (config, wrappers, CLAUDE.md, .claude/). -->
| Path | Purpose |
|---|---|
| `pyproject.toml` | Settings for ruff (rules R-02 and R-16) and the import contracts from architecture.md (rules R-06, R-08, R-10) |
| `groundwork/tools/lint_all.py` | The lint stage: runs ruff and every rule check below. It reports violations per rule for the whole project, so moving or splitting a file never looks like a new violation. In `--file` mode it reports the edited file's violations of any rule that is over its baseline |
| `groundwork/tools/lint_base.py` | Shared helpers for the rule checks: which files are read, and the message format |
| `groundwork/tools/lint_literals.py` | Rule R-01: a brief value or CO2 factor typed as a number (300 and 240 only on a line about range or km) |
| `groundwork/tools/lint_paths.py` | Rule R-03: a path to one person's computer or Drive |
| `groundwork/tools/lint_register.py` | Rule R-04: writing the assumptions register outside the one merge script |
| `groundwork/tools/lint_files.py` | Rule R-08: an evidence script touching one of the four files |
| `groundwork/tools/lint_checks.py` | Rules R-10 and R-11: a check that writes project data, or never calls the `check` helper |
| `groundwork/tools/lint_settings.py` | Rule R-13: anything in the settings folder other than the settings file and its loader |
| `groundwork/tools/lint_builders.py` | Rule R-14: two builders naming the same notebook as their output |
| `groundwork/tools/lint_comments.py` | Rule R-16: comments that excuse a problem |
| `pipeline/checks/run_proofs.py` | The smoke stage: runs every automated proof in verification.md whose script exists, and lists the ones not built yet; `--require-all` fails if any is missing |
| `pipeline/tests/test_lint_rules.py` | The tests stage today: 21 small tests that each rule check catches its violation and leaves allowed code alone |
| `pipeline/run/verify.py` | The one command: a thin wrapper around `groundwork/tools/verify.py`, with the quick mode from decision D-010 |
| `pipeline/run/tool.py` | Runs a tool installed in `pipeline/.venv` (pytest, ruff, lint-imports) on any computer |
| `.claude/settings.json` | The three hooks: plan lock before an edit, lint after an edit, verify when an agent stops on a task branch |
| `.claude/agents/implementer.md` | The agent that carries out one task |
| `.claude/agents/verifier.md` | The agent that checks a finished task against its acceptance checks |
| `.claude/agents/auditor.md` | The agent that re-runs the audit |
| `CLAUDE.md` | Short instructions for every agent: where the plan is, the one command, the hard rules, the branches |
| `AGENTS.md` | One line added at the top, pointing to `CLAUDE.md` and `groundwork/`; nothing else changed |
| `.gitignore` | Four lines added so the check tools' caches are not tracked |

Also changed, inside `groundwork/`: `env.json` (planning branch and per-file lint command), `tools/` (verify.py, ratchet.py and plan_lock_check.py copied unchanged from the skill), `baseline.json` (188 existing violations, counted per rule: 153 for R-01, 18 for R-02, 8 for R-03, 4 for R-04, 2 for R-14, 3 for R-16), `verification.md` (format and imports recorded as skipped until their task; the tests command now goes through `pipeline/run/tool.py`), `rules.md` (R-01's check narrowed; R-09 is a reviewer rule), `tasks/T-005.md`, `tasks/T-032.md` and `lanes.md` (the steps on `main` between waves). Not a file: ruff, import-linter and pytest were installed into `pipeline/.venv`, which git does not track.

## Rules wired
<!--
One row per rule in rules.md that is not a judgment rule.
Where: the config or test file that enforces it (a path that exists).
Violation caught: yes, only after you planted a violation, saw it fail with the rule's
"Why" and "Do instead" in the message, and removed the violation again.
-->
| Rule | Where | Violation caught |
|---|---|---|
| R-01 | `groundwork/tools/lint_literals.py` | yes |
| R-02 | `pyproject.toml` | yes |
| R-03 | `groundwork/tools/lint_paths.py` | yes |
| R-04 | `groundwork/tools/lint_register.py` | yes |
| R-06 | `pyproject.toml` | yes |
| R-08 | `groundwork/tools/lint_files.py` | yes |
| R-10 | `groundwork/tools/lint_checks.py` | yes |
| R-11 | `groundwork/tools/lint_checks.py` | yes |
| R-13 | `groundwork/tools/lint_settings.py` | yes |
| R-14 | `groundwork/tools/lint_builders.py` | yes |
| R-16 | `groundwork/tools/lint_comments.py` | yes |

Notes on these rows:
- **R-09 is not in this table** because it is now a reviewer rule (decision D-014). It can become a tool check once task T-002 has set up the GitHub repository and the four owners are named.
- **R-06, R-08 (import part) and R-10 (import part)** were tested on a scratch copy of `pyproject.toml` with the eight layer folders created as empty packages, because those folders do not exist in the project until the moves. Three planted imports each broke the right contract, and the contract name carries the rule's Why and Do instead. In the project itself the imports stage is skipped until T-014.
- **R-02** covers importing `requests` and `urllib.request`. It does not see a download made by calling curl.
- **R-16** is caught twice for "to do" and "fix me" marker comments: once by ruff's own message and once by the rule check.
- **The baseline is per rule, not per file.** A new violation fails unless another violation of the same rule was removed somewhere in the project. That is weaker than a per-file count, and it is the price of letting files move.

## Environment checks
<!-- Keep these three rows. Result: pass | fail. -->
| Check | How it was tested | Result |
|---|---|---|
| verify passes | Ran `python pipeline/run/verify.py` on `main`: plan-lock PASS; lint PASS with 188 existing violations within the baseline; tests PASS (21 tests); smoke PASS (runs the 1 proof whose script exists and lists 18 as not built yet); format, types and imports reported as SKIP; `VERIFY: PASS`. `--quick` also passes. A file was moved with `git mv` and the lint stage still passed, then the file was moved back | pass |
| plan edit blocked | Created the scratch branch `gw-scratch-lock`, piped a fake edit of `groundwork/vision.md` into `plan_lock_check.py --hook`: exit code 2 with the "Blocked" message. Back on `main` the same edit gave exit code 0. The scratch branch was deleted | pass |
| rule violation caught | Planted one violation per wired rule in scratch files under `pipeline/`: R-01, R-02, R-03, R-04, R-08, R-10, R-11, R-13, R-14 and R-16 each failed the lint stage with the rule's Why and Do instead in the message; R-06, R-08 and R-10 import violations failed on the scratch copy. All scratch files and folders were removed and the lint stage passed again | pass |

## Confirmed by you
- [x] I reviewed the diff of every generated file before it was committed
