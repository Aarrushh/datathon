#!/usr/bin/env node
// Codex handoff for the Madrid gated build. The state of the build lives on disk, so either
// Claude or Codex can run the next gate.
//
//   node pipeline/run/handoff.mjs status                 what is done on disk, what comes next
//   node pipeline/run/handoff.mjs run <A|B|C|D|next>     run one gate with Codex agents
//        --dry-run            print the commands, start nothing
//        --force              run even if the gate has a GO verdict or the previous gate has none
//        --takeover           ignore a lock left by a runner that stopped mid-gate
//        --sandbox <mode>     read-only | workspace-write (default) | danger-full-access
//        --codex <path>       path to the codex executable
//   node pipeline/run/handoff.mjs build                  regenerate the task files from the workflow script
//   node pipeline/run/handoff.mjs lock <runner> <gate>   mark a gate as running (used by the Claude side)
//   node pipeline/run/handoff.mjs unlock
//   node pipeline/run/handoff.mjs import-result <file>   save a finished Claude gate's reports and verdict

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(HERE, '..', '..')
const P = (...a) => path.join(ROOT, ...a)
const rel = (p) => path.relative(ROOT, p).split(path.sep).join('/')
const WORKFLOW = P('pipeline', 'run', 'madrid-gated-build.js')
const TASKS = path.join(HERE, 'tasks')
const REPORTS = path.join(HERE, 'reports')
const LOGS = path.join(HERE, 'logs')
const GATES_JSON = path.join(HERE, 'gates.json')
const SCHEMA = path.join(HERE, 'verdict.schema.json')
const GATES_DIR = P('pipeline', 'checks', 'verdicts')
const LOCK = path.join(GATES_DIR, 'RUNNING.json')
const ORDER = ['A', 'B', 'C', 'D']

// What each builder must leave on disk. Used only to show progress and to skip finished tasks.
const OUTPUTS = {
  'src-madrid': ['pipeline/evidence/data_raw/SOURCES.csv', 'pipeline/evidence/tables/data_profile.md', 'pipeline/evidence/tables/reference_day.md', 'pipeline/evidence/tables/electricity_factor.md'],
  'research-depots': ['pipeline/evidence/tables/depots.csv', 'pipeline/evidence/tables/grid_nodes.csv', 'pipeline/evidence/tables/depot_line_evidence.csv', 'pipeline/evidence/tables/las_tablas.md', 'pipeline/evidence/tables/depot_findings.md'],
  'research-fleet': ['pipeline/evidence/tables/emission_factors.csv', 'pipeline/evidence/tables/fleet_published_totals.csv', 'pipeline/evidence/tables/announced_plans.csv', 'pipeline/evidence/tables/articulated_lines.csv', 'pipeline/evidence/tables/ze_lines_2025.csv', 'pipeline/evidence/tables/unit_costs.csv', 'pipeline/evidence/tables/hydrogen_baseline.md', 'pipeline/evidence/tables/fleet_findings.md'],
  'research-peers': ['pipeline/evidence/data_raw/SOURCES_peers.csv', 'pipeline/evidence/tables/peer_feed_notes.md', 'pipeline/evidence/tables/peers.csv', 'pipeline/evidence/tables/peer_lessons.csv', 'pipeline/evidence/tables/peer_findings.md'],
  'nb1-lines': ['pipeline/analysis/notebooks/NB1_lines_fleet.ipynb', 'pipeline/analysis/handoff/lines_core.csv', 'pipeline/analysis/handoff/duties.csv', 'pipeline/analysis/handoff/duty_trips.csv', 'pipeline/analysis/handoff/route_shapes.geojson', 'pipeline/analysis/handoff/fleet_baseline.csv', 'pipeline/analysis/handoff/fleet_history.csv', 'pipeline/analysis/handoff/params.json'],
  'nb2-depots': ['pipeline/analysis/notebooks/NB2a_depots.ipynb', 'pipeline/analysis/handoff/depot_alloc.csv', 'pipeline/analysis/handoff/depots_model.csv', 'pipeline/analysis/handoff/las_tablas_whatif.csv'],
  'nb2-roadmap': ['pipeline/analysis/notebooks/NB2b_roadmap.ipynb', 'pipeline/analysis/files/File_2.csv', 'pipeline/analysis/files/File_3.csv', 'pipeline/analysis/files/File_4.csv', 'pipeline/analysis/handoff/line_year_state.csv'],
  'nb3-benchmark': ['pipeline/analysis/notebooks/NB3_benchmark.ipynb', 'pipeline/analysis/files/File_1.csv', 'pipeline/analysis/handoff/peer_run_helsinki.csv'],
  'nb4-simulation': ['pipeline/analysis/notebooks/NB4_integration_sim.ipynb', 'pipeline/analysis/handoff/sim/duty_battery.csv', 'pipeline/analysis/handoff/sim/depot_hourly_load.csv', 'pipeline/analysis/handoff/sim/duty_timeline.json', 'pipeline/analysis/handoff/sim/sim_summary.csv'],
}

