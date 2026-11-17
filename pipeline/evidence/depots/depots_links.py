"""List the links found in a downloaded HTML file (read as text only, nothing is executed).

Usage:
    python -I depots_links.py FILE.html [FILTER_SUBSTRING ...]

Prints each distinct href / action / src value, with the visible link text when there is one.
If filter substrings are given, only links containing at least one of them are printed.
"""

import sys
from html.parser import HTMLParser


class Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found = []
        self.open_a = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for key in ("href", "action", "src"):
            if a.get(key):
                self.found.append([a[key], ""])
                if tag == "a" and key == "href":
                    self.open_a = self.found[-1]

    def handle_data(self, data):
        if self.open_a is not None:
            self.open_a[1] += data.strip() + " "

    def handle_endtag(self, tag):
        if tag == "a":
            self.open_a = None


def main():
    path, filters = sys.argv[1], [f.lower() for f in sys.argv[2:]]
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    with open(path, encoding="utf-8", errors="replace") as f:
        p = Links()
        p.feed(f.read())
    seen = set()
    for url, text in p.found:
        if url in seen:
            continue
        seen.add(url)
        if filters and not any(f in url.lower() or f in text.lower() for f in filters):
            continue
        print(url, "|", " ".join(text.split())[:100])


if __name__ == "__main__":
    main()
