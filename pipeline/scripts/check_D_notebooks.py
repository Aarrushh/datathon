"""Gate D: check NB3 and NB4 executed cleanly; scan outputs for FAIL / SKIPPED."""

import json, re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
for nb in ["NB3_benchmark.ipynb", "NB4_integration_sim.ipynb"]:
    d = json.loads((ROOT / "analysis" / "notebooks" / nb).read_text(encoding="utf-8"))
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
    fails = [l for l in text.splitlines() if re.search(r"\bFAIL\b|SKIPPED", l)]
    passes = len(re.findall(r"\bPASS\b", text))
    seq = counts == list(range(1, len(code) + 1))
    print(
        f"{nb}: cells={len(cells)} code={len(code)} seq_exec={seq} none_exec={counts.count(None)} errors={err} stderr={len(stderr)} PASS_tokens={passes} FAIL/SKIPPED lines={len(fails)}"
    )
    for l in fails[:20]:
        print("   ", l[:200])
    for s in stderr[:3]:
        print("   stderr:", "".join(s["text"])[:200])

m = pd.read_csv(ROOT / "analysis/handoff/sim/m19_checks.csv")
print("m19_checks cols:", list(m.columns), "rows", len(m))
col = [c for c in m.columns if c.lower() in ("result", "status", "outcome")]
if col:
    print(m[col[0]].value_counts().to_dict())
