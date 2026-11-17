"""Gate B check: NB1 notebook structure, execution, errors, secrets, Colab first cell."""

import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
nb = json.loads(
    (ROOT / "pipeline/analysis/notebooks/NB1_lines_fleet.ipynb").read_text(
        encoding="utf-8"
    )
)
cells = nb["cells"]
print(
    "cells",
    len(cells),
    "nbformat",
    nb.get("nbformat"),
    nb.get("metadata", {}).get("kernelspec"),
)
types = [c["cell_type"] for c in cells]
print("markdown", types.count("markdown"), "code", types.count("code"))
# alternation: longest run of consecutive code cells
run = best = 0
for t in types:
    run = run + 1 if t == "code" else 0
    best = max(best, run)
print("longest run of consecutive code cells", best)
seq = "".join("M" if t == "markdown" else "C" for t in types)
print("sequence", seq)
noexec, noout, errs, stderr_cells = [], [], [], []
counts = []
for i, c in enumerate(cells):
    if c["cell_type"] != "code":
        continue
    counts.append(c.get("execution_count"))
    if c.get("execution_count") is None:
        noexec.append(i)
    outs = c.get("outputs", [])
    if not outs:
        noout.append(i)
    for o in outs:
        if o.get("output_type") == "error":
            errs.append((i, o.get("ename"), o.get("evalue")))
        if o.get("output_type") == "stream" and o.get("name") == "stderr":
            stderr_cells.append((i, "".join(o.get("text", ""))[:200]))
print("execution counts", counts)
print("monotonic", all(b > a for a, b in zip(counts, counts[1:]) if a and b))
print("not executed", noexec)
print("no output", noout)
print("errors", errs)
print("stderr", stderr_cells)
full = json.dumps(nb)
pats = {
    "windows_user_path": r"C:\\\\Users|C:/Users|Users\\\\User|/Users/User",
    "desktop": r"Desktop",
    "api_key_like": r"(api[_-]?key|apikey|token|secret|password)\s*[=:]",
    "long_hex_or_b64": r"['\"][A-Za-z0-9_\-]{32,}['\"]",
    "email": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}",
}
for k, p in pats.items():
    hits = sorted(set(m.group(0)[:80] for m in re.finditer(p, full, re.I)))
    print(k, len(hits), hits[:8])
first_code = next(c for c in cells if c["cell_type"] == "code")
print("=== first code cell ===")
print("".join(first_code["source"]))
print("=== first code output ===")
for o in first_code.get("outputs", []):
    print(
        "".join(o.get("text", ""))
        if "text" in o
        else o.get("data", {}).get("text/plain", "")
    )