// ---------------------------------------------------------------- small helpers
const exists = (p) => { try { return fs.statSync(p).size > 0 } catch { return false } }
const readJson = (p) => { try { return JSON.parse(fs.readFileSync(p, 'utf8').replace(/^﻿/, '')) } catch { return null } }
const die = (msg, code = 1) => { console.error(msg); process.exit(code) }
const ago = (ms) => {
  const m = Math.round((Date.now() - ms) / 60000)
  return m < 1 ? 'under a minute ago' : m < 90 ? m + ' min ago' : Math.round(m / 60) + ' h ago'
}
function loadGates() {
  const g = readJson(GATES_JSON)
  if (!g) die('No task files yet. Run first: node pipeline/run/handoff.mjs build')
  return g
}

// ---------------------------------------------------------------- build: workflow script -> Codex task files
function loadWorkflow() {
  const src = fs.readFileSync(WORKFLOW, 'utf8')
  const cut = src.indexOf('\nconst G = GATES[gate]')
  if (cut < 0) die('build: could not find the end of the definitions in ' + rel(WORKFLOW))
  const body = src.slice(0, cut).replace('export const meta', 'const meta')
  return new Function('args', body + '\nreturn { COMMON, NB_RULES, CHECK_COMMON, VERDICT, GATES }')({ gate: 'A' })
}
// Structured output needs every property required and no extra properties.
function strict(s) {
  if (s && s.type === 'object') {
    const props = {}
    for (const k of Object.keys(s.properties || {})) props[k] = strict(s.properties[k])
    return { ...s, properties: props, required: Object.keys(props), additionalProperties: false }
  }
  if (s && s.type === 'array') return { ...s, items: strict(s.items) }
  return s
}
// The workflow text was written for Claude Code. Swap the two Claude-specific passages.
function toCodex(text) {
  const shell = '(Windows 11; the Bash tool is Git Bash)'
  const hook = /^7\. Hooks on this machine\..*$/m
  if (!text.includes(shell) || !hook.test(text)) die('build: the workflow text changed; update toCodex() in handoff.mjs')
  return text
    .replace(shell, '(Windows 11; your shell is PowerShell unless you start another one)')
    .replace(hook, '7. Sandbox. You run in a sandbox that can write inside this folder and reach the network. If a command is blocked, do not work around it: say which command and why in your report.')
}
function build() {
  const W = loadWorkflow()
  for (const d of [TASKS, REPORTS, LOGS]) fs.mkdirSync(d, { recursive: true })
  for (const f of fs.readdirSync(TASKS)) if (f.endsWith('.md')) fs.unlinkSync(path.join(TASKS, f))
  const head = (title) =>
    '<!-- Generated by "node pipeline/run/handoff.mjs build" from pipeline/run/madrid-gated-build.js. Edit the workflow, then rebuild. -->\n# ' + title + '\n\n'
  const common = toCodex(W.COMMON)
  const gates = {}
  let n = 0
  const put = (name, text) => { fs.writeFileSync(path.join(TASKS, name), text); n++; return 'tasks/' + name }
  for (const g of ORDER) {
    const G = W.GATES[g]
    const pre = common + (G.notebooks ? W.NB_RULES : '')
    const builders = G.builders.map((b, i) => ({
      label: b.label,
      task: put(g + (i + 1) + '_' + b.label + '.md', head('Gate ' + g + ' (' + G.name + '), builder task: ' + b.label) + pre + b.prompt + '\n'),
      outputs: OUTPUTS[b.label] || [],
    }))
    const reportsNote =
      'BUILDER REPORTS (claims to verify)\nRead ' + builders.map((b) => 'pipeline/run/reports/' + b.label + '.md').join(' , ') +
      " . If a report file is missing, treat that builder's outputs as unverified and inspect them on disk."
    const finish =
      '\n\nFINISHING\nSave the verdict as JSON to pipeline/checks/verdicts/GATE_' + g + '.verdict.json following the schema in pipeline/run/verdict.schema.json ' +
      '(every field present; use an empty list or an empty string where you have nothing). Your final message must be that same JSON object and nothing else.\n'
    const checkBody = common + W.CHECK_COMMON(g) + G.check + '\n\n'
    gates[g] = {
      name: G.name,
      plain: G.plain,
      parallel: !G.sequential,
      builders,
      check: put(g + '_check.md', head('Gate ' + g + ' (' + G.name + '), independent gate check') + checkBody + reportsNote + finish),
      repair: put(
        g + '_repair.md',
        head('Gate ' + g + ' (' + G.name + '), repair pass') + pre +
          'YOUR TASK: label gate-' + g + '-repair. The gate reviewer found blocking problems in the work of this gate. Read pipeline/checks/verdicts/GATE_' + g +
          '.verdict.json . Fix exactly the items listed under "blocking" in the files that own them, nothing else; fix an item under "problems" only if it is trivial and safe. ' +
          'Re-execute any notebook you change and confirm each fix with a printed check. If a problem cannot be fixed without inventing data, do not fix it: say so.\n\n' +
          'Report what you changed, file by file, and anything you could not fix. Save that report to pipeline/run/reports/gate-' + g + '-repair.md as your last action.\n'
      ),
      recheck: put(
        g + '_recheck.md',
        head('Gate ' + g + ' (' + G.name + '), re-check after repair') + checkBody +
          'THIS IS A RE-CHECK after one repair pass. The earlier verdict is saved at pipeline/checks/verdicts/GATE_' + g + '.verdict.prev.json and the repair report at pipeline/run/reports/gate-' + g +
          '-repair.md . Verify each earlier blocking problem is really fixed, check that nothing else broke, and overwrite the brief and the verdict.\n\n' + reportsNote + finish
      ),
    }
  }
  fs.writeFileSync(GATES_JSON, JSON.stringify(gates, null, 2) + '\n')
  fs.writeFileSync(SCHEMA, JSON.stringify(strict(W.VERDICT), null, 2) + '\n')
  console.log('Built ' + n + ' task files in ' + rel(TASKS) + ', plus gates.json and verdict.schema.json.')
}

