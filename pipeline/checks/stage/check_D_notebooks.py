"""Gate D: check NB3 and NB4 executed cleanly; scan outputs for FAIL / SKIPPED."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import json, re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def reports_failure(line: str) -> bool:
    """True when the line reports a failed or skipped check.

    A line that says there are none ("No FAIL rows.", "FAIL: 0 | SKIPPED: 0") is not one.
    """
    if not re.search(r"\bFAIL\b|SKIPPED", line):
        return False
    if re.match(r"\s*No (FAIL|SKIPPED)\b", line):
        return False
    counts = re.findall(r"\b(?:FAIL|SKIPPED)\s*[:=]\s*(\d+)", line)
    rest = re.sub(r"\b(?:FAIL|SKIPPED)\s*[:=]\s*\d+", "", line)
    if counts and not re.search(r"\bFAIL\b|SKIPPED", rest):
        return any(int(n) > 0 for n in counts)
    return True


for nb in ["NB3_benchmark.ipynb", "NB4_integration_sim.ipynb"]:
    d = json.loads(
        need(ROOT / "analysis" / "notebooks" / nb).read_text(encoding="utf-8")
    )
    cells = d["cells"]
    code = [c for c in cells if c["cell_type"] == "code"]
    counts = [c.get("execution_count") for c in code]
    err = sum(
        1 for c in code for o in c.get("outputs", []) if o.get("output_type") == "error"
    )
    stderr = [
        o
        for c in code
        for o in c.get("outputs", [])
        if o.get("output_type") == "stream" and o.get("name") == "stderr"
    ]
    text = ""
    for c in code:
        for o in c.get("outputs", []):
            if "text" in o:
                text += "".join(o["text"])
            elif "data" in o and "text/plain" in o["data"]:
                text += "".join(o["data"]["text/plain"])
    fails = [l for l in text.splitlines() if reports_failure(l)]
    passes = len(re.findall(r"\bPASS\b", text))
    seq = counts == list(range(1, len(code) + 1))
    print(
        f"{nb}: cells={len(cells)} code={len(code)} seq_exec={seq} none_exec={counts.count(None)} errors={err} stderr={len(stderr)} PASS_tokens={passes} FAIL/SKIPPED lines={len(fails)}"
    )
    for l in fails[:20]:
        print("   ", l[:200])
    for s in stderr[:3]:
        print("   stderr:", "".join(s["text"])[:200])
    check(f"{nb} has code cells", len(code) > 0, f"{len(code)} code cell(s)")
    check(f"{nb} has no error cell", err == 0, f"{err} error output(s)")
    check(
        f"{nb} was executed from top to bottom in one run",
        seq,
        f"{counts.count(None)} cell(s) not executed",
    )
    check(
        f"{nb} prints no failed or skipped check",
        not fails,
        f"{passes} PASS, {len(fails)} FAIL or SKIPPED line(s)",
    )

m = pd.read_csv(need(ROOT / "analysis/handoff/sim/m19_checks.csv"))
print("m19_checks cols:", list(m.columns), "rows", len(m))
col = [c for c in m.columns if c.lower() in ("result", "status", "outcome")]
if col:
    print(m[col[0]].value_counts().to_dict())
check("the table of cross-checks has a result column", bool(col), list(m.columns))
if col:
    not_pass = m[m[col[0]].astype(str).str.upper() != "PASS"]
    check(
        "every cross-check NB4 saved passes",
        len(m) > 0 and len(not_pass) == 0,
        f"{len(m) - len(not_pass)} of {len(m)} pass",
    )
finish()
