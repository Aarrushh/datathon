"""research-fleet: numbers quoted in fleet_findings.md and hydrogen_baseline.md.

Usage (from the project root):
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/fleet/rf_findings_numbers.py

Reads only tables already built by research-fleet in pipeline/evidence/tables/ and the team line dataset.
Writes pipeline/evidence/tables/s0_pace_options.csv (zero-emission stock per year under four S0 options).
Everything here is derived (class D) from the register counts, or an assumption (class A) where a pace is chosen.
This is a proposal for NB2 (model M12), not the ledger itself.
"""

import csv
import io
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
R = os.path.join(ROOT, "pipeline", "evidence", "tables")


def read(name):
    with open(os.path.join(R, name), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


hist = {r["as_of_date"]: r for r in read("fleet_history_crosscheck.csv")}
h25, h20 = hist["2025-12-31"], hist["2020-12-31"]
fleet = int(h25["total_unique"])
ze25 = int(h25["electric"]) + int(h25["hydrogen"])
cng25 = int(h25["cng"])
ze20 = int(h20["electric"])
pace = (ze25 - ze20) / 5.0
print(
    "fleet 31 Dec 2025: %d | ZE %d (%.1f%%) | CNG %d"
    % (fleet, ze25, 100.0 * ze25 / fleet, cng25)
)
print("ZE 31 Dec 2020: %d | net pace 2021-2025: %.1f per year" % (ze20, pace))
net = [
    (d[:4], r["ze_net_increase"])
    for d, r in sorted(hist.items())
    if d[:4] in ("2021", "2022", "2023", "2024", "2025")
]
print("net ZE increase by year:", net)

# --- S0 options: additions per year 2026..2035 -------------------------------------------------
P = int(round(pace))  # 76
options = {
    "unadjusted_76_per_year": [P] * 10,
    "adjusted_main (70, 65, then 76)": [70, 65] + [P] * 8,
    "adjusted_low (30, 105, then 67)": [30, 105] + [67] * 8,
    "adjusted_high (70, 65, then 100)": [70, 65] + [100] * 8,
}
SOURCE = (
    "pipeline/evidence/tables/fleet_history_crosscheck.csv (zero-emission stock at end 2025 and net pace 2021-2025, "
    "counted from EMT's fleet register); the additions per year of each option are chosen in rf_findings_numbers.py"
)
rows = []
for name, adds in options.items():
    stock = ze25
    for i, a in enumerate(adds):
        stock = min(fleet, stock + a)
        rows.append(
            {
                "option": name,
                "year": 2026 + i,
                "ze_added": a,
                "ze_stock_year_end": stock,
                "ze_share_pct_of_%d" % fleet: round(100.0 * stock / fleet, 1),
                "class": "A",
                "source": SOURCE,
            }
        )
cols = [
    "option",
    "year",
    "ze_added",
    "ze_stock_year_end",
    "ze_share_pct_of_%d" % fleet,
    "class",
    "source",
]
with open(
    os.path.join(R, "s0_pace_options.csv"), "w", encoding="utf-8", newline=""
) as fh:
    w = csv.DictWriter(fh, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
print("\nwrote s0_pace_options.csv rows=%d" % len(rows))
for name in options:
    sel = {r["year"]: r for r in rows if r["option"] == name}
    k = "ze_share_pct_of_%d" % fleet
    print(
        " %-36s 2027: %4d (%.1f%%) | 2030: %4d (%.1f%%) | 2035: %4d (%.1f%%)"
        % (
            name,
            sel[2027]["ze_stock_year_end"],
            sel[2027][k],
            sel[2030]["ze_stock_year_end"],
            sel[2030][k],
            sel[2035]["ze_stock_year_end"],
            sel[2035][k],
        )
    )

# --- what S1 needs ------------------------------------------------------------------------------
need = fleet - ze25
print(
    "\nS1: %d CNG buses to replace by 31 Dec 2030 = %.0f per year over 5 years = %.1f x the 2021-2025 pace"
    % (need, need / 5.0, need / 5.0 / pace)
)
after27 = fleet - (ze25 + 135)
print(
    "S1 if 2026-2027 stay at the announced 135: %d buses left for 2028-2030 = %.0f per year = %.1f x the pace"
    % (after27, after27 / 3.0, after27 / 3.0 / pace)
)
years_s0 = (fleet - (ze25 + 135)) / pace
print(
    "S0 main: after 2027, %d buses at %.1f per year = %.1f years, so 100%% around %d"
    % (after27, pace, years_s0, 2027 + int(-(-years_s0 // 1)))
)

# --- age of the CNG fleet -------------------------------------------------------------------------
prof = read("fleet_age_profile_2025.csv")
cng_by_year = {int(r["entry_year"]): int(r["cng"]) for r in prof}
for life in (13, 15):
    due = sum(n for y, n in cng_by_year.items() if y + life <= 2030)
    last = max(y for y, n in cng_by_year.items() if n > 0) + life
    print(
        "life %d years: %d of %d CNG buses reach that age by end 2030 (%.1f%%); %d (%.1f%%) would be retired early in S1; "
        "last CNG bus reaches it in %d"
        % (
            life,
            due,
            cng25,
            100.0 * due / cng25,
            cng25 - due,
            100.0 * (cng25 - due) / cng25,
            last,
        )
    )
young = sum(n for y, n in cng_by_year.items() if y >= 2021)
print(
    "CNG buses that entered in 2021-2023: %d (%.1f%% of CNG); they are 7 to 9 years old at end 2030"
    % (young, 100.0 * young / cng25)
)

# --- bus capex of S1 at the brief's fixed prices (illustration) ----------------------------------
art = int(h25["articulated_18m"])
std = need - art
capex = std * 615000 + art * 800000
print(
    "\nS1 bus capex at fixed prices: %d standard x 615,000 + %d articulated x 800,000 = %.1f million EUR"
    % (std, art, capex / 1e6)
)
main27 = 135
print(
    "S0 main bus capex 2026-2035 at 615,000: %d buses = %.1f million EUR (all standard; articulated share not split)"
    % (main27 + 8 * P, (main27 + 8 * P) * 615000 / 1e6)
)

# --- zero-emission lines against zero-emission buses ---------------------------------------------
ze = read("ze_lines_2025.csv")
peak = sum(
    int(float(r["peak_buses_in_line_dataset"]))
    for r in ze
    if r["peak_buses_in_line_dataset"]
)
print(
    "\nfully ZE lines: %d | peak buses on them (line dataset): %d | ZE buses: %d | ratio %.2f"
    % (len(ze), peak, ze25, ze25 / float(peak))
)
try:
    with open(
        os.path.join(ROOT, "FINAL BUSSES DATASET.csv"), encoding="utf-8", newline=""
    ) as fh:
        L = list(csv.DictReader(fh))
    pk = {
        r["route_short_name"].strip(): int(float(r["peak_buses_used"]))
        for r in L
        if r.get("peak_buses_used")
    }
    tot = sum(pk.values())
    print(
        "lines in dataset: %d | total peak buses: %d | fleet / peak = %.2f"
        % (len(L), tot, fleet / float(tot))
    )
    print(
        "share of lines fully ZE: %.1f%% | share of peak buses on them: %.1f%% | ZE share of fleet: %.1f%%"
        % (100.0 * len(ze) / len(L), 100.0 * peak / tot, 100.0 * ze25 / fleet)
    )
    a = [pk.get(x) for x in ("27", "34", "70")]
    print(
        "peak buses on lines 27, 34, 70:",
        a,
        "sum",
        sum(x for x in a if x),
        "| articulated buses:",
        art,
        "| line 145 peak:",
        pk.get("145"),
    )
except OSError as exc:
    print("line dataset not read:", exc)

# --- hydrogen ------------------------------------------------------------------------------------
print(
    "\nhydrogen station: 18 kg/h x 24 h = %d kg per day at most; bus tank 37.5 kg; %.1f full tanks per day"
    % (18 * 24, 18 * 24 / 37.5)
)
print(
    "bus: 37.5 kg for at least 280 km = at most %.1f kg per 100 km" % (37.5 / 280 * 100)
)
print("solar roof: 2,780 panels x 550 W = %.2f MW peak" % (2780 * 550 / 1e6))
