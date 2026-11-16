import nbformat, sys
nb = nbformat.read(sys.argv[1], as_version=4)
for i, c in enumerate(nb.cells):
    if c.cell_type != "code": continue
    for o in c.get("outputs", []):
        if o.output_type == "stream": print(f"[{i}:{o.name}]", o.text[:int(sys.argv[2])])
        elif o.output_type == "error": print(f"[{i}:ERROR]", o.ename, o.evalue)
        elif "text/plain" in o.get("data", {}): print(f"[{i}:data]", o["data"]["text/plain"][:300])
