"""Gate C: NB2a and NB2b execution status and presence of required printed content."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline.checks.check import check, finish, need

import re, sys
from pathlib import Path
import nbformat

P = Path(__file__).resolve().parents[2]
# Decision D-031: NB2 is two notebooks. The counts are printed per notebook; the printed content is
# searched over both, in the order they run.
NAMES = ["NB2a_depots.ipynb", "NB2b_roadmap.ipynb"]
code, cells = [], []
for name in NAMES:
    nb = nbformat.read(need(P / "analysis/notebooks" / name), as_version=4)
    nb_code = [c for c in nb.cells if c.cell_type == "code"]
    md = [c for c in nb.cells if c.cell_type == "markdown"]
    err = [
        i
        for i, c in enumerate(nb_code)
        if any(o.get("output_type") == "error" for o in c.get("outputs", []))
    ]
    stderr = [
        i
        for i, c in enumerate(nb_code)
        if any(o.get("name") == "stderr" for o in c.get("outputs", []))
    ]
    unexec = [
        i
        for i, c in enumerate(nb_code)
        if c.get("execution_count") is None and c.source.strip()
    ]
    counts = [
        c.get("execution_count")
        for c in nb_code
        if c.get("execution_count") is not None
    ]
    print(name)
    print("cells", len(nb.cells), "code", len(nb_code), "md", len(md))
    print("error cells", err, "stderr cells", stderr, "unexecuted", unexec)
    print("exec counts sequential", counts == list(range(1, len(counts) + 1)))
    check(f"{name} has code cells", len(nb_code) > 0, f"{len(nb_code)} code cell(s)")
    check(f"{name} has no error cell", not err, f"error cells {err}")
    check(f"{name} has no code cell that was not executed", not unexec, f"{unexec}")
    check(
        f"{name} was executed from top to bottom in one run",
        counts == list(range(1, len(counts) + 1)),
        f"{len(counts)} execution count(s)",
    )
    code += nb_code
    cells += nb.cells


def outtext(c):
    t = []
    for o in c.get("outputs", []):
        if "text" in o:
            t.append(o["text"])
        elif "data" in o and "text/plain" in o["data"]:
            t.append(o["data"]["text/plain"])
    return "\n".join(t)


alltxt = "\n".join(outtext(c) for c in code)
allsrc = "\n".join(c.source for c in cells)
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
failing = [
    line.strip()[:120] for line in alltxt.splitlines() if re.search(r"\bFAIL\b", line)
]
check(
    "no printed line of the two notebooks reports a failed check",
    not failing,
    f"{len(failing)} line(s) with FAIL" + (f": {failing[:3]}" if failing else ""),
)
for wanted in ["File_2", "File_3", "File_4"]:
    check(
        f"the notebooks name {wanted} in a printed line or a cell",
        wanted in alltxt or wanted in allsrc,
        f"outputs {alltxt.count(wanted)}, source {allsrc.count(wanted)}",
    )
finish()
