"""Build the pitch slideshow from the story page (task T-048, decision D-068).

    pipeline/deliverables/pitch/Pitch_The_Datathoners.pptx

One slide per step of the story page, pipeline/output/Madrid_Simulation.html. The script opens the
page in the Chrome installed on this computer, starts the presentation, and steps through it at the
pace of the pitch (140 words a minute, the page's own rule). While it does, it saves what the page
draws. Each step becomes one slide: the moving clip of that step, played when the slide opens, with
the last picture of the step as its still. The sentence of the step goes into the speaker notes.

No number is typed here: every word and number on a slide is drawn by the page, and proof V-16
checks the page against the four files and the analysis tables.

Needs, outside the project's own packages: python-pptx and playwright on the Python path, and ffmpeg
on the PATH. Nothing is downloaded when it runs.

Run: python pipeline/deliverables/pitch/build_slideshow.py [--steps 0-5] [--keep work_folder]
"""

from __future__ import annotations

import argparse
import base64
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from lxml import etree
from playwright.sync_api import sync_playwright
from pptx import Presentation
from pptx.util import Emu

ROOT = Path(__file__).resolve().parents[3]
PAGE = ROOT / "pipeline" / "output" / "Madrid_Simulation.html"
OUT = Path(__file__).with_name("Pitch_The_Datathoners.pptx")

WIDTH, HEIGHT = 1280, 720  # the window the page is recorded in, 16:9
FPS = 15  # pictures a second in a clip
WORDS_A_MINUTE = 140  # the pace of the pitch, as on the page
AFTER_S = 0.9  # a breath after each sentence, so its animation can finish
SLIDE_W, SLIDE_H = Emu(12192000), Emu(6858000)  # a 16:9 slide

# what the recording hides: the player bar of the page, which a slide does not need (layout only)
HIDE = ".g-player{display:none!important}"

STEPS_JS = """() => Array.from(document.querySelectorAll('#card article')).flatMap((a) =>
  Array.from(a.querySelectorAll('.beat')).map((p) => ({ title: a.dataset.title || '', text: p.textContent.trim() })))"""
NOW_JS = "() => (document.querySelector('#v-time') || {}).textContent || ''"

FADE = (
    '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
    ' spd="fast"><p:fade/></p:transition>'
)
TIMING = """<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par>
<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>
<p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
<p:par><p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="afterEffect"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>
<p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="6" dur="{ms}" fill="hold"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:cmd>
</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>
<p:video><p:cMediaNode vol="80000"><p:cTn id="7" fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn>
<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cMediaNode></p:video>
</p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>"""


def say_seconds(text: str) -> float:
    """How long a sentence takes to say at the pitch's pace, as the page works it out."""
    return max(1.5, min(12.0, len(text.split()) * 60 / WORDS_A_MINUTE))


def record(work: Path, first: int, last: int | None):
    """Step through the page; return the steps and, for each, the folder of its pictures.

    The page's clock is stepped by the script, one picture at a time (1 / FPS of a second each), so
    a clip runs evenly however long the computer takes to draw a picture.
    """
    folders: list[tuple[Path, int]] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        page.goto(PAGE.as_uri())
        page.add_style_tag(content=HIDE)
        page.wait_for_timeout(2500)
        steps = page.evaluate(STEPS_JS)
        last = len(steps) - 1 if last is None else min(last, len(steps) - 1)
        counts = [round((say_seconds(st["text"]) + AFTER_S) * FPS) for st in steps]
        # steps already recorded in the work folder are kept: the recording goes on after them
        start = first
        while (
            start <= last
            and len(list((work / f"s{start:03d}").glob("f*.jpg"))) == counts[start]
        ):
            folders.append((work / f"s{start:03d}", counts[start]))
            start += 1
        cdp = page.context.new_cdp_session(page)
        latest = {"data": None, "n": 0, "ticks": 0}

        def on_frame(event):
            latest["data"], latest["n"] = event["data"], latest["n"] + 1
            cdp.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})

        def on_tick(_event):
            latest["ticks"] += 1

        def wait_for(key: str, seen: int, seconds: float) -> None:
            until = time.monotonic() + seconds
            while latest[key] == seen and time.monotonic() < until:
                page.wait_for_timeout(4)

        cdp.on("Page.screencastFrame", on_frame)
        cdp.on("Emulation.virtualTimeBudgetExpired", on_tick)
        page.click(".g-poster")
        page.wait_for_timeout(300)
        for _ in range(start):  # go to the first step to record, unrecorded
            page.keyboard.press("ArrowRight")
            page.wait_for_timeout(120)
        cdp.send(
            "Page.startScreencast",
            {"format": "jpeg", "quality": 92, "maxWidth": WIDTH, "maxHeight": HEIGHT},
        )
        wait_for("n", 0, 10)
        cdp.send("Emulation.setVirtualTimePolicy", {"policy": "pause"})

        def picture(path: Path) -> None:
            ticks, n = latest["ticks"], latest["n"]
            cdp.send(
                "Emulation.setVirtualTimePolicy",
                {"policy": "advance", "budget": 1000 / FPS},
            )
            wait_for("ticks", ticks, 5)
            # nothing new arrives when the picture did not change: the last one is kept
            wait_for("n", n, 0.3)
            path.write_bytes(base64.b64decode(latest["data"]))

        for i in range(start, last + 1):
            shown = page.evaluate(NOW_JS)
            if shown.split("/")[0].strip() != str(i + 1):
                raise SystemExit(
                    f"the page shows step {shown!r}, expected step {i + 1}"
                )
            folder = work / f"s{i:03d}"
            folder.mkdir(parents=True, exist_ok=True)
            count = counts[i]
            for k in range(count):
                picture(folder / f"f{k:05d}.jpg")
            folders.append((folder, count))
            print(f"step {i + 1} of {last + 1}: {count} pictures", flush=True)
            if i < last:
                page.keyboard.press("ArrowRight")
        browser.close()
    return steps[first : last + 1], folders


