"""Build the sourced inputs for what a client asks beyond capex (tasks T-044 and T-045, decisions D-063 to D-065).

Usage:
    python pipeline/evidence/fleet/client_questions_inputs.py

It reads saved raw copies only (pipeline/evidence/data_raw/client_questions/) and the emission
factor table. It downloads nothing. Every figure is taken out of its saved quote by the pattern
next to it, so no value is typed here. The run stops with an error when a quote is no longer in
its raw copy.

It writes pipeline/evidence/tables/client_questions_inputs.csv, one row per value:
    item, value, unit, class, source_name, source_url, published_date, quote, raw_file, notes
class is the evidence tag: V verified source, D derived from source data, P proxy, A assumption.
A figure from trade press, from one study or from a price band chosen for EMT is a proxy (P).
"""

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from pipeline.common.paths import project_root
from pipeline.common.tables import read_table, write_table

RAW = "pipeline/evidence/data_raw/client_questions"
FACTORS = "pipeline/evidence/tables/emission_factors.csv"
OUT = "pipeline/evidence/tables/client_questions_inputs.csv"
COLUMNS = [
    "item",
    "value",
    "unit",
    "class",
    "source_name",
    "source_url",
    "published_date",
    "quote",
    "raw_file",
    "notes",
]
ES, EN, WORD = (
    "es",
    "en",
    "word",
)  # how the figure is written: 30.419,5 or 30,419.5 or "diez"
WORDS = {"diez": 10.0, "treinta": 30.0, "dos": 2.0}
ELECTRICITY = '"value":{"0":0.1111,"1":0.1085,"2":0.1048}'
GAS = '"value":{"0":0.0472,"1":0.0393,"2":0.0472}'
GAS_BILL = "los costes de consumo de gas hasta los 28,8 millones de euros frente a los 45,9 millones en 2023"
MAINTENANCE = "Annual maintenance cost €23.514 €30.419 €15.083 €11.724"
BENCH = "CNG Euro VI***** 2 347 35992 0,61 0,19 0,13 0,42 0,26 0,024"
BATTERY_MADE = "emits between 61 and 106 gCO2 per kWh"
DAMAGE_ES = "Spain 6.4 0.7 6.8 8.5 5.1 348 112 46"
DAMAGE_EU = "EU28 17.5 1.2 10.9 21.3 12.6 381 123 70"