// ---------------------------------------------------------------- state read from disk
function verdictOf(g) {
  const v = readJson(path.join(GATES_DIR, 'GATE_' + g + '.verdict.json'))
  if (v && typeof v.pass === 'boolean') return { pass: v.pass, source: 'verdict file', v }
  try {
    const md = fs.readFileSync(path.join(GATES_DIR, 'GATE_' + g + '.md'), 'utf8')
    const at = md.search(/verdict/i)
    const m = at >= 0 ? md.slice(at).match(/\b(GO|STOP)\b/) : null
    if (m) return { pass: m[1] === 'GO', source: 'brief text', v: null }
  } catch {}
  return null
}
function builderState(b) {
  const have = b.outputs.filter((o) => exists(P(o))).length
  const report = exists(path.join(REPORTS, b.label + '.md'))
  return { have, total: b.outputs.length, report, done: report || (b.outputs.length > 0 && have === b.outputs.length) }
}
function nextGate() {
  for (const g of ORDER) { const v = verdictOf(g); if (!v || !v.pass) return g }
  return null
}
function newestChange() {
  const skip = new Set(['.venv', 'logs', 'tasks', 'madrid-gated-build.js', 'RUNNING.json', 'gates.json', 'verdict.schema.json', 'handoff.mjs', 'README.md'])
  let newest = 0
  const walk = (dir, depth) => {
    let ents
    try { ents = fs.readdirSync(dir, { withFileTypes: true }) } catch { return }
    for (const e of ents) {
      if (skip.has(e.name)) continue
      const p = path.join(dir, e.name)
      if (e.isDirectory()) { if (depth < 4) walk(p, depth + 1) }
      else { try { const m = fs.statSync(p).mtimeMs; if (m > newest) newest = m } catch {} }
    }
  }
  walk(P('pipeline'), 0)
  return newest
}
function status() {
  const gates = loadGates()
  const lock = readJson(LOCK)
  const newest = newestChange()
  console.log('Madrid gated build: state on disk (' + ROOT + ')')
  console.log(lock
    ? 'Lock: gate ' + lock.gate + ' is marked as running by ' + lock.runner + ' since ' + lock.started + '.'
    : 'Lock: none. No gate is marked as running.')
  console.log('Last file change under pipeline/: ' + (newest ? ago(newest) : 'none yet') + '.\n')
  for (const g of ORDER) {
    const G = gates[g], v = verdictOf(g)
    console.log('Gate ' + g + '  ' + G.name.padEnd(28) + 'verdict: ' + (v ? (v.pass ? 'GO' : 'STOP') + ' (' + v.source + ')' : 'none yet'))
    for (const b of G.builders) {
      const s = builderState(b)
      console.log('  [' + (s.done ? 'x' : ' ') + '] ' + b.label.padEnd(18) + 'outputs ' + s.have + '/' + s.total + '   report ' + (s.report ? 'yes' : 'no'))
    }
    console.log('  [' + (v ? 'x' : ' ') + '] ' + 'independent check'.padEnd(18) + 'brief ' + (exists(path.join(GATES_DIR, 'GATE_' + g + '.md')) ? 'pipeline/checks/verdicts/GATE_' + g + '.md' : 'not written'))
  }
  const g = nextGate()
  console.log('')
  if (lock) {
    console.log('Next: wait for gate ' + lock.gate + ' to finish. If nothing has changed for a long time, the runner has stopped; take over with:')
    console.log('  node pipeline/run/handoff.mjs run ' + lock.gate + ' --takeover')
  } else if (!g) {
    console.log('Next: all four gates have a GO verdict. Layers L0 to L3 are populated; what remains is the HTML, the report and the pitch.')
  } else {
    const v = verdictOf(g)
    if (v && !v.pass) console.log('Gate ' + g + ' has a STOP verdict. Read pipeline/checks/verdicts/GATE_' + g + '.md and decide before running it again.')
    console.log('Next: node pipeline/run/handoff.mjs run ' + g)
  }
}