def clip(folder: Path, count: int) -> tuple[Path, Path, float]:
    """One step as an mp4 clip and its first picture.

    The page is recorded in one run, so the first picture of a step is where the step before it
    ended: a slide that opens on it carries on from the last slide, like the page itself.
    """
    movie = folder.with_suffix(".mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS)]
        + ["-i", str(folder / "f%05d.jpg")]
        + [
            "-vf",
            "format=yuv420p",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "29",
        ]
        + ["-movflags", "+faststart", "-an", str(movie)],
        check=True,
    )
    return movie, folder / "f00000.jpg", count / FPS


def slideshow(parts) -> None:
    deck = Presentation()
    deck.slide_width, deck.slide_height = SLIDE_W, SLIDE_H
    blank = deck.slide_layouts[6]
    for step, movie, still, seconds in parts:
        slide = deck.slides.add_slide(blank)
        shape = slide.shapes.add_movie(
            str(movie),
            0,
            0,
            SLIDE_W,
            SLIDE_H,
            poster_frame_image=str(still),
            mime_type="video/mp4",
        )
        shape.name = step["title"] or "Step"
        root = slide.element
        for old in root.findall(
            "{http://schemas.openxmlformats.org/presentationml/2006/main}timing"
        ):
            root.remove(old)
        # a short fade into the slide, then its clip plays: one step flows into the next
        root.append(etree.fromstring(FADE))
        root.append(
            etree.fromstring(TIMING.format(ms=int(seconds * 1000), spid=shape.shape_id))
        )
        slide.notes_slide.notes_text_frame.text = (
            step["title"] + ": " if step["title"] else ""
        ) + step["text"]
    deck.save(str(OUT))


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument(
        "--steps",
        default="",
        help="first-last, counted from 0; all steps when left out",
    )
    args.add_argument(
        "--keep", default="", help="a folder to keep the pictures and clips in"
    )
    opt = args.parse_args()
    if not PAGE.exists():
        raise SystemExit(
            f"{PAGE} is missing: run pipeline/deliverables/page/build_simulation.py first"
        )
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is not on the PATH")
    first, last = (int(v) for v in opt.steps.split("-")) if opt.steps else (0, None)
    work = Path(opt.keep) if opt.keep else Path(tempfile.mkdtemp(prefix="slideshow_"))
    work.mkdir(parents=True, exist_ok=True)
    steps, folders = record(work, first, last)
    parts = [
        (step, *clip(folder, count)) for step, (folder, count) in zip(steps, folders)
    ]
    slideshow(parts)
    total = sum(p[3] for p in parts)
    print(f"steps {len(parts)} | clips {total:.0f} s in all")
    print(
        f"wrote {OUT.relative_to(ROOT).as_posix()} ({OUT.stat().st_size / 1e6:.1f} MB)"
    )
    if not opt.keep:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
