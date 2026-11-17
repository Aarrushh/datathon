"""The single copy of the PDF-to-text and HTML-to-text helpers. Documents are read as data; nothing in them is run."""

from html.parser import HTMLParser

from pypdf import PdfReader

SKIP = {"script", "style", "noscript", "svg", "head"}
BLOCK = {
    "p",
    "div",
    "br",
    "li",
    "tr",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "td",
    "th",
    "article",
    "section",
}


class _TextOnly(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.depth += 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP and self.depth > 0:
            self.depth -= 1
        elif tag in BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.depth == 0:
            self.parts.append(data)


def html_to_text(html):
    """Return the visible text of an HTML page: one line per block, without scripts, styles or the head."""
    parser = _TextOnly()
    parser.feed(html)
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
    return "\n".join(line for line in lines if line)


def pdf_to_text(path):
    """Return the text of the PDF at `path`, each page under a '=== page N ===' marker."""
    out = []
    for number, page in enumerate(PdfReader(path).pages, start=1):
        try:
            out.append("\n=== page %d ===\n%s" % (number, page.extract_text() or ""))
        except Exception as exc:
            out.append("\n=== page %d === (extract error %s)\n" % (number, exc))
    return "".join(out)
