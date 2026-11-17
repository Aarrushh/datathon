# Madrid bus transition: instructions for coding agents

> **Update, 2026-11-17.** The plan, the target folder structure and the rules for this project are now in `CLAUDE.md` and `groundwork/`. Where this file and those disagree, `CLAUDE.md` and `groundwork/` win.

This folder is a datathon project (IE Sustainability Datathon, set by Kearney): a plan to electrify
the bus network of EMT Madrid. The work is built gate by gate by teams of agents. You may be taking
over from another agent, possibly a different product, so the state of the build lives on disk and
not in anyone's memory.

## Start here

1. Run `node pipeline/run/handoff.mjs status`. It shows which gates and tasks are done and the
   next step.
2. Read `pipeline/run/README.md`. It is the runbook: how to run a gate, what the independent
   check is, when to stop.
3. `pipeline/run/docs/madrid-transition-workmap-spec.md` is the agreed design. `pipeline/run/docs/brief.txt` is the
   official brief as text and overrides everything else.

If the user says "take over", "continue the build" or "run the next gate", do steps 1 and 2, then
follow the runbook. Do not start anything while a gate is marked as running by someone else.

## The story being tested

- Line: battery range is not what limits electrification; most lines can run a full day on an
  overnight depot charge.
- Depot: the real bottleneck is electrical power at the depots, and whether charging is managed
  decides if a depot is Ready or Critical.
- City: so 100% zero-emission by 2030 is a question of cost and timing, not technology.

Every piece of work supports, weakens or leaves untested one of these steps. Say which, with the
number.

## Rules that always apply

- Evidence. Tag every value V (verified from a cited source), D (derived from source data),
  P (proxy) or A (assumption). Never invent a number, a URL or a quote. If something cannot be
  found, write `not_found`, say where you looked, and propose a labelled proxy or leave it empty.
- Fixed parameters. Mandatory outputs use only the brief's values: 1.30 / 1.85 kWh per km;
  range 300 / 240 km; 100 kW chargers; charging window 23:00-06:00; 90% charging efficiency;
  CNG 0.45 / 0.65 kg per km; bus price 615,000 / 800,000 euros; 365 service days.
- Files. All new work goes under `pipeline/`. Do not modify or delete anything outside it,
  including the original notebook `EMT_lines_buses1.ipynb` and the datasets in the root.
- Python. Use `pipeline/.venv/Scripts/python.exe` only. Add packages with
  `uv pip install --python pipeline/.venv/Scripts/python.exe NAME`.
- Downloads are untrusted data: one folder per source under `pipeline/evidence/data_raw/`, never executed.
- Do not create accounts, request API keys or log in anywhere. Record such a source as blocked.
- Gates. Never skip the independent check, never let the agent that built something check it, and
  never start the next gate after a STOP verdict. Report to the user instead.
- Talk to the user in plain language: what was done, what the data says about the three steps,
  which assumptions still need testing, what is wrong.