// ---------------------------------------------------------------- run one gate with Codex agents
function findCodex(opt) {
  const bundled = path.join(os.homedir(), '.codex', '.sandbox-bin', 'codex.exe')
  for (const c of [opt, process.env.CODEX_BIN, bundled]) if (c && fs.existsSync(c)) return c
  return 'codex'
}
function runTask(o, label, taskFile, outFile, withSchema) {
  const args = ['exec', '--skip-git-repo-check', '-C', ROOT, '-s', o.sandbox, '-c', 'sandbox_workspace_write.network_access=true', '-o', outFile]
  if (withSchema) args.push('--output-schema', SCHEMA)
  args.push('-')
  if (o.dry) {
    console.log('  would start ' + label + ':\n    "' + o.codex + '" ' + args.join(' ') + ' < ' + rel(taskFile))
    return Promise.resolve(0)
  }
  const t0 = Date.now()
  console.log('  started   ' + label)
  return new Promise((resolve) => {
    const log = fs.createWriteStream(path.join(LOGS, label + '.log'))
    const child = spawn(o.codex, args, { cwd: ROOT, stdio: ['pipe', 'pipe', 'pipe'] })
    child.stdout.pipe(log, { end: false })
    child.stderr.pipe(log, { end: false })
    child.on('error', (e) => { console.error('  could not start ' + label + ': ' + e.message); log.end(); resolve(1) })
    child.on('close', (code) => {
      log.end()
      const mins = Math.round((Date.now() - t0) / 60000)
      console.log('  finished  ' + label + ' after ' + mins + ' min' + (code === 0 ? '' : ' with exit code ' + code + ' (see ' + rel(path.join(LOGS, label + '.log')) + ')'))
      resolve(code === null ? 1 : code)
    })
    child.stdin.on('error', () => {})
    child.stdin.end(fs.readFileSync(taskFile, 'utf8'))
  })
}
function printVerdict(g, v) {
  console.log('\nGate ' + g + ' verdict: ' + (v.pass ? 'GO' : 'STOP'))
  for (const d of v.did || []) console.log('  did: ' + d)
  if (v.story) {
    console.log('  line step:  ' + v.story.line)
    console.log('  depot step: ' + v.story.depot)
    console.log('  city step:  ' + v.story.city)
  }
  for (const a of v.assumptions || []) console.log('  assumption to test: ' + a.assumption + ' [' + a.status + ']')
  for (const b of v.blocking || []) console.log('  BLOCKING: ' + b)
  console.log('  full brief: pipeline/checks/verdicts/GATE_' + g + '.md')
}
async function run(which, o) {
  const gates = loadGates()
  const g = !which || which === 'next' ? nextGate() : which.toUpperCase()
  if (!g) { console.log('All four gates have a GO verdict. Nothing to run.'); return 0 }
  const G = gates[g]
  if (!G) die('Unknown gate "' + which + '". Use A, B, C, D or next.')
  const i = ORDER.indexOf(g)
  if (i > 0 && !o.force) {
    const prev = verdictOf(ORDER[i - 1])
    if (!prev || !prev.pass) die('Gate ' + ORDER[i - 1] + ' has no GO verdict yet, and gate ' + g + ' builds on it. Run that gate first, or pass --force.')
  }
  const cur = verdictOf(g)
  if (cur && cur.pass && !o.force) { console.log('Gate ' + g + ' already has a GO verdict. Pass --force to run it again.'); return 0 }
  const lock = readJson(LOCK)
  if (lock && !o.takeover && !o.dry) {
    die('Gate ' + lock.gate + ' is marked as running by ' + lock.runner + ' since ' + lock.started + '. Two runners writing the same files would corrupt the work.\n' +
      'If that runner has stopped (check "status" for the last file change), run again with --takeover.')
  }
  o.codex = findCodex(o.codex)
  for (const d of [REPORTS, LOGS, GATES_DIR]) fs.mkdirSync(d, { recursive: true })
  if (!o.dry) fs.writeFileSync(LOCK, JSON.stringify({ gate: g, runner: 'codex', started: new Date().toISOString() }) + '\n')
  try {
    console.log('Gate ' + g + ' (' + G.name + '): ' + G.plain + '.')
    const todo = []
    for (const b of G.builders) {
      if (!o.force && builderState(b).done) console.log('  skipping  ' + b.label + ' (already done on disk)')
      else todo.push(b)
    }
    const one = async (b) => {
      const out = path.join(REPORTS, b.label + '.md')
      const code = await runTask(o, b.label, path.join(HERE, b.task), out, false)
      if (code !== 0 && exists(out)) fs.renameSync(out, path.join(REPORTS, b.label + '.failed.md'))
    }
    if (G.parallel) await Promise.all(todo.map(one))
    else for (const b of todo) await one(b)

    const vfile = path.join(GATES_DIR, 'GATE_' + g + '.verdict.json')
    console.log('Gate ' + g + ': independent check.')
    await runTask(o, 'gate-' + g + '-check', path.join(HERE, G.check), vfile, true)
    if (o.dry) { console.log('  (then, only if the verdict is STOP with blocking problems: one repair pass and a re-check)'); return 0 }
    let v = readJson(vfile)
    if (!v) { console.error('The gate check did not leave a readable verdict. See ' + rel(path.join(LOGS, 'gate-' + g + '-check.log'))); return 3 }
    if (!v.pass && (v.blocking || []).length) {
      console.log('Gate ' + g + ' did not pass. One repair pass on ' + v.blocking.length + ' blocking problem(s), then a re-check.')
      fs.copyFileSync(vfile, path.join(GATES_DIR, 'GATE_' + g + '.verdict.prev.json'))
      await runTask(o, 'gate-' + g + '-repair', path.join(HERE, G.repair), path.join(REPORTS, 'gate-' + g + '-repair.md'), false)
      await runTask(o, 'gate-' + g + '-recheck', path.join(HERE, G.recheck), vfile, true)
      v = readJson(vfile) || v
    }
    printVerdict(g, v)
    return v.pass ? 0 : 2
  } finally {
    if (!o.dry) { try { fs.unlinkSync(LOCK) } catch {} }
  }
}

