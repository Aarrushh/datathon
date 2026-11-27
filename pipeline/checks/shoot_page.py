"""Proof V-15: a script opens the HTML files and saves a picture of the opening outline and title,
the simulation in 2026 and in 2035 by day and by night and the six question chapters (the story page),
and the brief's four required views and the four files (the BI page). The story page has no appendix
(D-078, Q-185): its topics and the view of how they connect are no longer pictured.

    python pipeline/checks/shoot_page.py

Files looked for in pipeline/output/ (name patterns, the first in name order):
    PAGE      *story*.html, Madrid_*.html   the story page (tasks T-028, T-058): the simulation
    BI PAGE   EMT_BI_*.html                 the BI page (tasks T-047, T-050, T-057, T-058): its answer bar,
                                            its five messages (views (i), (ii), (iv), (iii) and the pace),
                                            its simulation under each lens of the brief's views, and the
                                            four files

What the page must offer (the contract this check reads):
    the story page: an element with each id in PARTS, the simulation with the opening outline and title;
    the BI page: an element with each id in BI_PARTS, the four views (i) to (iv), the answer bar, the
    pace message and the four files;
    the simulation shows the year and hour given in the address, as #simulation&year=YYYY&hour=HH;
    an address with ?still is a capture: the page shows no "Show the whole page" button;
    the BI page's route map (view (i)) opens on Charging strategy.

What it does: for each picture in SHOTS it opens the page at that address in a headless Chrome or
Edge (installed on the computer; nothing is installed), and saves a picture of the window in
pipeline/checks/verdicts/reports/shots/ (this check's own report). A picture passes when it was
saved and is not one flat colour.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from pipeline.checks.check import check, finish, need_match

OUTPUT = ROOT / "pipeline" / "output"
PAGE = ("*story*.html", "Madrid_*.html")
SHOTS_DIR = ROOT / "pipeline" / "checks" / "verdicts" / "reports" / "shots"
PARTS = ["stage"]
DAY_HOUR, NIGHT_HOUR = 12, 2
SIM_YEARS = (2026, 2035)
# the six question chapters, each pictured by its own number (D-078, D-084): Lines, Depots, Plan,
# Cost, Benchmark and Checking ourselves are chapters 1 to 6 of the stage
QUESTIONS = {n: n for n in range(1, 7)}
SHOTS = {
    "opening": "stage",  # the opening bus and title
    **{
        f"bus-{name}": f"stage&level=bus&year={year}&hour={DAY_HOUR:02d}"
        for name, year in (("2026", "first"), ("conversion", "conv"), ("2035", "last"))
    },
    "depot-night": f"stage&level=depot&year=full&hour={NIGHT_HOUR:02d}",
    **{
        f"city-{year}-{name}": f"stage&level=city&year={year}&hour={hour:02d}"
        for year in SIM_YEARS
        for name, hour in (("day", DAY_HOUR), ("night", NIGHT_HOUR))
    },
    **{f"chapter-{n}": f"stage&chapter={ch}" for n, ch in QUESTIONS.items()},
}
# the BI page (T-047, T-050, T-058): the simulation it opens on, each lens of the brief's views on the map,
# the four views as charts below it, and the four files (the story page no longer holds them, D-078)
BI_PAGE = ("EMT_BI_*.html",)
BI_LENSES = ("live", "year", "strategy", "depots", "cities")
VIEWS = ("view-i", "view-ii", "view-iii", "view-iv")
BI_PARTS = ("answer", "msg-pace", *VIEWS, "files")
BI_SHOTS = {
    **{
        f"bi-{lens}": f"stage&lens={lens}&level=city&year=2030&hour={DAY_HOUR:02d}"
        for lens in BI_LENSES
    },
    # the depots in S1 in a year of grid works at Fuencarral and Entrevías, and the year after, when
    # Fuencarral's grid is live (T-055, D-074: depot_grid_timeline.csv)
    **{
        f"bi-depots-grid-{name}": f"stage&lens=depots&level=city&scenario=1&year={year}&hour={DAY_HOUR:02d}"
        for name, year in (("works", 2028), ("after", 2029))
    },
    # the cities lens in the first and the last year (T-056, D-074 (2)): the modelled cities' lines turn
    # green year by year (peer_line_years.csv)
    **{
        f"bi-cities-{year}": f"stage&lens=cities&level=city&year={year}&hour={DAY_HOUR:02d}"
        for year in (2026, 2035)
    },
    # the four views, the answer bar, the message with no view of its own (T-057, D-077) and the four
    # files: with views (i), (ii), (iv) and (iii), a picture of each of the five messages
    **{f"bi-{part}": part for part in BI_PARTS},
}
WINDOW = "1440,900"
# view (iv) is a 2x2 grid of charts with its legend below (T-061): its picture is as tall as the whole
# message, so Annex K shows all four charts
WINDOW_FOR = {"bi-view-iv": "1440,1260"}
WAIT_MS = 8000
SHOT_TIMEOUT_S = 120
BROWSERS = [
    "chrome",
    "msedge",
    "chromium",
    "google-chrome",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/chromium-browser",
]


def browser() -> str | None:
    for name in BROWSERS:
        found = shutil.which(name) or (name if Path(name).is_file() else None)
        if found:
            return found
    return None


def not_flat(picture: Path) -> bool:
    """True when the picture has more than one colour."""
    import pymupdf

    pix = pymupdf.Pixmap(str(picture))
    data = pix.samples
    return len(set(data[i : i + pix.n] for i in range(0, len(data), pix.n * 97))) > 1


def main() -> None:
    page = need_match(OUTPUT, PAGE, "the story page (task T-028)")
    html = page.read_text(encoding="utf-8", errors="replace")
    absent = [p for p in PARTS if f'id="{p}"' not in html and f"id='{p}'" not in html]
    check(
        "the page marks every part to picture",
        not absent,
        f"no element with id: {absent}" if absent else ", ".join(PARTS),
    )
    exe = browser()
    if not check(
        "a headless Chrome or Edge is on this computer",
        exe,
        exe or f"none of {BROWSERS[:4]}",
    ):
        finish()
    bi_page = need_match(OUTPUT, BI_PAGE, "the BI page (tasks T-047, T-050)")
    bi_html = bi_page.read_text(encoding="utf-8", errors="replace")
    absent_bi = [p for p in BI_PARTS if f'id="{p}"' not in bi_html]
    check(
        "the BI page marks its answer bar, its pace message, the four views and the files",
        not absent_bi,
        f"no element with id: {absent_bi}" if absent_bi else ", ".join(BI_PARTS),
    )
    check(
        "the BI page offers every lens of the views on its simulation",
        all(f'data-lens="{lens}"' in bi_html for lens in BI_LENSES),
        ", ".join(BI_LENSES),
    )
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)  # the check's own report folder
    jobs = [(page, name, anchor) for name, anchor in SHOTS.items()]
    jobs += [(bi_page, name, anchor) for name, anchor in BI_SHOTS.items()]
    for doc, name, anchor in jobs:
        picture = SHOTS_DIR / f"{name}.png"  # the check's own report
        picture.unlink(missing_ok=True)  # an old report picture never counts
        url = (
            doc.resolve().as_uri() + "?still#" + anchor
        )  # a capture: no "Show the whole page"
        try:
            subprocess.run(
                [
                    exe,
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    f"--window-size={WINDOW_FOR.get(name, WINDOW)}",
                    f"--virtual-time-budget={WAIT_MS}",
                    f"--screenshot={picture}",
                    url,
                ],
                capture_output=True,
                timeout=SHOT_TIMEOUT_S,
            )
        except subprocess.TimeoutExpired:
            pass
        saved = picture.is_file() and picture.stat().st_size > 0
        check(
            f"picture saved: {name}",
            saved and not_flat(picture),
            picture.relative_to(ROOT).as_posix() if saved else "no picture",
        )
    finish()


if __name__ == "__main__":
    main()
