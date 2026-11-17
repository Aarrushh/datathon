# Madrid bus transition

How do we move EMT Madrid's bus fleet to zero-emission in the way that is most cost-optimal, most convenient for the people of Madrid, and most efficient to actually install and roll out?

This project is planned with Groundwork. The plan is in `groundwork/` and was decided by the user. **You carry out the plan. You do not change it or add to it.**

## Read before you work
| When you need | Read |
|---|---|
| What this is for | `groundwork/vision.md` |
| What it does, and the one name for each thing | `groundwork/feature-map.md` (features and glossary) |
| Which folder owns what, and what may import what | `groundwork/architecture.md` |
| What is banned, why, and what to do instead | `groundwork/rules.md` |
| What proves a feature works | `groundwork/verification.md` |
| Your job | `groundwork/tasks/T-xxx.md` (one task, by ID) |

Read only what your task points to. Do not load everything.

## The one command
`python pipeline/run/verify.py`

Work is done only when this passes. Run it before you say you are finished.

## Hard rules
1. **No task, no work.** Every change belongs to a task ID. If you have none, ask.
2. **Only touch the files your task lists under "May touch".**
3. **Never edit `groundwork/`** except to add a question in `groundwork/questions/` (and, for the verifier, evidence in `groundwork/evidence/`). The plan changes only on the `main` branch, with the user.
4. **Never decide.** If something is unclear, missing or contradictory, write `groundwork/questions/Q-xxx.md` (what is unclear, the options you see, what you are blocked on) and stop.
5. **Never weaken a check.** No disabled lint rules, skipped or loosened tests, edited baseline, or comments that excuse a problem.
6. **When a lint error appears, do what its "Do this instead" says.**
7. **Use the glossary names.** One name per thing.

## Branches
- `main`: planning only, with the user.
- `gw/LN-x`: one branch and one worktree per lane. Merged only after the user approves the evidence.