// ---------------------------------------------------------------- bridge from the Claude side
function importResult(file) {
  const r = readJson(file)
  if (!r || !r.gate) die('import-result: ' + file + ' is not a gate result (expected {gate, verdict, builderReports}).')
  const G = loadGates()[r.gate]
  if (!G) die('import-result: unknown gate ' + r.gate)
  for (const d of [REPORTS, GATES_DIR]) fs.mkdirSync(d, { recursive: true })
  let n = 0
  ;(r.builderReports || []).forEach((t, i) => {
    if (t && G.builders[i]) { fs.writeFileSync(path.join(REPORTS, G.builders[i].label + '.md'), String(t)); n++ }
  })
  if (r.verdict) fs.writeFileSync(path.join(GATES_DIR, 'GATE_' + r.gate + '.verdict.json'), JSON.stringify(r.verdict, null, 2) + '\n')
  console.log('Gate ' + r.gate + ': saved ' + n + ' builder report(s)' + (r.verdict ? ' and the verdict (' + (r.verdict.pass ? 'GO' : 'STOP') + ')' : '') + '.')
}

// ---------------------------------------------------------------- command line
const argv = process.argv.slice(2)
const cmd = argv[0]
const flag = (name) => argv.includes(name)
const value = (name, dflt) => { const i = argv.indexOf(name); return i >= 0 && argv[i + 1] ? argv[i + 1] : dflt }

