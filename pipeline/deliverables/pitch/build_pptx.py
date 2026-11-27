"""Write the closing-ceremony pitch as a native PowerPoint (F-17, task T-062, decision D-088).

    pipeline/output/Pitch_The_Datathoners.pptx      Deliverable 5; the story page is submitted beside it

The deck follows the story page pipeline/output/Madrid_Simulation.html chapter by chapter (D-078) and
says the D-076 answer. It is native PowerPoint: real text and real shapes, no picture of text and no
video (the reasons D-070 deleted the old slideshow).

Where the words and numbers come from (R-05):
  - the slide text is the story page's own text: the chapters of template.html with every {{placeholder}}
    filled from TEXT, the values build_simulation.py computes for the page;
  - the speaker notes are the spoken lines of pitch_outline.md: the `say` lines of build_deck.py;
  - the map, the depots and the bus are drawn from the pack of values the page draws (the route shapes,
    the depot positions, File 2 and File 3), the grid stages from depot_grid_timeline.csv, and the other
    cities' modelled paths from peer_transition.csv, all as the page builder and build_deck.py read them.
Nothing is retyped. The only arithmetic is layout: positions, sizes, and simplifying the route shapes.

Every slide has the same layout on a 16:9 canvas: a full-bleed dark stage, the card on the left (eyebrow,
headline, one highlighted number, the page's sentences as captions) and the page's source line at the
bottom. Morph moves between slides, with a Fade fallback for a PowerPoint without Morph; shapes keep their
names (`!!name`) across slides so Morph pairs them. The first sentence of a slide comes with the slide;
each further sentence is one click (fade in), with the bars or steps the page shows with it.

The builder stops if a caption does not fit its card at 14 pt, if text boxes overlap or leave the slide,
if the notes of the five minutes are not the spoken lines of pitch_outline.md in order, if they pass
701 words, or if the file passes 25 MB.

Run (after build_simulation.py and build_deck.py):
    pipeline/.venv/Scripts/python.exe pipeline/deliverables/pitch/build_pptx.py
"""

from __future__ import annotations

import html
import itertools
import math
import re
import runpy
from html.parser import HTMLParser
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PAGE_BUILDER = ROOT / "pipeline" / "deliverables" / "page" / "build_simulation.py"
DECK_BUILDER = HERE / "build_deck.py"
TEMPLATE = ROOT / "pipeline" / "deliverables" / "page" / "template.html"
OUT = ROOT / "pipeline" / "output" / "Pitch_The_Datathoners.pptx"
MAX_MB = 25
MAX_WORDS = 701  # 5:00 at 140 words a minute, as build_deck.py counts them
MIN_PT = 14

# ------------------------------------------------------------------ look
W, H = 13.333, 7.5  # inches, 16:9
BG = "141310"
CARD = "1C1B18"
INK = "F2EEE6"
MUTED = "B4AC9E"
FAINT = "8C857A"
GREEN = "3DBE7E"
GAS = "B0703C"
GREY = "9A9384"
RED = "D2553F"
AMBER = "E0A43A"
MAP_LINE = "6E685E"
FAINT_MAP = 0.22  # the map's opacity under bars, ticks and steps (they have no panel of their own)
SANS, SANS_BOLD, MONO = "Segoe UI", "Segoe UI Semibold", "Consolas"
FONT_FILES = {
    SANS: "C:/Windows/Fonts/segoeui.ttf",
    SANS_BOLD: "C:/Windows/Fonts/seguisb.ttf",
    MONO: "C:/Windows/Fonts/consola.ttf",
}
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
LINE_HEIGHT = 1.24  # Segoe UI's line in PowerPoint, as a share of the font size (1.18 measured), with a margin
HEAD_FILL = (
    0.985  # the headline wraps as PowerPoint wraps it (the captions keep a 5 % margin)
)

CARD_X, CARD_Y, CARD_W = 0.55, 0.5, 4.95
CARD_BOTTOM = 6.55
STAGE = (5.95, 0.35, 7.05, 6.35)  # x, y, w, h of the stage right of the card
SRC_Y = 6.9


# ------------------------------------------------------------------ the values: the page's and the pitch's builders
def load_builders():
    """The globals of the page builder (TEXT, pack, fmt) and of the pitch builder (parts, the answers)."""
    sim = runpy.run_path(str(PAGE_BUILDER), run_name="build_pptx")
    deck = runpy.run_path(str(DECK_BUILDER), run_name="build_pptx")
    return sim, deck


