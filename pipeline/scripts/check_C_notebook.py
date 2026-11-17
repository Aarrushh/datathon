"""Gate C: NB2 execution status and presence of required printed content."""

import re, sys
from pathlib import Path
import nbformat

P = Path(__file__).resolve().parents[1]
nb = nbformat.read(P / "analysis/notebooks/NB2_depots_roadmap.ipynb", as_version=4)
code = [c for c in nb.cells if c.cell_type == "code"]
md = [c for c in nb.cells if c.cell_type == "markdown"]
err = [
    i
    for i, c in enumerate(code)
    if any(o.get("output_type") == "error" for o in c.get("outputs", []))
]
stderr = [
    i
    for i, c in enumerate(code)
    if any(o.get("name") == "stderr" for o in c.get("outputs", []))
]
unexec = [
    i
    for i, c in enumerate(code)
    if c.get("execution_count") is None and c.source.strip()
]
counts = [
    c.get("execution_count") for c in code if c.get("execution_count") is not None
]
print("cells", len(nb.cells), "code", len(code), "md", len(md))
print("error cells", err, "stderr cells", stderr, "unexecuted", unexec)
print("exec counts sequential", counts == list(range(1, len(counts) + 1)))


def outtext(c):
    t = []
    for o in c.get("outputs", []):
        if "text" in o:
            t.append(o["text"])
        elif "data" in o and "text/plain" in o["data"]:
            t.append(o["data"]["text/plain"])
    return "\n".join(t)


alltxt = "\n".join(outtext(c) for c in code)
allsrc = "\n".join(c.source for c in nb.cells)
for pat in [
    r"supplementary",
    r"SUPPLEMENTARY",
    r"baseline",
    r"unadjusted",
    r"adjusted",
    r"counterfactual",
    r"Rule 3",
    r"FAIL",
    r"Ready",
    r"File_4",
    r"File_3",
    r"File_2",
    r"Las Tablas",
    r"premium",
    r"2032",
    r"pandas",
]:
    print(
        f"{pat!r}: outputs {len(re.findall(pat, alltxt))}, source {len(re.findall(pat, allsrc))}"
    )
# print lines containing check results
for line in alltxt.splitlines():
    if re.search(
        r"(PASS|FAIL|checks? passed|OK\b|baseline at|unadjusted|S0 pace|2025-12-31|31 Dec)",
        line,
    ):
        print("  >", line[:160])
