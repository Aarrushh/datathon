"""Search a saved local text or HTML file for a pattern and print matches with context.
Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/scripts/peers_local_grep.py FILE PATTERN [CONTEXT] [MAX]

The file is read as data only. Whitespace is collapsed first, so a quote can be
checked even when the source broke it across lines.
"""
import re
import sys


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    path, pat = sys.argv[1], sys.argv[2]
    ctx = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    mx = int(sys.argv[4]) if len(sys.argv) > 4 else 20
    with open(path, encoding="utf-8", errors="replace") as f:
        text = re.sub(r"\s+", " ", f.read())
    n = 0
    last = -10**9
    for m in re.finditer(pat, text, flags=re.I):
        if m.start() - last < ctx:
            continue
        last = m.start()
        a, b = max(0, m.start() - ctx), min(len(text), m.end() + ctx)
        print("...", text[a:b], "...")
        print("-----")
        n += 1
        if n >= mx:
            break
    print("matches shown:", n, "| file chars:", len(text))


if __name__ == "__main__":
    main()