# ------------------------------------------------------------------ the page's chapters, read from the template
class Chapters(HTMLParser):
    """Each <article id="ch-N"> of the stage: eyebrow, headline, beats, bars, ticks, steps and source line."""

    KINDS = {"eyebrow", "beat", "src"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.ch, self.cur, self.item, self.list_kind, self.part = (
            {},
            None,
            None,
            None,
            None,
            "label",
        )

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "article" and (a.get("id") or "").startswith("ch-"):
            self.ch = dict(
                id=a["id"],
                eyebrow="",
                head="",
                beats=[],
                bars=[],
                ticks=[],
                steps=[],
                src="",
            )
            self.out[a["id"]] = self.ch
            return
        if self.ch is None:
            return
        cls = (a.get("class") or "").split()
        if tag == "p" and self.KINDS & set(cls):
            self.cur = {"kind": (self.KINDS & set(cls)).pop(), "text": ""}
        elif tag in ("h1", "h2"):
            self.cur = {"kind": "head", "text": ""}
        elif tag in ("ul", "ol"):
            self.list_kind = (
                "bars" if "bars" in cls else "ticks" if "ticks" in cls else "steps"
            )
            self.list_cls = cls
        elif tag == "li" and self.list_kind:
            self.item = {
                "cls": cls + self.list_cls,
                "b": int(a.get("data-b", 0)),
                "u": int(a["data-u"]) if a.get("data-u") else None,
                "style": a.get("style", ""),
                "label": "",
                "value": "",
                "text": "",
                "key": None,
            }
            self.part = "label"
        elif self.item is not None and tag == "b":
            self.part = "value"
        elif self.item is not None and tag == "em":
            k = re.search(r"--k:([^;]+)", a.get("style", ""))
            self.item["key"] = k.group(1).strip() if k else None

    def handle_endtag(self, tag):
        if self.ch is None:
            return
        if tag == "article":
            self.ch = None
        elif self.cur and tag in ("p", "h1", "h2"):
            t = re.sub(r"\s+", " ", self.cur["text"]).strip()
            if self.cur["kind"] == "beat":
                self.ch["beats"].append(t)
            else:
                self.ch[self.cur["kind"]] = t
            self.cur = None
        elif tag == "li" and self.item is not None:
            for k in ("label", "value", "text"):
                self.item[k] = re.sub(r"\s+", " ", self.item[k]).strip()
            self.ch[self.list_kind].append(self.item)
            self.item = None
        elif tag in ("ul", "ol"):
            self.list_kind = None

    def handle_data(self, data):
        if self.cur is not None:
            self.cur["text"] += data
        elif self.item is not None:
            self.item["text"] += data
            self.item[self.part] += data


def chapters(text_values):
    """The story page's chapters with the page's own values in place of each {{placeholder}}."""
    page = TEMPLATE.read_text(encoding="utf-8")
    missing = sorted(set(re.findall(r"\{\{(\w+)\}\}", page)) - set(text_values))
    if missing:
        raise SystemExit(f"template placeholders with no value: {missing}")
    page = re.sub(
        r"\{\{(\w+)\}\}", lambda m: html.escape(text_values[m.group(1)]), page
    )
    parser = Chapters()
    parser.feed(page)
    return parser.out


def style_var(item, name):
    m = re.search(rf"--{name}:\s*([\d.]+)%", item["style"])
    return float(m.group(1)) / 100 if m else None


# ------------------------------------------------------------------ measuring text (layout only)
try:
    from PIL import ImageFont

    _FONTS = {}

    def text_width_pt(t, font, size):
        key = (font, size)
        if key not in _FONTS:
            _FONTS[key] = ImageFont.truetype(FONT_FILES[font], size * 4)
        return _FONTS[key].getlength(t) / 4

    text_width_pt("x", SANS, 14)
except (ImportError, OSError):  # no font files: a safe estimate per character

    def text_width_pt(t, font, size):
        return len(t) * size * (0.62 if font == MONO else 0.58)


def tidy(t, font=SANS):
    """Keep a number with its % (a no-break space) and a hyphenated word on one line (a no-break hyphen;
    Consolas has none, so not in mono)."""
    t = re.sub(r" %", " %", t)
    return t if font == MONO else re.sub(r"(?<=[a-z])-(?=[a-z0-9])", "‑", t)


def wrap_lines(t, font, size, width_in, fill=0.95):
    """The lines a text wraps to in a box `width_in` wide, as PowerPoint wraps at spaces (with a margin)."""
    limit = width_in * 72 * fill
    lines, line = [], ""
    for word in tidy(t, font).split(" "):
        if not word:
            continue
        trial = f"{line} {word}".strip()
        if line and text_width_pt(trial, font, size) > limit:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + ([line] if line else [])


def text_height_in(t, font, size, width_in, fill=0.95):
    return len(wrap_lines(t, font, size, width_in, fill)) * size * LINE_HEIGHT / 72


def split_beat(t, size, width_in, max_lines=4):
    """A long caption as pieces of at most `max_lines` lines, cut only between sentences, then at a
    semicolon, a colon or a comma; the pieces joined with spaces are the caption, word for word."""
    lines = len(wrap_lines(t, SANS, size, width_in))
    if lines <= max_lines:
        return [t]
    for cut in (r"(?<=[.!?]) (?=[A-Z0-9])", r"(?<=;) ", r"(?<=:) ", r"(?<=,) "):
        if cut == r"(?<=,) " and lines <= max_lines + 1:
            return [t]  # a clause is not cut at a comma for one line
        parts = re.split(cut, t)
        if len(parts) < 2:
            continue
        pieces, cur = [], ""
        for part in parts:
            trial = f"{cur} {part}".strip()
            if cur and len(wrap_lines(trial, SANS, size, width_in)) > max_lines:
                pieces.append(cur)
                cur = part
            else:
                cur = trial
        pieces.append(cur)
        if len(pieces) > 1:
            return [q for p in pieces for q in split_beat(p, size, width_in, max_lines)]
    return [t]


# ------------------------------------------------------------------ shapes
def rgb(hex_):
    return RGBColor.from_string(hex_)


def set_alpha(parent, alpha):
    """Give the solid colours under an XML element an alpha (0-1)."""
    for clr in parent.iter(qn("a:srgbClr")):
        for old in clr.findall(qn("a:alpha")):
            clr.remove(old)
        clr.append(
            parse_xml(f'<a:alpha xmlns:a="{NS_A}" val="{int(alpha * 100000)}"/>')
        )


def box(
    slide,
    name,
    x,
    y,
    w,
    h,
    fill=None,
    line=None,
    line_w=0.75,
    shape=MSO_SHAPE.RECTANGLE,
    alpha=None,
    dash=None,
):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.name = name
    if fill:
        sp.fill.solid()
        sp.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            set_alpha(sp.fill._xPr.find(qn("a:solidFill")), alpha)
    else:
        sp.fill.background()
    if line:
        sp.line.color.rgb = rgb(line)
        sp.line.width = Pt(line_w)
        if dash:
            sp.line.dash_style = dash
    else:
        sp.line.fill.background()
    sp.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        sp.adjustments[0] = min(0.5, 0.08 / max(min(w, h), 0.01))
    return sp


def add_text(
    slide,
    name,
    x,
    y,
    w,
    h,
    runs,
    size=16,
    font=SANS,
    color=INK,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
):
    """A text box; `runs` is a string or a list of (text, font, size, colour) runs on one paragraph."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    for t, f, s, c in [(runs, font, size, color)] if isinstance(runs, str) else runs:
        if s < MIN_PT:
            raise SystemExit(f"text under {MIN_PT} pt: {name}")
        r = p.add_run()
        r.text = tidy(t, f)
        r.font.name = f
        r.font.size = Pt(s)
        r.font.color.rgb = rgb(c)
    return tb


def add_paras(slide, name, x, y, w, h, paras, size, gap_pt, color=INK):
    """One text box of paragraphs `gap_pt` apart: PowerPoint lays the lines out, so the gaps are even."""
    tb = add_text(slide, name, x, y, w, h, paras[0], size, color=color)
    for t in paras[1:]:
        p = tb.text_frame.add_paragraph()
        p.space_before = Pt(gap_pt)
        r = p.add_run()
        r.text = tidy(t)
        r.font.name = SANS
        r.font.size = Pt(size)
        r.font.color.rgb = rgb(color)
    return tb


# ------------------------------------------------------------------ the city: the bus routes, drawn as one shape per depot
def simplify(pts, tol):
    """Douglas-Peucker on a flat [x0, y0, x1, y1, ...] list (layout only)."""
    xy = list(zip(pts[0::2], pts[1::2]))
    if len(xy) < 3:
        return xy
    keep = [False] * len(xy)
    keep[0] = keep[-1] = True
    stack = [(0, len(xy) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = xy[a], xy[b]
        dx, dy = bx - ax, by - ay
        norm = math.hypot(dx, dy) or 1.0
        far, far_d = None, tol
        for i in range(a + 1, b):
            px, py = xy[i]
            d = abs(dy * (px - ax) - dx * (py - ay)) / norm
            if d > far_d:
                far, far_d = i, d
        if far is not None:
            keep[far] = True
            stack += [(a, far), (far, b)]
    return [p for p, k in zip(xy, keep) if k]


class City:
    """The route shapes grouped by depot (File 2), and the map's place on the stage: fitted, or zoomed on a point."""

    def __init__(self, pack, tol=40):
        sim = pack["sim"]
        depot_of = {r["line_id"]: r["depot_name"] for r in pack["file2"]}
        self.groups, self.line_shapes = {}, {}
        for lid, line in sim["lines"].items():
            polys = [simplify(sim["shapes"][s], tol) for s in line["sh"]]
            self.line_shapes[lid] = polys
            self.groups.setdefault(depot_of.get(lid, ""), []).extend(polys)
        xs = [x for g in self.groups.values() for poly in g for x, _ in poly]
        ys = [y for g in self.groups.values() for poly in g for _, y in poly]
        self.x0, self.x1, self.y0, self.y1 = min(xs), max(xs), min(ys), max(ys)
        sx, sy, sw, sh = STAGE
        self.fit = min(
            sw / (self.x1 - self.x0), sh / (self.y1 - self.y0)
        )  # inches per metre
        self.ox = sx + (sw - (self.x1 - self.x0) * self.fit) / 2
        self.oy = sy + (sh - (self.y1 - self.y0) * self.fit) / 2

    def place(self, zoom=1.0, focus=None):
        """A function from projected metres to slide inches; `zoom` scales about `focus`, put at the stage centre."""
        k = self.fit * zoom
        if focus is None:
            return lambda x, y: (
                self.ox + (x - self.x0) * k,
                self.oy + (self.y1 - y) * k,
            )
        sx, sy, sw, sh = STAGE
        fx, fy = focus
        return lambda x, y: (sx + sw / 2 + (x - fx) * k, sy + sh / 2 - (y - fy) * k)


def emu(inches):
    """Inches as whole EMU, the unit of a DrawingML path."""
    return int(round(inches * 914400))


def on_slide(polys, margin=0.3):
    """The runs of each polyline that are on the slide (with one point beyond each end), for a zoomed map."""
    out = []
    for p in polys:
        inside = [
            -margin <= x <= W + margin and -margin <= y <= H + margin for x, y in p
        ]
        run = []
        for i, pt in enumerate(p):
            near = (
                inside[i] or (i and inside[i - 1]) or (i + 1 < len(p) and inside[i + 1])
            )
            if near:
                run.append(pt)
            elif run:
                out.append(run)
                run = []
        if run:
            out.append(run)
    return [r for r in out if len(r) >= 2]


def freeform(
    slide, name, polys, at, color, width=0.75, alpha=1.0, dash=None, clip=False
):
    """Open polylines as one custom-geometry shape (its path written directly: python-pptx's builder is slow
    on the city's thousands of points)."""
    polys = [[at(px, py) for px, py in p] for p in polys if len(p) >= 2]
    if clip:
        polys = on_slide(polys)
    if not polys:
        return None
    xs = [x for p in polys for x, _ in p]
    ys = [y for p in polys for _, y in p]
    left, top = min(xs), min(ys)
    w, h = max(max(xs) - left, 0.01), max(max(ys) - top, 0.01)
    sp = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(left), Inches(top), Inches(w), Inches(h)
    )
    sp.name = name
    path = "".join(
        f'<a:moveTo><a:pt x="{emu(p[0][0] - left)}" y="{emu(p[0][1] - top)}"/></a:moveTo>'
        + "".join(
            f'<a:lnTo><a:pt x="{emu(x - left)}" y="{emu(y - top)}"/></a:lnTo>'
            for x, y in p[1:]
        )
        for p in polys
    )
    geom = parse_xml(
        f'<a:custGeom xmlns:a="{NS_A}"><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
        '<a:rect l="0" t="0" r="r" b="b"/>'
        f'<a:pathLst><a:path w="{emu(w)}" h="{emu(h)}" fill="none">{path}</a:path></a:pathLst></a:custGeom>'
    )
    sppr = sp._element.spPr
    sppr.replace(sppr.find(qn("a:prstGeom")), geom)
    sp.fill.background()
    sp.line.color.rgb = rgb(color)
    sp.line.width = Pt(width)
    if dash:
        sp.line.dash_style = dash
    sp.shadow.inherit = False
    if alpha < 1:
        set_alpha(sp.line._ln, alpha)
    return sp


