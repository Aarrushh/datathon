# Codex handoff: running the gated build without Claude

The build fills the workmap from raw sources (L0) to the four output files and simulation tables
(L3) in four gates. Each gate has builder agents and then one independent reviewer that writes a
plain-language brief and a GO or STOP verdict. Everything a runner needs is on disk, so Claude or
Codex can run the next gate.

| Gate | Builds | Builders | Ends with |
|---|---|---|---|
| A Evidence | Raw Madrid data; research on depots, fleet, plans, costs, factors, peer cities | 4, in parallel | Source registers and evidence tables |
| B Lines | Notebook NB1: km, peak buses, bus size, energy, strategy, CO2 avoided | 1 | The line table and other handoff tables |
| C Depots and roadmap | Notebook NB2: allocation, depot power, readiness, ranking, S0 and S1 | 2, one after the other | `File_2.csv`, `File_3.csv`, `File_4.csv` |
| D Benchmark and integration | Notebooks NB3 and NB4: peer cities, cross-file checks, day simulation | 2, in parallel | `File_1.csv` and simulation tables |

## For you

**See where things stand**

```bash
node pipeline/codex/handoff.mjs status
```

**Option 1: one command.** Runs the next gate with Codex agents: builders, then the independent
check, then one repair pass if the check fails.

```bash
node pipeline/codex/handoff.mjs run next
```

Add `--dry-run` to see what it would start. It uses the Codex engine bundled with the desktop app
(`~/.codex/.sandbox-bin/codex.exe`); pass `--codex <path>` to use another. It runs each agent in
the `workspace-write` sandbox with network access. If the sandbox blocks package installs or
notebook execution, `--sandbox danger-full-access` removes the sandbox for that run; that is your
call, since it lets the agents run any command on this machine.

**Option 2: in the Codex app.** Open this folder as the project and send:

> Read AGENTS.md and pipeline/codex/README.md, then continue the gated build from where it stands.

**Option 3: by hand.** One Codex thread per task file in `pipeline/codex/tasks/`, in the order
`status` shows. Tell each thread: "Do the task in pipeline/codex/tasks/NAME.md".

**If Claude stopped in the middle of a gate.** `status` shows the gate as running, with the time
of the last file change. Once nothing has changed for a while, take over:

```bash
node pipeline/codex/handoff.mjs run A --takeover
```

Finished tasks are skipped; unfinished ones resume from the files already on disk.

**Going back to Claude.** Nothing to do. Claude reads the same verdict files and runs the next
gate from `pipeline/workflow/madrid-gated-build.js`.

**What has been verified.** The command that starts a Codex agent, and the verdict format, were
smoke-tested on this machine. A full gate has not yet been run under Codex.

## For the Codex agent acting as orchestrator

1. Run `node pipeline/codex/handoff.mjs status`. If a gate is marked as running, stop and tell the
   user; do not start work next to another runner. Otherwise note the next gate.
2. Prefer `node pipeline/codex/handoff.mjs run next`. It starts each task as its own Codex agent
   and enforces the order. Run it in the background; a gate takes a long time.
3. If you cannot run that command, do the same by hand, in this order:
   1. Mark the gate: `node pipeline/codex/handoff.mjs lock codex <gate>`.
   2. For each builder task of the gate that `status` shows as not done, give the full text of its
      task file in `pipeline/codex/tasks/` to a sub-agent. Gates A and D may run their builders in
      parallel; gates B and C must run them one after the other. Without sub-agents, do the tasks
      yourself one at a time.
   3. Give `<gate>_check.md` to a fresh agent that built none of this gate. It writes
      `pipeline/gates/GATE_<gate>.md` and `pipeline/gates/GATE_<gate>.verdict.json`.
   4. If the verdict has `pass: false` and a non-empty `blocking` list: copy the verdict to
      `GATE_<gate>.verdict.prev.json`, give `<gate>_repair.md` to an agent, then
      `<gate>_recheck.md` to another fresh agent. One repair pass only.
   5. Remove the mark: `node pipeline/codex/handoff.mjs unlock`.
4. Tell the user what the brief says: what was done, the three steps of the story with their
   numbers, the assumptions to test, the problems, and GO or STOP.
5. On GO, continue with the next gate. On STOP, stop and wait for the user.

## Files here

| File | What it is |
|---|---|
| `handoff.mjs` | The one tool: `status`, `run`, `build`, `lock`, `unlock`, `import-result` |
| `tasks/*.md` | One self-contained prompt per agent, generated from the workflow script |
| `gates.json` | Which tasks belong to which gate, and what each must leave on disk |
| `verdict.schema.json` | The shape of a gate verdict |
| `reports/` | Each builder's final report; a report marks its task as done |
| `logs/` | Output of each Codex agent started by `run` |

The task files are generated. To change a prompt, edit
`pipeline/workflow/madrid-gated-build.js` and run `node pipeline/codex/handoff.mjs build`, so the
Claude and Codex versions never drift apart.