# (item, raw copy, date, quote that must be in the raw copy, pattern whose first group is the
#  figure, how it is written, unit, multiplier, class, note)
VALUES = [
    (
        "electricity_eur_kwh_2025_s1",
        "eurostat_electricity_es_band_ie.txt",
        "2026-10-19",
        ELECTRICITY,
        r'"0":([\d.]+)',
        EN,
        "EUR per kWh",
        1,
        "P",
        "Spain, non-household, band IE, first half of 2025, without VAT. EMT's own price is not "
        "published; the band is a choice.",
    ),
    (
        "electricity_eur_kwh_2025_s2",
        "eurostat_electricity_es_band_ie.txt",
        "2026-10-19",
        ELECTRICITY,
        r'"1":([\d.]+)',
        EN,
        "EUR per kWh",
        1,
        "P",
        "Same series, second half of 2025.",
    ),
    (
        "gas_eur_kwh_2025_s1",
        "eurostat_gas_es_band_i4.txt",
        "2026-10-19",
        GAS,
        r'"0":([\d.]+)',
        EN,
        "EUR per kWh",
        1,
        "P",
        "Spain, non-household, band I4, first half of 2025, without VAT. The gas itself: "
        "compression and the filling stations are not in it.",
    ),
    (
        "gas_eur_kwh_2025_s2",
        "eurostat_gas_es_band_i4.txt",
        "2026-10-19",
        GAS,
        r'"1":([\d.]+)',
        EN,
        "EUR per kWh",
        1,
        "P",
        "Same series, second half of 2025.",
    ),
    (
        "emt_gas_bill_2024_eur",
        "emt_cuentas_2024.txt",
        "2025-03-26",
        GAS_BILL,
        r"hasta los ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "What EMT paid for gas in 2024. Used only to check the modelled gas bill.",
    ),
    (
        "emt_gas_bill_2023_eur",
        "emt_cuentas_2024.txt",
        "2025-03-26",
        GAS_BILL,
        r"frente a los ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "What EMT paid for gas in 2023: the bill moves with the gas price.",
    ),
    (
        "emt_investment_2024_eur",
        "emt_cuentas_2024.txt",
        "2025-03-26",
        "el esfuerzo inversor, que supera los 123 millones de euros",
        r"supera los ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "All EMT investment in 2024 ('more than'): the highest recent year.",
    ),
    (
        "emt_investment_2025_eur",
        "emt_cuentas_2025_inversion.txt",
        "2026-03-25",
        "una inversión de casi 52,7 millones de euros",
        r"de casi ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "All EMT investment in 2025 ('almost').",
    ),
    (
        "emt_passengers_2025",
        "emt_cuentas_2025_inversion.txt",
        "2026-03-25",
        "512 millones de viajeros en bus",
        r"(\d+) millones de viajeros",
        ES,
        "bus trips",
        1e6,
        "V",
        "Trips made on EMT buses in 2025.",
    ),
    (
        "eib_loan_2024_eur",
        "eib_loan_2024.txt",
        "2024-06-18",
        "have signed a €50 million loan",
        r"€(\d+) million loan",
        EN,
        "EUR",
        1e6,
        "V",
        "European Investment Bank loan for 250 electric and 10 hydrogen buses and charging.",
    ),
    (
        "cef_grant_2024_eur",
        "moncloa_cef_2024.txt",
        "2024-04-10",
        "El proyecto recibe 15,4 millones de euros de fondos europeos",
        r"recibe ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "V",
        "EU grant (Connecting Europe Facility) for charging at La Elipa and Sanchinarro.",
    ),
    (
        "emt_own_target_year",
        "elespanol_emt_2033.txt",
        "2026-04-16",
        "El objetivo es que en 2033 toda nuestra flota sea de cero emisiones",
        r"en (\d{4}) toda nuestra flota",
        EN,
        "year",
        1,
        "P",
        "EMT's own target, in the words of its chief executive as reported by a newspaper.",
    ),
    (
        "emt_own_cost_estimate_eur",
        "elespanol_emt_2033.txt",
        "2026-04-16",
        "un coste superior a los 2.000 millones de euros",
        r"superior a los ([\d.,]+) millones",
        ES,
        "EUR",
        1e6,
        "P",
        "EMT's own order of size for 2,200 buses and all infrastructure ('more than'); not a "
        "costed plan.",
    ),
    (
        "battery_warranty_years",
        "electrive_emt_120_buses.txt",
        "2026-03-31",
        "así como de diez años para las baterías",
        r"de (diez) años para las baterías",
        WORD,
        "years",
        1,
        "P",
        "Minimum battery warranty EMT asked for in its 2026-2027 purchase, as reported by trade press.",
    ),
    (
        "battery_kwh_standard_bus",
        "sustainable_bus_irizar_2022.txt",
        "2022",
        "state-of-the-art batteries of more than 430 kWh",
        r"more than (\d+) kWh",
        EN,
        "kWh",
        1,
        "P",
        "Battery of the 12 m buses EMT ordered in 2022 ('more than'), as reported by trade press.",
    ),
    (
        "battery_eur_kwh_2018",
        "hooftman_2018_ebus_tco.txt",
        "2018",
        "Battery cost (€/kWh)* 2018 180 ... 2022 90",
        r"2018 (\d+)",
        EN,
        "EUR per kWh",
        1,
        "P",
        "Bus battery pack price in 2018 in one European study: used as a high bound.",
    ),
    (
        "maintenance_cng_eur_year",
        "hooftman_2018_ebus_tco.txt",
        "2018",
        MAINTENANCE,
        r"€[\d.]+ €([\d.]+) €",
        ES,
        "EUR per bus per year",
        1,
        "P",
        "12 m CNG bus, one European study from operators' feedback, 2018 prices.",
    ),
    (
        "maintenance_bev_eur_year",
        "hooftman_2018_ebus_tco.txt",
        "2018",
        MAINTENANCE,
        r"€([\d.]+)$",
        ES,
        "EUR per bus per year",
        1,
        "P",
        "12 m battery electric bus, same table.",
    ),
    (
        "maintenance_km_year",
        "hooftman_2018_ebus_tco.txt",
        "2018",
        "Annual distance in the model: 60.000 km",
        r"model: ([\d.]+) km",
        ES,
        "km per bus per year",
        1,
        "P",
        "The yearly distance the study's maintenance costs are for.",
    ),
    (
        "cng_nox_g_km",
        "vtt_cr_00544_19_table1.txt",
        "2019",
        BENCH,
        r"0,13 ([\d,]+) 0,26",
        ES,
        "g NOx per km",
        1,
        "P",
        "Two new Euro VI CNG buses on a test bench, cold and hot starts. EMT's older CNG buses "
        "emit more.",
    ),
    (
        "cng_pm_g_km",
        "vtt_cr_00544_19_table1.txt",
        "2019",
        BENCH,
        r"0,26 ([\d,]+)$",
        ES,
        "g particles per km",
        1,
        "P",
        "Same row.",
    ),
    (
        "cng_life_cycle_g_mj",
        "directive_2015_652_annex1.txt",
        "2015-04-20",
        "Compressed Natural Gas in a spark ignition engine | 69,3 | 69,3",
        r"engine \| ([\d,]+) \|",
        ES,
        "g CO2e per MJ",
        1,
        "V",
        "EU default for compressed natural gas over its whole life cycle: extraction, transport, "
        "leaks and burning.",
    ),
    (
        "methane_gwp100",
        "ipcc_ar6_wg1_table_7_15.txt",
        "2021",
        "CH4-fossil 82.5 +/- 25.8 29.8 +/- 11",
        r"25\.8 ([\d.]+) \+/-",
        EN,
        "kg CO2e per kg methane",
        1,
        "V",
        "Warming of fossil methane over 100 years.",
    ),
    (
        "battery_production_low_kg_kwh",
        "ivl_c444_battery_production.txt",
        "2019",
        BATTERY_MADE,
        r"between (\d+) and",
        EN,
        "kg CO2e per kWh of battery",
        1,
        "P",
        "IVL 2019, low end, as reported by a news site (which misprints the unit as g).",
    ),
    (
        "battery_production_high_kg_kwh",
        "ivl_c444_battery_production.txt",
        "2019",
        BATTERY_MADE,
        r"and (\d+) gCO2",
        EN,
        "kg CO2e per kWh of battery",
        1,
        "P",
        "IVL 2019, high end.",
    ),
    (
        "renewable_share_2025_pct",
        "ree_ise_2025.txt",
        "2026-03-11",
        "las renovable produjeron el 55,5% de toda la electricidad",
        r"el ([\d,]+)% de toda",
        ES,
        "% of electricity generated",
        1,
        "V",
        "Spain, 2025.",
    ),
    (
        "renewable_share_2030_pct",
        "pniec_2023_2030_boe.txt",
        "2024-09-23",
        "81% de energia renovable en la generacion electrica",
        r"(\d+)% de energia renovable",
        EN,
        "% of electricity generated",
        1,
        "V",
        "Spain's official target for 2030 (PNIEC 2023-2030).",
    ),
    (
        "madrid_no2_limit_ug_m3",
        "madrid_calidad_aire_2025.txt",
        "2026",
        "el valor limite anual de 40 ug/m3",
        r"anual de (\d+) ug/m3",
        EN,
        "ug NO2 per m3, yearly mean",
        1,
        "V",
        "The legal yearly limit; no Madrid station was above it in 2025.",
    ),
    (
        "madrid_no2_highest_2025_ug_m3",
        "madrid_calidad_aire_2025.txt",
        "2026",
        "Plaza Eliptica con 32 ug/m3",
        r"con (\d+) ug/m3",
        EN,
        "ug NO2 per m3, yearly mean",
        1,
        "V",
        "The highest station in 2025 (Plaza Elíptica).",
    ),
    (
        "eu_no2_limit_2030_ug_m3",
        "directive_2024_2881_annex1.txt",
        "2024-11-20",
        "18 times per calendar year Calendar year 20 μg/m3",
        r"Calendar year (\d+) μg/m3",
        EN,
        "ug NO2 per m3, yearly mean",
        1,
        "V",
        "The EU limit that applies from 1 January 2030.",
    ),
    (
        "eib_max_share_pct",
        "eib_loans_page.txt",
        "2026-11-25",
        "We typically cover up to 50% of a project’s total cost with loans starting at €25 million and even lower amounts in some cases.",
        r"up to (\d+)%",
        EN,
        "% of a project's cost",
        1,
        "V",
        "The share of a project's cost the EIB usually lends. Read on the date given; the page is undated.",
    ),
    (
        "eib_tenor_years",
        "eib_project_20220160.txt",
        "2023-10-25",
        "with up to 15 years tenor loan",
        r"up to (\d+) years",
        EN,
        "years",
        1,
        "V",
        "The length of the EIB's 2024 loan to EMT, used as the length of the loan here.",
    ),
    (
        "city_contribution_2025_eur",
        "vivir_emt_cuentas_2025.txt",
        "2026-03-25",
        "La aportación del Consorcio Regional de Transportes de Madrid asciende a 776,8 millones de euros y la del Ayuntamiento alcanza 31,8 millones de euros.",
        r"Ayuntamiento alcanza ([\d,]+) millones",
        ES,
        "EUR",
        1000000,
        "P",
        "What the City Council paid EMT in 2025. Local press reporting the City's release, which could not be opened.",
    ),
    (
        "crtm_payment_2025_eur",
        "vivir_emt_cuentas_2025.txt",
        "2026-03-25",
        "La aportación del Consorcio Regional de Transportes de Madrid asciende a 776,8 millones de euros y la del Ayuntamiento alcanza 31,8 millones de euros.",
        r"asciende a ([\d,]+) millones",
        ES,
        "EUR",
        1000000,
        "P",
        "What the Consorcio Regional de Transportes paid EMT in 2025, from the same press report.",
    ),
    (
        "emt_investment_2027_budget_eur",
        "ecoticias_emt_presupuesto_2027.txt",
        "2026-11-02",
        "destinará 167,2 millones a inversiones, entre ellas la compra de 65 autobuses eléctricos por 34,3 millones de euros",
        r"destinará ([\d,]+) millones",
        ES,
        "EUR",
        1000000,
        "P",
        "Investment in EMT's draft budget for 2027. A news site citing a press release.",
    ),
    (
        "emt_buses_2027_budget",
        "ecoticias_emt_presupuesto_2027.txt",
        "2026-11-02",
        "destinará 167,2 millones a inversiones, entre ellas la compra de 65 autobuses eléctricos por 34,3 millones de euros",
        r"compra de (\d+) autobuses",
        EN,
        "electric buses",
        1,
        "P",
        "Electric buses in EMT's draft budget for 2027.",
    ),
    (
        "region_green_bond_coupon_pct",
        "ultimahora_bono_verde_2026.txt",
        "2026-06-01",
        "con un cupón del 2,976%",
        r"cupón del ([\d,]+)%",
        ES,
        "% a year",
        1,
        "P",
        "What the Madrid region paid on a five-year green bond in 2026. Press; for scale against the loan rate assumed.",
    ),
    (
        "lease_framework_eur",
        "zenobe_vectalia_2026.txt",
        "2026-06-01",
        "The agreement provides for operating leases of up to €120 million over the next three years",
        r"up to €(\d+) million",
        EN,
        "EUR",
        1000000,
        "P",
        "A Spanish operator's lease framework for electric buses and depots. A company press release.",
    ),
    (
        "afif_awarded_2025_eur",
        "cinea_afif_2025.txt",
        "2025-11-17",
        "The total awarded grant for these projects is €600 million",
        r"€(\d+) million",
        EN,
        "EUR",
        1000000,
        "V",
        "The EU's charging-infrastructure grants awarded at the last cut-off; the call is closed.",
    ),
    (
        "social_climate_fleets_eur",
        "moncloa_plan_social_clima_2026.txt",
        "2026-05-25",
        "se incluyen 381,4 millones para la electrificación de flotas de transporte público urbano",
        r"incluyen ([\d,]+) millones",
        ES,
        "EUR",
        1000000,
        "V",
        "For urban bus fleets in all of Spain, 2026-2032, in a draft plan not yet approved.",
    ),
    (
        "prtr_buses_grant_eur",
        "transportes_prtr_2025.txt",
        "2025-09-19",
        "203 millones de euros se concedieron como subvención a 49 ayuntamientos para comprar al menos 837 autobuses eléctricos",
        r"^(\d+) millones",
        EN,
        "EUR",
        1000000,
        "V",
        "Next Generation grants to councils for electric buses; the programme closed at the end of 2025.",
    ),
    (
        "prtr_buses",
        "transportes_prtr_2025.txt",
        "2025-09-19",
        "203 millones de euros se concedieron como subvención a 49 ayuntamientos para comprar al menos 837 autobuses eléctricos",
        r"al menos (\d+) autobuses",
        EN,
        "electric buses",
        1,
        "V",
        "The buses those grants paid for.",
    ),
    (
        "hot_day_range_loss_pct",
        "viana_fons_2024_hvac.txt",
        "2024-06-01",
        "can reduce the driving range by 15%–20% on mild and hot summer days, respectively",
        r"15%.(\d+)%",
        EN,
        "% of the range",
        1,
        "P",
        "Range lost to air conditioning on a hot summer day, modelled for Valencia. One study, read as its abstract.",
    ),
    (
        "cold_day_uplift_pct",
        "cornell_tcat_2025_cold.txt",
        "2025-05-28",
        "nearly 27% more in a broader temperature range",
        r"nearly (\d+)%",
        EN,
        "% more energy",
        1,
        "P",
        "Extra energy between -12 and 10 C, seven buses in Ithaca (United States). A press note on one study; a hilly, colder city.",
    ),
    (
        "battery_soh_warranty_pct",
        "byd_bd11_brochure_2024.txt",
        "2024-05-15",
        "80% SOH warranty as standard",
        r"(\d+)% SOH",
        EN,
        "% of capacity",
        1,
        "P",
        "Capacity guaranteed at the end of the battery warranty. One manufacturer's brochure.",
    ),
    (
        "grid_proposal_days",
        "rd_1183_2020_art13.txt",
        "2020-12-30",
        "a una tensión igual o superior a 1 kV e inferior a 36 kV: treinta días",
        r": (treinta) días",
        WORD,
        "days",
        1,
        "V",
        "The distributor's deadline to answer a connection request at 1 to 36 kV. The paperwork only, not the works.",
    ),
    (
        "blackout_restored_hour",
        "ree_apagon_2025.txt",
        "2025-04-28",
        "by 7:00 AM on 29 April, 99.95% of the demand had been restored",
        r"by (\d+):00 AM",
        EN,
        "hour of 29 April 2025",
        1,
        "V",
        "When 99.95% of demand was back after the blackout of 28 April 2025.",
    ),
    (
        "blackout_start_hour",
        "smartgridsinfo_apagon_2025.txt",
        "2025-04-30",
        "poco después de las 12:30 horas",
        r"las (\d+):30",
        EN,
        "hour of 28 April 2025",
        1,
        "P",
        "The blackout began shortly after half past this hour. Trade press relaying Red Electrica.",
    ),
    (
        "emt_passengers_blackout_day",
        "esdiario_apagon_emt_2025.txt",
        "2025-04-29",
        "con 2 millones de viajeros aproximadamente",
        r"con (\d+) millones de viajeros",
        EN,
        "bus trips",
        1000000,
        "P",
        "EMT's passengers on the day of the blackout, a record. Press reporting the Mayor.",
    ),
    (
        "resale_lot_eur",
        "gobierto_emt_enajenacion_2024.txt",
        "2024-09-18",
        "1.200,00 €",
        r"([\d.,]+) ?€",
        ES,
        "EUR",
        1,
        "P",
        "What EMT was paid for the lot below. Broken vehicles sold for parts: a floor, not the price of a working bus.",
    ),
    (
        "resale_lot_buses",
        "gobierto_emt_enajenacion_2024.txt",
        "2024-09-18",
        "enajenación de dos vehículos de GNC averiados para su uso para piezas de repuesto",
        r"de (dos) vehículos",
        WORD,
        "vehicles",
        1,
        "P",
        "The CNG vehicles in that lot.",
    ),
    (
        "donated_buses_2023",
        "eu_observatory_emt_donation_2023.txt",
        "2023-04-10",
        "deliver 32 second-hand buses donated by the Municipal Transport Company (EMT) to Ukraine",
        r"deliver (\d+) second-hand",
        EN,
        "buses",
        1,
        "V",
        "Old buses EMT gave away in 2023, already fully written off: no income.",
    ),
    (
        "damage_nox_low_eur_kg",
        "ec_handbook_external_costs_2019_table14.txt",
        "2019",
        DAMAGE_ES,
        r"6\.8 ([\d.]+) 5\.1",
        EN,
        "EUR per kg NOx",
        1,
        "P",
        "Spain, NOx from transport in a city, prices of 2016. A national average, not a figure for Madrid.",
    ),
    (
        "damage_nox_high_eur_kg",
        "ec_handbook_external_costs_2019_table14.txt",
        "2019",
        DAMAGE_EU,
        r"10\.9 ([\d.]+) 12\.6",
        EN,
        "EUR per kg NOx",
        1,
        "P",
        "EU28, NOx from transport in a city, prices of 2016. Used as the high end for a dense capital.",
    ),
    (
        "damage_pm_low_eur_kg",
        "ec_handbook_external_costs_2019_table14.txt",
        "2019",
        DAMAGE_ES,
        r"348 (\d+) 46",
        EN,
        "EUR per kg particles",
        1,
        "P",
        "Spain, exhaust particles (PM2.5) from transport in a city, prices of 2016.",
    ),
    (
        "damage_pm_high_eur_kg",
        "ec_handbook_external_costs_2019_table14.txt",
        "2019",
        DAMAGE_ES,
        r"5\.1 (\d+) 112",
        EN,
        "EUR per kg particles",
        1,
        "P",
        "Spain, exhaust particles (PM2.5) in a city of more than 0.5 million people, prices of 2016.",
    ),
]