# ------------------------------------------------------------------ the bus
def draw_bus(slide, cx, cy, length, body, prefix="!!bus"):
    """A city bus seen from the side, in native shapes; its parts keep their names so Morph moves it."""
    h = length * 0.27
    x, y = cx - length / 2, cy - h / 2
    box(
        slide,
        f"{prefix}-body",
        x,
        y,
        length,
        h,
        fill=body,
        shape=MSO_SHAPE.ROUNDED_RECTANGLE,
    )
    win_y, win_h, n, gap = y + h * 0.14, h * 0.36, 6, length * 0.02
    win_w = (length * 0.80 - gap * (n - 1)) / n
    for i in range(n):
        box(
            slide,
            f"{prefix}-win{i}",
            x + length * 0.04 + i * (win_w + gap),
            win_y,
            win_w,
            win_h,
            fill="22211E",
            alpha=0.85,
        )
    box(
        slide,
        f"{prefix}-front",
        x + length * 0.88,
        win_y,
        length * 0.09,
        h * 0.62,
        fill="22211E",
        alpha=0.85,
    )
    for i, wx in enumerate((0.2, 0.76)):
        d = h * 0.42
        box(
            slide,
            f"{prefix}-wheel{i}",
            x + length * wx - d / 2,
            y + h - d * 0.55,
            d,
            d,
            fill="0E0D0B",
            line="3A3833",
            line_w=max(0.25, 1.5 * length / 4),
            shape=MSO_SHAPE.OVAL,
        )


# ------------------------------------------------------------------ animation: Morph with a Fade fallback, and click-builds
TRANSITION = (
    '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
    f'xmlns:p="{NS_P}">'
    '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
    '<p:transition xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" spd="slow" p14:dur="1400">'
    '<p159:morph option="byObject"/></p:transition></mc:Choice>'
    '<mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback>'
    "</mc:AlternateContent>"
)


def target(spid):
    """A shape, or (shape, paragraph) for one paragraph of a text box."""
    if isinstance(spid, tuple):
        return f'<p:spTgt spid="{spid[0]}"><p:txEl><p:pRg st="{spid[1]}" end="{spid[1]}"/></p:txEl></p:spTgt>'
    return f'<p:spTgt spid="{spid}"/>'


def add_clicks(slide, groups):
    """Each group of shapes (or paragraphs) fades in on one click, in order."""
    ids = itertools.count(3)
    clicks = []
    for group in groups:
        effects = []
        for j, spid in enumerate(group):
            tgt = target(spid)
            effects.append(
                f'<p:par><p:cTn id="{next(ids)}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" '
                f'nodeType="{"clickEffect" if j == 0 else "withEffect"}">'
                '<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'<p:set><p:cBhvr><p:cTn id="{next(ids)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                f"<p:tgtEl>{tgt}</p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>"
                '</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{next(ids)}" dur="500"/>'
                f"<p:tgtEl>{tgt}</p:tgtEl></p:cBhvr></p:animEffect>"
                "</p:childTnLst></p:cTn></p:par>"
            )
        outer, inner = next(ids), next(ids)
        clicks.append(
            f'<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst>'
            f'<p:par><p:cTn id="{inner}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
            + "".join(effects)
            + "</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>"
        )
    slide._element.append(
        parse_xml(
            f'<p:timing xmlns:p="{NS_P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            + "".join(clicks)
            + "</p:childTnLst></p:cTn>"
            '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
            "</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>"
        )
    )


# ------------------------------------------------------------------ one slide
class Slide:
    """One slide: its shapes, its text boxes for the fit and overlap check, its click groups and its notes."""

    def __init__(self, prs, layout, ch, beats, big, head, eyebrow, captions, extra):
        self.s = prs.slides.add_slide(layout)
        self.ch, self.beats, self.big, self.head, self.eyebrow = (
            ch,
            beats,
            big,
            head,
            eyebrow,
        )
        self.captions, self.extra = captions, extra
        self.texts = []  # (name, x, y, w, h, needed height)
        self.clicks = {}  # caption key -> [shape ids]
        self.order = []  # caption keys in the order they are clicked in
        self.notes = ""
        box(self.s, "!!stage-bg", 0, 0, W, H, fill=BG)

    def text(
        self, name, x, y, w, h, runs, size=16, font=SANS, needed=None, key=None, **kw
    ):
        tb = add_text(self.s, name, x, y, w, h, runs, size, font, **kw)
        plain = runs if isinstance(runs, str) else "".join(r[0] for r in runs)
        self.texts.append(
            (
                name,
                x,
                y,
                w,
                h,
                text_height_in(plain, font, size, w) if needed is None else needed,
            )
        )
        self.click(key, tb)
        return tb

    def click(self, key, shape, para=None):
        if key is not None and shape is not None:
            self.clicks.setdefault(key, []).append(
                shape.shape_id if para is None else (shape.shape_id, para)
            )

    def check(self, number):
        """Every text box on the slide, inside it, holding its text, and clear of every other text box."""
        for name, x, y, w, h, need in self.texts:
            if x < 0 or y < 0 or x + w > W + 1e-6 or y + h > H + 1e-6:
                raise SystemExit(f"slide {number}: {name} runs off the slide")
            if need > h + 0.03:
                raise SystemExit(
                    f"slide {number}: {name} needs {need:.2f} in and has {h:.2f}"
                )
        for a, b in itertools.combinations(self.texts, 2):
            ox = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
            oy = min(a[2] + min(a[4], a[5]), b[2] + min(b[4], b[5])) - max(a[2], b[2])
            if ox > 0.02 and oy > 0.02:
                raise SystemExit(f"slide {number}: {a[0]} overlaps {b[0]}")


def item_shown(item, beats):
    """A bar, tick or step is on a slide if its beats [data-b, data-u] meet the slide's beats."""
    return item["b"] <= max(beats) and (item["u"] is None or item["u"] >= min(beats))


