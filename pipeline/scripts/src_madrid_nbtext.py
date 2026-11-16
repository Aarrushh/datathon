"""src-madrid: dump code cells and text outputs of a notebook to a text file (read-only on the notebook).

    pipeline/.venv/Scripts/python.exe -I pipeline/scripts/src_madrid_nbtext.py NOTEBOOK.ipynb OUT.txt
"""
import json
import sys


def main():
    nb_path, out_path = sys.argv[1], sys.argv[2]
    with open(nb_path, encoding="utf-8") as f:
        nb = json.load(f)
    out = []
    for i, c in enumerate(nb.get("cells", [])):
        src = "".join(c.get("source", []))
        out.append("\n##### CELL %d [%s]\n%s" % (i, c.get("cell_type"), src))
        for o in c.get("outputs", []) or []:
            if "text" in o:
                out.append("--- out(stream):\n" + "".join(o["text"])[:4000])
            elif "data" in o and "text/plain" in o["data"]:
                out.append("--- out(plain):\n" + "".join(o["data"]["text/plain"])[:4000])
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("cells:", len(nb.get("cells", [])), "written:", out_path)


if __name__ == "__main__":
    main()