def squeeze(text):
    return re.sub(r"\s+", " ", text)


def figure(text, written):
    if written == WORD:
        return WORDS[text]
    if written == ES:
        return float(text.replace(".", "").replace(",", "."))
    return float(text.replace(",", ""))


def header(text, key):
    found = re.search(rf"^{key}: (.+)$", text, re.M)
    if found is None:
        raise SystemExit(f"a raw copy has no '{key}:' line")
    return found.group(1).strip()


def quoted_rows(root):
    rows = {}
    for item, name, date, quote, pattern, written, unit, times, tag, note in VALUES:
        raw = (root / RAW / name).read_text(encoding="utf-8")
        if squeeze(quote) not in squeeze(raw):
            raise SystemExit(f"quote for {item} is not in {RAW}/{name}: {quote}")
        found = re.search(pattern, squeeze(quote))
        if found is None:
            raise SystemExit(f"no figure for {item} in its quote: {quote}")
        rows[item] = {
            "item": item,
            "value": figure(found.group(1), written) * times,
            "unit": unit,
            "class": tag,
            "source_name": header(raw, "Source"),
            "source_url": header(raw, "URL"),
            "published_date": date,
            "quote": quote,
            "raw_file": f"{RAW}/{name}",
            "notes": note,
        }
    return rows