def bars_panel(sl, items, first, x=6.45, w=6.1):
    """The page's bars as on the page: the label, the value in mono, the bar under them (its width from --w).
    No panel behind them: the map under the bars is drawn faint instead (no dark band across it)."""
    items = [dict(it) for it in items]
    for prev, it in zip(items, items[1:]):
        # a bare count under a count with its words ("312 need a midday recharge") takes the same words
        words = re.fullmatch(r"[\d,.]+ ([a-z].*)", prev["value"])
        if words and re.fullmatch(r"[\d,.]+", it["value"]):
            it["value"] = f"{it['value']} {words.group(1)}"
    has_three = any("three" in it["cls"] for it in items)
    vw = (
        max(text_width_pt(it["value"], MONO, 16) for it in items) / 72 / 0.94 + 0.05
    )  # the widest value
    lw = w - vw - 0.2
    rows = []
    for it in items:
        key = "key" in it["cls"]
        size = 15 if key else 16
        lab_h = text_height_in(it["label"], SANS, size, lw - (0.32 if key else 0))
        rows.append((it, key, size, lab_h, lab_h + (0.12 if key else 0.42)))
    total = sum(r[4] for r in rows)
    sx, sy, sw, sh = STAGE
    y = sy + (sh - total) / 2
    for i, (it, key, size, lab_h, row_h) in enumerate(rows):
        k = it["b"] if it["b"] not in (None, first) and it["b"] > first else None
        if (
            key and not has_three
        ):  # the key of a split bar that is not on this slide: a plain row
            sl.text(
                f"bar{i}-label", x, y, lw, lab_h, it["label"], size, color=MUTED, key=k
            )
        elif key:
            colour = GREY if it["key"] == "#9A9384" else GREEN
            sl.click(k, box(sl.s, f"bar{i}-key", x, y + 0.06, 0.2, 0.2, fill=colour))
            sl.text(
                f"bar{i}-label",
                x + 0.32,
                y,
                lw - 0.32,
                lab_h,
                it["label"],
                size,
                color=MUTED,
                key=k,
            )
        else:
            sl.text(f"bar{i}-label", x, y, lw, lab_h, it["label"], size, key=k)
        sl.text(
            f"bar{i}-value",
            x + w - vw,
            y,
            vw,
            0.32,
            it["value"],
            16,
            MONO,
            align=PP_ALIGN.RIGHT,
            needed=text_height_in(it["value"], MONO, 16, vw),
            key=k,
        )
        if not key:
            by = y + lab_h + 0.1
            sl.click(k, box(sl.s, f"bar{i}-track", x, by, w, 0.16, fill="2C2A26"))
            if "three" in it["cls"]:
                a, b = style_var(it, "a"), style_var(it, "b")
                sl.click(k, box(sl.s, f"bar{i}-a", x, by, w * a, 0.16, fill=GREY))
                sl.click(
                    k,
                    box(
                        sl.s, f"bar{i}-b", x + w * a, by, w * (b - a), 0.16, fill=GREEN
                    ),
                )
            elif "two" in it["cls"]:
                f = style_var(it, "w")
                sl.click(
                    k,
                    box(
                        sl.s,
                        f"bar{i}-b",
                        x + w * f,
                        by,
                        w * (1 - f),
                        0.16,
                        fill="CFC5AF",
                    ),
                )
                sl.click(k, box(sl.s, f"bar{i}-a", x, by, w * f, 0.16, fill=GREEN))
            else:
                f = style_var(it, "w")
                colour = (
                    GAS
                    if "gas" in it["cls"]
                    else GREY
                    if "grey" in it["cls"]
                    else GREEN
                )
                sl.click(
                    k,
                    box(
                        sl.s, f"bar{i}-fill", x, by, max(w * f, 0.04), 0.16, fill=colour
                    ),
                )
        y += row_h


def list_panel(sl, items, first, kind, x=6.45, w=6.1, size=18):
    """The page's ticks (a check, a cross or a dot) or steps (numbered), one row each."""
    rows = [(it, text_height_in(it["text"], SANS, size, w - 0.7)) for it in items]
    total = sum(max(h, 0.45) + 0.2 for _, h in rows) - 0.2
    sx, sy, sw, sh = STAGE
    y = sy + (sh - total) / 2
    for i, (it, h) in enumerate(rows):
        k = it["b"] if it["b"] > first else None
        if kind == "steps":
            sl.click(
                k,
                box(
                    sl.s,
                    f"step{i}-dot",
                    x,
                    y,
                    0.42,
                    0.42,
                    fill=GREEN,
                    shape=MSO_SHAPE.OVAL,
                ),
            )
            sl.text(
                f"step{i}-n",
                x,
                y,
                0.42,
                0.42,
                str(i + 1),
                16,
                MONO,
                color=BG,
                align=PP_ALIGN.CENTER,
                anchor=MSO_ANCHOR.MIDDLE,
                needed=0.3,
                key=k,
            )
        else:
            mark, colour = (
                ("✗", RED)
                if "no" in it["cls"]
                else ("•", MUTED)
                if "plain" in it["cls"]
                else ("✓", GREEN)
            )
            sl.text(
                f"tick{i}-mark",
                x + 0.06,
                y - 0.02,
                0.4,
                0.42,
                mark,
                20,
                SANS_BOLD,
                color=colour,
                needed=0.38,
                key=k,
            )
        sl.text(
            f"{kind}{i}-text",
            x + 0.65,
            y + 0.03,
            w - 0.7,
            h + 0.02,
            it["text"],
            size,
            key=k,
        )
        y += max(h, 0.45) + 0.2


