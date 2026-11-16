"""research-fleet: print context windows around a regex in a text file (whitespace flattened).

Usage: python -I rf_ctx.py TEXT_FILE REGEX [before] [after] [max_hits]
Read-only helper for reading extracted PDF/HTML text. Nothing is executed from the file.
"""
import io
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
path, pat = sys.argv[1], sys.argv[2]
before = int(sys.argv[3]) if len(sys.argv) > 3 else 200
after = int(sys.argv[4]) if len(sys.argv) > 4 else 300
max_hits = int(sys.argv[5]) if len(sys.argv) > 5 else 12
flat = re.sub(r"\s+", " ", open(path, encoding="utf-8", errors="replace").read())
last_end = -1
n = 0
for m in re.finditer(pat, flat, flags=re.I):
    if m.start() < last_end:
        continue
    s, e = max(0, m.start() - before), min(len(flat), m.end() + after)
    print("...", flat[s:e], "...\n")
    last_end = e
    n += 1
    if n >= max_hits:
        break
print("hits shown:", n)