def derived(rows, item, value, unit, tag, how, note):
    rows[item] = {
        "item": item,
        "value": value,
        "unit": unit,
        "class": tag,
        "source_name": how,
        "source_url": "",
        "published_date": "",
        "quote": "",
        "raw_file": "",
        "notes": note,
    }


def build(root):
    rows = quoted_rows(root)
    value = {k: r["value"] for k, r in rows.items()}

    factors = read_table(root / FACTORS)
    name = factors.columns[0]
    heat = factors[
        factors[name].astype(str).str.startswith("cng_implied_lower_heating_value")
    ]
    if len(heat) != 1:
        raise SystemExit(f"{FACTORS} has no single row for the heating value of CNG")
    kwh_per_kg = float(heat.iloc[0, 1])
    derived(
        rows,
        "cng_kwh_per_kg",
        kwh_per_kg,
        "kWh per kg CNG (lower heating value)",
        "D",
        "emission_factors.csv, row cng_implied_lower_heating_value (MITECO factors)",
        "Turns a gas price per kWh into a price per kg.",
    )
    derived(
        rows,
        "electricity_eur_kwh",
        (value["electricity_eur_kwh_2025_s1"] + value["electricity_eur_kwh_2025_s2"])
        / 2,
        "EUR per kWh",
        "P",
        "mean of electricity_eur_kwh_2025_s1 and electricity_eur_kwh_2025_s2",
        "The 2025 price used, constant 2025 euros, without VAT.",
    )
    gas = (value["gas_eur_kwh_2025_s1"] + value["gas_eur_kwh_2025_s2"]) / 2
    derived(
        rows,
        "gas_eur_kwh",
        gas,
        "EUR per kWh",
        "P",
        "mean of gas_eur_kwh_2025_s1 and gas_eur_kwh_2025_s2",
        "The 2025 price used, constant 2025 euros, without VAT.",
    )
    derived(
        rows,
        "cng_eur_kg",
        gas * kwh_per_kg,
        "EUR per kg CNG",
        "P",
        "gas_eur_kwh x cng_kwh_per_kg",
        "The gas only; compression and filling stations are not in it.",
    )
    for kind in ("cng", "bev"):
        derived(
            rows,
            f"maintenance_{kind}_eur_km",
            value[f"maintenance_{kind}_eur_year"] / value["maintenance_km_year"],
            "EUR per km",
            "P",
            f"maintenance_{kind}_eur_year / maintenance_km_year",
            "One study, 2018 prices, 12 m bus. Results in the United States are mixed, so this "
            "is a proxy and is shown as one.",
        )
    derived(
        rows,
        "blackout_2025_hours",
        24 - (value["blackout_start_hour"] + 0.5) + value["blackout_restored_hour"],
        "hours",
        "D",
        "from half past blackout_start_hour on 28 April to blackout_restored_hour on 29 April 2025",
        "The longest the blackout lasted anywhere; parts of Madrid had power back that evening.",
    )
    derived(
        rows,
        "resale_eur_per_bus",
        value["resale_lot_eur"] / value["resale_lot_buses"],
        "EUR per bus",
        "P",
        "resale_lot_eur / resale_lot_buses",
        "A floor: broken CNG vehicles sold for parts. No price for a working EMT bus was found.",
    )
    return pd.DataFrame(list(rows.values()), columns=COLUMNS)


def main():
    root = project_root()
    table = build(root)
    write_table(table, root / OUT, index=False)
    print(f"saved {OUT} ({len(table)} rows, {len(VALUES)} read from {RAW})")


if __name__ == "__main__":
    main()