# ------------------------------------------------------------------ the deck
class Deck:
    def __init__(self, sim, deck):
        self.T, self.pack, self.fmt = sim["TEXT"], sim["pack"], sim["fmt"]
        self.parts, self.deck = deck["parts"], deck
        self.ch = chapters(self.T)
        self.city = City(self.pack)
        self.city_fine = None  # the same routes in detail, for the zoomed-in bus (made when first needed)
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.layout = self.prs.slide_layouts[6]
        self.slides = []
        self.file3 = self.pack["file3"]
        line = self.pack["sim"]["case"]["line"]
        poly = self.city.line_shapes[line][0]
        self.bus_at = poly[
            len(poly) // 2
        ]  # a point on the route of the bus the page follows
        # the year each depot's buses are all electric on the 2032 path (client_questions.py, via build_deck.py)
        self.depot_year = {
            p: int(v) for (k, p), v in deck["ASKED"].items() if k == "all_electric_year"
        }
        gt = deck["grid_timeline"]
        self.grid_state = {
            (r.depot, int(r.year)): r.grid_state
            for r in gt[gt["scenario"] == 1].itertuples()
        }

    def slide(
        self, ch, beats, big=None, head=None, eyebrow=None, captions=None, extra=False
    ):
        sl = Slide(
            self.prs,
            self.layout,
            self.ch[f"ch-{ch}"],
            beats,
            big,
            head,
            eyebrow,
            captions,
            extra,
        )
        self.slides.append(sl)
        return sl

    # ---------- the card: the same on every slide
    def card(self, sl):
        c = sl.ch
        box(
            sl.s,
            "!!card",
            0.3,
            0.28,
            CARD_W + 0.5,
            6.42,
            fill=CARD,
            alpha=0.92,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        )
        y = CARD_Y
        eyebrow = (sl.eyebrow or c["eyebrow"]).upper()
        eh = text_height_in(eyebrow, SANS_BOLD, 14, CARD_W)
        sl.text("!!eyebrow", CARD_X, y, CARD_W, eh, eyebrow, 14, SANS_BOLD, color=GREEN)
        y += eh + 0.14
        head = sl.head or c["head"]
        hs = 30
        while len(wrap_lines(head, SANS_BOLD, hs, CARD_W, HEAD_FILL)) > 2 and hs > 22:
            hs -= 2
        hh = text_height_in(head, SANS_BOLD, hs, CARD_W, HEAD_FILL)
        sl.text("!!head", CARD_X, y, CARD_W, hh, head, hs, SANS_BOLD, needed=hh)
        y += hh + 0.2
        if sl.big:
            value, label, colour = (*sl.big, GREEN)[:3]
            vw = text_width_pt(value, MONO, 40) / 72 + 0.12
            sl.text(
                "!!big", CARD_X, y, vw, 0.66, value, 40, MONO, color=colour, needed=0.62
            )
            lh = text_height_in(label, SANS, 15, CARD_W - vw - 0.15) if label else 0
            if label:
                sl.text(
                    "!!big-label",
                    CARD_X + vw + 0.15,
                    y + max(0.0, (0.62 - lh) / 2),
                    CARD_W - vw - 0.15,
                    lh,
                    label,
                    15,
                    color=MUTED,
                )
            y += max(0.66, lh) + 0.22
        # the captions: the page's sentences of this slide, one paragraph each in one text box; a sentence
        # longer than 4 lines is split into beats of at most 4 lines (between its sentences or clauses, no
        # word cut). The first beat comes with the slide; each further one is a click.
        caps = (
            sl.captions
            if sl.captions is not None
            else [(c["beats"][b], b) for b in sl.beats]
        )
        room = CARD_BOTTOM - y
        for size in (18, 17, 16, 15, 14):
            beats = []  # (text, click key)
            for i, (t, k) in enumerate(caps):
                for j, piece in enumerate(split_beat(t, size, CARD_W)):
                    beats.append(
                        (piece, None if i == j == 0 else k if j == 0 else (k, j))
                    )
            gap = size * 0.55  # points between paragraphs
            need = (
                sum(text_height_in(t, SANS, size, CARD_W) for t, _ in beats)
                + (len(beats) - 1) * gap / 72
            )
            if need <= room:
                break
        else:
            raise SystemExit(
                f"slide {len(self.slides)}: the captions do not fit the card at {MIN_PT} pt: {caps}"
            )
        tb = add_paras(
            sl.s, "caps", CARD_X, y, CARD_W, need, [t for t, _ in beats], size, gap
        )
        sl.texts.append(("caps", CARD_X, y, CARD_W, need, need))
        for p, (_, key) in enumerate(beats):
            if key is not None:
                sl.click(key, tb, para=p)
                sl.order.append(key)
        if c["src"]:
            self.src_line(sl, c["src"])

    def src_line(self, sl, src):
        """The page's source line: as many of its parts as fit one line at 14 pt."""
        width = W - 2 * CARD_X
        limit = width * 72 * 0.95
        parts = src.split(" · ")
        shown = parts[0]
        for more in parts[1:]:
            if text_width_pt(f"{shown} · {more}", SANS, 14) > limit:
                break
            shown = f"{shown} · {more}"
        if text_width_pt(shown, SANS, 14) > limit:
            words = shown.split()
            while words and text_width_pt(" ".join(words) + " …", SANS, 14) > limit:
                words.pop()
            shown = " ".join(words) + " …"
        box(
            sl.s,
            "!!src-band",
            0,
            SRC_Y - 0.12,
            W,
            H - SRC_Y + 0.12,
            fill=BG,
            alpha=0.85,
        )
        sl.text("!!src", CARD_X, SRC_Y, width, 0.3, shown, 14, color=FAINT)

    # ---------- the stages
    def map(self, sl, zoom=1.0, focus=None, colour_of=None, alpha=0.5):
        """The routes, one shape per depot; zoomed in, the routes are drawn in detail and cut to the slide,
        so they read as streets."""
        at = self.city.place(zoom, focus)
        zoomed = zoom > 1
        if zoomed and self.city_fine is None:
            self.city_fine = City(self.pack, tol=3)
        city = self.city_fine if zoomed else self.city
        for depot in sorted(city.groups):
            colour = colour_of(depot) if colour_of else MAP_LINE
            freeform(
                sl.s,
                f"!!lines-{depot or 'none'}",
                city.groups[depot],
                at,
                colour,
                1.0 if zoomed else 0.75,
                alpha,
                clip=zoomed,
            )
        return at

    def stage_bus(
        self, sl, body, battery=None, spare=False, electric=False, answer=False
    ):
        """The bus close up on its route, as at the start of the page: the city's streets faint behind it.
        With `answer`, the answer stands large under the bus (the answer slide)."""
        self.map(
            sl,
            zoom=4,
            focus=self.bus_at,
            colour_of=(lambda d: GREEN) if electric else None,
            alpha=0.3,
        )
        sx, sy, sw, sh = STAGE
        cx, cy = sx + sw / 2, sy + sh / 2 - (1.35 if answer else 0.3)
        if answer:
            self.answer_text(sl, cy + 1.05)
        if spare:
            draw_bus(sl.s, cx - 1.9, cy + 1.55, 2.6, GREEN, prefix="!!spare")
        draw_bus(sl.s, cx + (0.6 if spare else 0), cy, 4.6, body)
        if battery is not None:
            bx, bw = cx - 2.0 + (0.6 if spare else 0), 4.0
            by = cy - 1.35
            box(
                sl.s,
                "!!batt",
                bx,
                by,
                bw,
                0.3,
                fill="22211E",
                line=INK,
                line_w=1.25,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            )
            box(sl.s, "!!batt-tip", bx + bw, by + 0.08, 0.1, 0.14, fill=INK)
            box(
                sl.s,
                "!!batt-fill",
                bx + 0.05,
                by + 0.05,
                max((bw - 0.1) * battery, 0.02),
                0.2,
                fill=GREEN if battery > 0.2 else RED if battery <= 0.02 else AMBER,
            )

    def answer_text(self, sl, y):
        """The answer as the page's bar writes it, large: the year, then the stop-loss year under it."""
        sx, sy, sw, sh = STAGE
        T = self.T
        sl.text(
            "!!answer-year",
            sx,
            y,
            sw,
            1.5,
            T["credible_year"],
            88,
            MONO,
            color=GREEN,
            align=PP_ALIGN.CENTER,
            needed=1.45,
        )
        sl.text(
            "!!answer-stop",
            sx,
            y + 1.55,
            sw,
            0.62,
            f"stop-loss {T['slow_year']}",
            36,
            MONO,
            color=INK,
            align=PP_ALIGN.CENTER,
            needed=0.6,
        )
        return y + 2.2

    def stage_answer(self, sl):
        """The opening's answer: large on the dimmed city, over the years the page names (the year that
        cannot be delivered, the one that can, and the stop-loss)."""
        self.map(sl, alpha=0.22)
        sx, sy, sw, sh = STAGE
        T = self.T
        y = self.answer_text(sl, sy + 0.55)
        marks = [
            (int(T["s1_full_year"]), GAS, "cannot be delivered", False),
            (int(T["credible_year"]), GREEN, "can be delivered", False),
            (int(T["slow_year"]), AMBER, "stop-loss", True),
        ]
        ya, yb = marks[0][0] - 1, marks[-1][0] + 1
        x0, x1, ly = sx + 0.6, sx + sw - 0.6, y + 1.35
        box(sl.s, "!!answer-axis", x0, ly - 0.01, x1 - x0, 0.03, fill=MUTED)
        for year, colour, words, above in marks:
            x = x0 + (year - ya) / (yb - ya) * (x1 - x0)
            box(
                sl.s,
                f"!!answer-dot-{year}",
                x - 0.13,
                ly - 0.13,
                0.26,
                0.26,
                fill=colour,
                shape=MSO_SHAPE.OVAL,
            )
            label_w = (
                max(text_width_pt(words, SANS, 16), text_width_pt(str(year), MONO, 20))
                / 72
                + 0.2
            )
            top = ly - 0.3 - 0.36 - 0.32 if above else ly + 0.25
            sl.text(
                f"!!answer-y{year}",
                x - label_w / 2,
                top,
                label_w,
                0.36,
                str(year),
                20,
                MONO,
                color=colour,
                align=PP_ALIGN.CENTER,
                needed=0.35,
            )
            sl.text(
                f"!!answer-w{year}",
                x - label_w / 2,
                top + 0.38,
                label_w,
                0.32,
                words,
                16,
                color=MUTED,
                align=PP_ALIGN.CENTER,
                needed=0.28,
            )

    def stage_city(self, sl, bus=True, alpha=0.5):
        at = self.map(sl, alpha=alpha)
        if bus:
            draw_bus(sl.s, *at(*self.bus_at), 0.34, GREY)
        return at

    def stage_depots(self, sl, mode):
        """The depots as circles sized by MW (File 3): the connection, the peak all at once, the peak managed."""
        at = self.map(sl, alpha=0.35)
        k = 1.0 / math.sqrt(
            max(r["peak_mw_unmanaged"] for r in self.file3)
        )  # inches per square root of a MW
        places = {
            r["depot_name"]: at(*self.pack["sim"]["depots"][r["depot_name"]])
            for r in self.file3
        }
        for r in self.file3:
            d = r["depot_name"]
            x, y = places[d]
            conn = r["connection_mw_estimate"]
            value, fill = {
                "connection": (conn, GREY),
                "unmanaged": (r["peak_mw_unmanaged"], GAS),
                "managed": (r["peak_mw_managed"], GREEN),
                "critical": (r["peak_mw_managed"], GREEN),
            }[mode]
            dia, cd = max(k * math.sqrt(value), 0.1), k * math.sqrt(conn)
            if mode == "critical" and r["readiness_status"] == "Critical":
                fill = AMBER  # a depot that falls short: a warning colour, not green
            box(
                sl.s,
                f"!!dep-{d}",
                x - dia / 2,
                y - dia / 2,
                dia,
                dia,
                fill=fill,
                alpha=0.75,
                shape=MSO_SHAPE.OVAL,
            )
            critical = mode == "critical" and r["readiness_status"] == "Critical"
            box(
                sl.s,
                f"!!conn-{d}",
                x - cd / 2,
                y - cd / 2,
                cd,
                cd,
                line=RED if critical else INK,
                line_w=2.25 if critical else 1.25,
                shape=MSO_SHAPE.OVAL,
            )
            label = f"{d}  {self.fmt(value, 1)} MW"
            lw = text_width_pt(label, SANS, 14) / 72 + 0.12
            right = label_right(places, d)
            r_out = max(dia, cd) / 2 + 0.06
            lx = x + r_out if right else x - r_out - lw
            box(
                sl.s,
                f"!!depbg-{d}",
                lx - 0.06,
                y - 0.18,
                lw + 0.06,
                0.34,
                fill=BG,
                alpha=0.8,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            )
            sl.text(
                f"!!deplab-{d}",
                lx,
                y - 0.16,
                lw,
                0.3,
                label,
                14,
                color=RED if critical else INK,
                needed=0.27,
            )

    def stage_plan(self, sl, year):
        """A year on the 2032 path: a depot's lines green from its all-electric year; its grid works in stages."""
        at = self.map(
            sl,
            colour_of=lambda d: (
                GREEN if self.depot_year.get(d, 10**4) <= year else MAP_LINE
            ),
            alpha=0.75,
        )
        places = {
            r["depot_name"]: at(*self.pack["sim"]["depots"][r["depot_name"]])
            for r in self.file3
        }
        for r in self.file3:
            d = r["depot_name"]
            x, y = places[d]
            done = self.depot_year[d] <= year
            box(
                sl.s,
                f"!!dep-{d}",
                x - 0.15,
                y - 0.15,
                0.3,
                0.3,
                fill=GREEN if done else GREY,
                shape=MSO_SHAPE.OVAL,
            )
            ring = {"under_construction": AMBER, "live": GREEN}.get(
                self.grid_state.get((d, year))
            )
            box(
                sl.s,
                f"!!conn-{d}",
                x - 0.26,
                y - 0.26,
                0.52,
                0.52,
                line=ring or BG,
                line_w=2.25,
                shape=MSO_SHAPE.OVAL,
                dash=MSO_LINE.DASH if ring == AMBER else None,
            )
            label = f"{d} {self.depot_year[d]}"
            lw = text_width_pt(label, SANS_BOLD, 14) / 72 + 0.12
            lx = x + 0.32 if label_right(places, d) else x - 0.32 - lw
            box(
                sl.s,
                f"!!depbg-{d}",
                lx - 0.06,
                y - 0.18,
                lw + 0.06,
                0.34,
                fill=BG,
                alpha=0.85,
                shape=MSO_SHAPE.ROUNDED_RECTANGLE,
            )
            sl.text(
                f"!!deplab-{d}",
                lx,
                y - 0.16,
                lw,
                0.3,
                label,
                14,
                SANS_BOLD,
                color=GREEN if done else INK,
                needed=0.27,
            )
        # the key to the rings, in the words of the page's legend
        sx, sy, sw, sh = STAGE
        ky = sy + sh - 0.42
        box(
            sl.s,
            "!!key-bg",
            sx + 0.1,
            ky - 0.12,
            sw - 0.2,
            0.52,
            fill=BG,
            alpha=0.85,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        )
        kx = sx + 0.3
        for n, (colour, dash, words) in enumerate(
            (
                (AMBER, MSO_LINE.DASH, "Outer ring: grid works under construction"),
                (GREEN, None, "Outer ring: grid live"),
            )
        ):
            box(
                sl.s,
                f"!!key{n}-ring",
                kx,
                ky + 0.02,
                0.26,
                0.26,
                line=colour,
                line_w=2.0,
                shape=MSO_SHAPE.OVAL,
                dash=dash,
            )
            kw = text_width_pt(words, SANS, 14) / 72 + 0.12
            sl.text(
                f"!!key{n}", kx + 0.36, ky, kw, 0.3, words, 14, color=MUTED, needed=0.27
            )
            kx += 0.36 + kw + 0.35

    def stage_peer_maps(self, sl):
        """The four other cities' bus networks (the page's peer layer), side by side at one scale."""
        peers = self.pack["peers"]
        names = list(peers)
        sx, sy, sw, sh = STAGE
        cols = 2
        rows = math.ceil(len(names) / cols)
        cw, chh = sw / cols, (sh - 0.1) / rows
        polys = {n: [simplify(line, 60) for line in peers[n]["lines"]] for n in names}
        span = max(
            max(
                max(x for p in ps for x, _ in p) - min(x for p in ps for x, _ in p),
                max(y for p in ps for _, y in p) - min(y for p in ps for _, y in p),
            )
            for ps in polys.values()
        )
        k = (
            min(cw - 0.3, chh - 0.55) / span
        )  # inches per metre, the same for every city
        for i, n in enumerate(names):
            ps = polys[n]
            cx = sx + (i % cols) * cw + cw / 2
            cy = sy + (i // cols) * chh + (chh - 0.4) / 2
            mx = (
                max(x for p in ps for x, _ in p) + min(x for p in ps for x, _ in p)
            ) / 2
            my = (
                max(y for p in ps for _, y in p) + min(y for p in ps for _, y in p)
            ) / 2
            freeform(
                sl.s,
                f"!!peer-{n}",
                ps,
                lambda x, y, cx=cx, cy=cy, mx=mx, my=my: (
                    cx + (x - mx) * k,
                    cy - (y - my) * k,
                ),
                MUTED,
                0.6,
                0.7,
            )
            sl.text(
                f"!!plab-{n}",
                cx - cw / 2 + 0.15,
                sy + (i // cols + 1) * chh - 0.42,
                cw - 0.3,
                0.3,
                n,
                15,
                SANS_BOLD,
                align=PP_ALIGN.CENTER,
            )

    def stage_cities(self, sl):
        """Madrid's path (path_2032_by_year.csv) and each other city's modelled path (peer_transition.csv)."""
        sx, sy, sw, sh = STAGE
        x0, y0, cw, chh = sx + 1.15, sy + 0.75, sw - 3.6, sh - 1.75
        box(
            sl.s,
            "!!panel",
            sx + 0.15,
            sy + 0.2,
            sw - 0.2,
            sh - 0.4,
            fill=CARD,
            alpha=0.7,
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        )
        rows = self.pack.get("peer_path", [])
        years = sorted(
            {r["year"] for r in rows} | {r["year"] for r in self.pack["path32"]}
        )
        ya, yb = min(years), max(years)

        def at(year, share):
            return x0 + (year - ya) / (yb - ya) * cw, y0 + chh - float(
                share
            ) / 100 * chh

        sl.text(
            "!!chart-title",
            sx + 0.45,
            sy + 0.32,
            sw - 0.9,
            0.3,
            "Zero-emission share of the bus fleet, %",
            15,
            SANS_BOLD,
            color=MUTED,
        )
        box(sl.s, "!!axis-x", x0, y0 + chh, cw, 0.02, fill=MUTED)
        box(sl.s, "!!axis-y", x0, y0, 0.02, chh, fill=MUTED)
        for yr in (ya, yb):
            sl.text(
                f"!!axis-{yr}",
                at(yr, 0)[0] - 0.4,
                y0 + chh + 0.08,
                0.8,
                0.3,
                str(yr),
                14,
                MONO,
                color=MUTED,
                align=PP_ALIGN.CENTER,
                needed=0.27,
            )
        for share, ty in (("100", y0 - 0.15), ("0", y0 + chh - 0.28)):
            sl.text(
                f"!!axis-{share}",
                x0 - 0.95,
                ty,
                0.85,
                0.3,
                f"{share} %",
                14,
                MONO,
                color=MUTED,
                align=PP_ALIGN.RIGHT,
                needed=0.27,
            )
        series = [
            (
                "Madrid",
                [(r["year"], r["ze_share_pct"]) for r in self.pack["path32"]],
                GREEN,
                False,
            )
        ]
        palette = [AMBER, "7FA7D9", "C98BD0", "D9C77F"]
        for i, cname in enumerate(dict.fromkeys(r["city"] for r in rows)):
            mine = [r for r in rows if r["city"] == cname]
            modelled = any(r["tag"] == "A" for r in mine)
            series.append(
                (
                    cname,
                    [(r["year"], r["ze_share_pct"]) for r in mine],
                    palette[i % len(palette)],
                    modelled,
                )
            )
        ends = []
        for name, pts, colour, modelled in series:
            pts = sorted(pts)
            if len(pts) >= 2:
                freeform(
                    sl.s,
                    f"!!path-{name}",
                    [pts],
                    at,
                    colour,
                    3.0 if name == "Madrid" else 2.25,
                    dash=MSO_LINE.DASH if modelled else None,
                )
            px, py = at(*pts[-1])
            box(
                sl.s,
                f"!!dot-{name}",
                px - 0.08,
                py - 0.08,
                0.16,
                0.16,
                fill=colour,
                shape=MSO_SHAPE.OVAL,
            )
            ends.append(
                [name, px, py, colour, f"{name}, modelled" if modelled else name]
            )
        last = -1.0
        for name, px, py, colour, label in sorted(
            (e for e in ends if e[1] < x0 + 0.01), key=lambda e: e[2]
        ):
            # one year only (not modelled): its 2025 share, labelled left of the axis
            lw = text_width_pt(label, SANS, 14) / 72 + 0.12
            ly = max(py - 0.15, last + 0.32)
            last = ly
            sl.text(
                f"!!plab-{name}",
                x0 - 0.15 - lw,
                ly,
                lw,
                0.3,
                label,
                14,
                color=colour,
                needed=0.27,
                align=PP_ALIGN.RIGHT,
            )
        ends = sorted((e for e in ends if e[1] >= x0 + 0.01), key=lambda e: e[2])
        last = -1.0
        for name, px, py, colour, label in ends:
            ly = max(py - 0.15, last + 0.32)
            last = ly
            lx = x0 + cw + 0.25
            box(
                sl.s,
                f"!!lead-{name}",
                min(px, lx - 0.15),
                py,
                max(lx - 0.15 - px, 0.01),
                0.01,
                fill=colour,
                alpha=0.5,
            )
            sl.text(
                f"!!plab-{name}",
                lx,
                ly,
                sx + sw - lx - 0.15,
                0.3,
                label,
                14,
                color=colour,
                needed=0.27,
            )


def label_right(places, d):
    """A depot's label goes right of it, unless another depot sits close on its right at about the same height."""
    x, y = places[d]
    return not any(
        o != d and 0 < places[o][0] - x < 2.8 and abs(places[o][1] - y) < 0.9
        for o in places
    )


def say_line(parts, part, ref):
    """A spoken line of pitch_outline.md: 'i' is line i of the part; 'ia' and 'ib' its halves at the first '; '."""
    half = ref[-1] if ref[-1] in "ab" else ""
    line = parts[part]["say"][int(ref.rstrip("ab"))]
    if not half:
        return line
    cut = line.index("; ")
    return line[: cut + 1] if half == "a" else line[cut + 2 :]


# ------------------------------------------------------------------ the scenes, in the order of the story page
def build(sim, deck):
    D = Deck(sim, deck)
    T, P = D.T, D.parts

    def run(ch, beats, say, stage, big=None, **kw):
        sl = D.slide(ch, beats, big=big, **kw)
        stage(sl)
        D.card(sl)
        sl.notes = " ".join(say_line(P, ch, r) for r in say)
        return sl

    def bars(ch, under=lambda sl: D.stage_city(sl, bus=False, alpha=FAINT_MAP)):
        def stage(sl):
            under(sl)
            bars_panel(
                sl,
                [it for it in sl.ch["bars"] if item_shown(it, sl.beats)],
                sl.beats[0],
            )

        return stage

    def ticks(kind="ticks"):
        def stage(sl):
            D.stage_city(sl, bus=False, alpha=FAINT_MAP)
            list_panel(
                sl,
                [it for it in sl.ch[kind] if item_shown(it, sl.beats)],
                sl.beats[0],
                kind,
            )

        return stage

    case = D.pack["sim"]["case"]
    # scene 1, the bus; scene 2, zoom out to the city; scene 3, the paths as the page's bars, and the answer
    run(0, [0, 1], ["0"], lambda sl: D.stage_bus(sl, GREY))
    run(
        0,
        [2, 3],
        ["1", "2"],
        D.stage_city,
        big=(
            T["fleet_total"],
            f"buses, on {T['n_lines']} lines, from {T['n_depots']} depots",
        ),
    )
    run(
        0,
        [4],
        ["3"],
        bars(0),
        big=(T["s1_max_buy"], f"new buses in one year: what {T['s1_full_year']} needs"),
    )
    run(
        0,
        [5],
        ["4"],
        bars(0),
        big=(T["managed_mw"], "MW: the depots' peak, charging managed"),
    )
    run(0, [6, 7], ["5", "6"], D.stage_answer)  # the answer large on the stage
    # scene 4, the bus and its battery bar
    run(
        1,
        [0, 1],
        ["0"],
        lambda sl: D.stage_bus(sl, GREEN, battery=1.0),
        big=(
            T["case_km_before"],
            f"km to drive; its battery lasts {T['case_range']} km",
        ),
    )
    run(
        1,
        [2],
        ["1"],
        lambda sl: D.stage_bus(sl, RED, battery=0.0),
        big=(
            T["short_before"],
            f"of {T['duties_tt']} electric buses would do the same",
        ),
    )
    run(
        1,
        [3, 4, 5],
        ["2", "3"],
        lambda sl: D.stage_bus(
            sl,
            GREEN,
            battery=max(0.04, 1 - case["km_after"] / case["range"]),
            spare=True,
        ),
        big=(T["extra_buses"], "spare buses EMT already owns"),
    )
    # scene 5, the depots as circles sized by MW
    run(
        2,
        [0, 1],
        ["0", "1"],
        lambda sl: D.stage_depots(sl, "connection"),
        big=(
            T["contracted_mw"],
            f"MW contracted; La Elipa's {T['planned_mw']} MW planned",
        ),
    )
    run(
        2,
        [2],
        ["2"],
        lambda sl: D.stage_depots(sl, "unmanaged"),
        big=(T["unmanaged_mw"], "MW if every bus charges on arrival"),
    )
    run(
        2,
        [3],
        ["3"],
        lambda sl: D.stage_depots(sl, "managed"),
        big=(T["managed_mw"], "MW with the charging managed"),
    )
    run(
        2,
        [4, 5],
        ["4", "5"],
        lambda sl: D.stage_depots(sl, "critical"),
        big=(T["shortfall_mw"], f"MW short at {T['n_critical']} depots", RED),
    )
    # scene 6, the plan through the years: each step of the page's roadmap on the slide of its year
    c3 = D.ch["ch-3"]
    years = [int(T["first_year"])] + sorted(set(D.depot_year.values()))
    if (
        len(years) > 5
    ):  # 5 Morph slides through the years; the next-to-last depot's step shows on the last one
        years.pop(-2)
    step_year = [int(re.match(r"\d{4}", s["text"]).group(0)) for s in c3["steps"]]
    plan_beats, plan_say = (
        [[0], [1], [2], [], [3]],
        [["0"], ["1"], ["2a"], ["2b"], ["3"]],
    )
    if len(years) != len(plan_beats):
        raise SystemExit(
            f"the plan has {len(years)} year slides, the builder places its words on {len(plan_beats)}"
        )
    for n, year in enumerate(years):
        lo = years[n - 1] if n else -1
        steps = [
            (s["text"], ("step", j))
            for j, s in enumerate(c3["steps"])
            if lo < step_year[j] <= year
        ]
        caps = [(c3["beats"][b], b) for b in plan_beats[n]] + steps
        run(
            3,
            plan_beats[n] or [0],
            plan_say[n],
            lambda sl, y=year: D.stage_plan(sl, y),
            big=(str(year), ""),
            captions=caps,
        )
    # scene 7, the cost
    run(4, [0], ["0"], ticks(), big=(T["p32_capex"], "M EUR over ten years"))
    run(
        4,
        [1, 2],
        ["1", "2"],
        bars(4),
        big=(T["fin_extra"], "M EUR: the extra for electric, borrowed"),
    )
    run(
        4,
        [3, 4],
        ["3", "4"],
        bars(4),
        big=(T["fin_saving"], "M EUR a year from cheaper running"),
    )
    # scene 8, the other cities: the method passes over their networks, then their modelled paths beside Madrid's
    run(5, [0, 1], ["0", "1"], D.stage_peer_maps)
    run(5, [2, 3], ["2", "3"], D.stage_cities)
    # scene 9, checking ourselves
    run(6, [0, 1], ["0", "1"], ticks(), big=(T["register_n"], "assumptions"))
    run(6, [2, 3, 4], ["2", "3", "4"], ticks())
    run(
        6,
        [5],
        ["5"],
        bars(6),
        big=(T["hot_short"], f"of {T['duties_n']} buses need a midday recharge"),
    )
    run(
        6,
        [6],
        ["6"],
        bars(6),
        big=(T["life_long"], f"years of bus life, not {T['life_used']}"),
    )
    # the answer: the same bus, now electric, in the recommended year (mirrors scene 1)
    run(7, [0], ["0"], lambda sl: D.stage_bus(sl, GREEN, electric=True, answer=True))
    # what EMT does on Monday
    # (its five actions are the stage's numbered steps, so the card keeps its room for the five sentences)
    run(
        8,
        list(range(len(D.ch["ch-8"]["beats"]))),
        [str(i) for i in range(len(P[8]["say"]))],
        ticks("steps"),
    )
    n_main = len(D.slides)

    # the questions: an index whose items open one backup slide per question of the page, and come back
    c9 = D.ch["ch-9"]
    index = D.slide(9, [0], extra=True)
    D.stage_city(index, bus=False, alpha=FAINT_MAP)
    D.card(index)
    # the NO2 values in the unit of their table (client_questions.csv: ug per m3)
    for it in c9["bars"]:
        if "NO2" in it["label"] or "highest station" in it["label"]:
            it["value"] = f"{it['value']} µg/m³"
    index.notes = "After the five minutes: click a question to open its answer; the arrow on the answer comes back here."
    backups = []
    for b in range(1, len(c9["beats"])):
        beat = c9["beats"][b]
        q = re.search(
            r"[?:]", beat
        ).end()  # the question, or the heading before a colon ("Not covered:")
        answer = beat[q:].strip()
        # a heading before a colon ("Not covered:") is asked as a question ("What is not covered?")
        question = (
            f"What is {beat[: q - 1].lower()}?" if beat[q - 1] == ":" else beat[:q]
        )
        sl = D.slide(
            9,
            [b],
            head=question,
            captions=[(answer[:1].upper() + answer[1:], b)],
            extra=True,
        )

        def stage(sl, b=b):
            D.stage_city(sl, bus=False, alpha=FAINT_MAP)
            if any(it["b"] == b for it in c9["bars"]):
                bars_panel(sl, [it for it in c9["bars"] if it["b"] == b], b)
            elif any(it["b"] == b for it in c9["steps"]):
                list_panel(sl, [it for it in c9["steps"] if it["b"] == b], b, "steps")

        stage(sl)
        D.card(sl)
        back = sl.text(
            "!!back",
            W - 2.55,
            0.38,
            2.2,
            0.32,
            "← The questions",
            14,
            SANS_BOLD,
            color=GREEN,
            align=PP_ALIGN.RIGHT,
        )
        back.click_action.target_slide = index.s
        sl.notes = "After the five minutes, if asked: " + beat
        backups.append((question, sl))
    # the index's items, in two columns on the stage
    sx, sy, sw, sh = STAGE
    per_col = math.ceil(len(backups) / 2)
    col_w, row_h = (sw - 0.6) / 2, (sh - 0.3) / per_col
    for i, (question, target) in enumerate(backups):
        x = sx + 0.2 + (i // per_col) * (col_w + 0.2)
        y = sy + 0.15 + (i % per_col) * row_h
        btn = box(
            index.s,
            f"q{i}-box",
            x,
            y,
            col_w,
            row_h - 0.1,
            fill=CARD,
            alpha=0.9,
            line="3A3833",
            shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        )
        btn.click_action.target_slide = target.s
        size = 15
        th = text_height_in(question, SANS, size, col_w - 0.3)
        tb = index.text(
            f"q{i}",
            x + 0.15,
            y + (row_h - 0.1 - th) / 2,
            col_w - 0.3,
            th,
            question,
            size,
        )
        tb.click_action.target_slide = target.s
    return D, n_main


def finish(D, n_main):
    """Notes, Morph with its Fade fallback, the click-builds; then the checks the builder must pass."""
    spoken = []
    for number, sl in enumerate(D.slides, 1):
        sl.check(number)
        if not sl.notes:
            raise SystemExit(f"slide {number} has no notes")
        sl.s.notes_slide.notes_text_frame.text = sl.notes
        sl.s._element.append(parse_xml(TRANSITION))
        keys = [k for k in sl.order if k in sl.clicks] + [
            k for k in sl.clicks if k not in sl.order
        ]
        if keys:
            add_clicks(sl.s, [sl.clicks[k] for k in keys])
        if number <= n_main:
            spoken += sl.notes.split()
    said = [w for p in D.parts for line in p["say"] for w in line.split()]
    if spoken != said:
        raise SystemExit(
            "the notes of the five minutes are not the spoken lines of pitch_outline.md, in order"
        )
    if len(spoken) > MAX_WORDS:
        raise SystemExit(
            f"the spoken notes are {len(spoken)} words, over {MAX_WORDS} (5:00)"
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    D.prs.save(OUT)
    mb = OUT.stat().st_size / 1e6
    if mb > MAX_MB:
        raise SystemExit(f"{OUT.name} is {mb:.1f} MB, over {MAX_MB} MB")
    clicks = sum(len(sl.clicks) for sl in D.slides[:n_main])
    print(
        f"wrote {OUT.relative_to(ROOT).as_posix()} ({mb:.2f} MB): {len(D.slides)} slides, {n_main} in the five minutes"
        f" with {clicks} clicks, {len(D.slides) - n_main} for the questions; {len(spoken)} spoken words in the notes"
    )


def main():
    sim, deck = load_builders()
    D, n_main = build(sim, deck)
    finish(D, n_main)


if __name__ == "__main__":
    main()