if (cmd === 'build') build()
else if (cmd === 'status') status()
else if (cmd === 'run') {
  const which = argv[1] && !argv[1].startsWith('--') ? argv[1] : 'next'
  const code = await run(which, {
    dry: flag('--dry-run'), force: flag('--force'), takeover: flag('--takeover'),
    sandbox: value('--sandbox', 'workspace-write'), codex: value('--codex', null),
  })
  process.exit(code)
} else if (cmd === 'lock') {
  if (!argv[1] || !argv[2]) die('usage: handoff.mjs lock <runner> <gate>')
  fs.mkdirSync(GATES_DIR, { recursive: true })
  fs.writeFileSync(LOCK, JSON.stringify({ gate: argv[2].toUpperCase(), runner: argv[1], started: new Date().toISOString() }) + '\n')
  console.log('Marked gate ' + argv[2].toUpperCase() + ' as running by ' + argv[1] + '.')
} else if (cmd === 'unlock') {
  try { fs.unlinkSync(LOCK); console.log('Lock removed.') } catch { console.log('There was no lock.') }
} else if (cmd === 'import-result') {
  if (!argv[1]) die('usage: handoff.mjs import-result <json file>')
  importResult(argv[1])
} else {
  console.log('usage: node pipeline/run/handoff.mjs <status | run <A|B|C|D|next> [--dry-run] [--force] [--takeover] | build>')
}
