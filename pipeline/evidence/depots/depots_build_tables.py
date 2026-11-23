"""research-depots: write the depot evidence tables from the saved sources.

Usage (from the project root):
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/depots/depots_build_tables.py

Writes, under pipeline/evidence/tables/ :
    depots.csv                one row per depot (five existing + Las Tablas planned)
    depot_supply_points.csv   EMT's own electricity supply points at each depot, contracted kW
    depot_line_evidence.csv   published line-to-depot pairings
and pipeline/register/assumptions/research-depots.csv .

Every value was read by a person from a file saved under pipeline/evidence/data_raw/depots_* (see
pipeline/evidence/data_raw/depots_fetch_log.csv for URL and access time). Nothing here is computed from
a model. Evidence classes: V verified from the cited source, D derived from source data,
P proxy, A assumption. Downloads are read as data only.
"""

import csv
import os
import re
import sys

from openpyxl import load_workbook

ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
RES = os.path.join(ROOT, "pipeline", "evidence", "tables")
RAW = os.path.join(ROOT, "pipeline", "evidence", "data_raw")
GATE = os.path.join(ROOT, "pipeline", "register", "assumptions")
ACCESSED = "2026-11-14"

U = {
    "syllabus": "https://www.emtmadrid.es/getattachment/176260da-71d6-42d2-ac3b-8fdccbf33556/3-Temario-examen-teorico-31-03-2025.aspx",
    "facilities": "https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Somos/Principales-cifras-(1)?lang=es-ES",
    "carab_118": "https://diario.madrid.es/blog/notas-de-prensa/arranca-la-nueva-estacion-de-carga-electrica-de-emt-madrid-en-carabanchel-que-puede-abastecer-de-energia-a-118-autobuses-a-la-vez/",
    "carab_2023": "https://diario.madrid.es/blog/notas-de-prensa/el-centro-de-operaciones-de-la-emt-en-carabanchel-acelera-su-electrificacion-para-convertirse-en-un-referente-de-infraestructura-sostenible/",
    "carab_2019": "https://diario.madrid.es/blog/notas-de-prensa/borja-carabante-visita-el-centro-de-operaciones-de-la-emt-de-carabanchel/",
    "feder": "https://www.emtmadrid.es/Elementos-Cabecera/Enlaces-Pie-vertical/EMPRESA/Fondos-europeos/Fondos-FEDER/Proyecto-infraestructura-recarga-electrica.aspx",
    "fuen_2025": "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-avanza-en-su-estrategia-de-electrificacion-con-la-nueva-carga-inteligente-para-autobuses/",
    "fuen_2022": "https://diario.madrid.es/blog/notas-de-prensa/la-emt-inicia-un-proyecto-para-instalar-un-sistema-automatico-de-carga-electrica-inteligente/",
    "points_410": "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-pionera-en-extender-la-vida-util-de-las-baterias-de-sus-autobuses-electricos/",
    "sanch_114": "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-instalara-114-pantografos-para-electrificar-el-centro-de-operaciones-de-sanchinarro/",
    "accounts_2025": "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-aprueba-sus-cuentas-anuales-que-arrojan-resultado-positivo-en-2025/",
    "elipa_award": "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-adjudica-la-ejecucion-de-las-obras-del-nuevo-centro-de-operaciones-de-la-elipa/",
    "elipa_close": "https://diario.madrid.es/blog/notas-de-prensa/las-cocheras-de-la-emt-de-la-elipa-echan-el-cierre-para-resurgir-como-el-mayor-centro-de-operaciones-electrico-de-los-autobuses-madrilenos/",
    "tablas_award": "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-adjudica-el-proyecto-para-construir-el-nuevo-centro-de-operaciones-de-las-tablas/",
    "tablas_plan": "https://diario.madrid.es/blog/notas-de-prensa/aprobado-el-plan-que-permitira-la-construccion-del-nuevo-centro-de-operaciones-de-emt-madrid-nuevas-dotaciones-y-zonas-verdes-en-las-tablas/",
    "fleet_450": "https://diario.madrid.es/blog/notas-de-prensa/madrid-alcanza-una-flota-de-450-autobuses-electricos-y-45-lineas-100-electrificadas/",
    "buses_120_tender": "https://diario.madrid.es/blog/notas-de-prensa/emt-madrid-licita-el-suministro-de-120-nuevos-autobuses-electricos-para-2026-y-2027/",
    "buses_120_award": "https://diario.madrid.es/blog/notas-de-prensa/el-ayuntamiento-incorporara-a-la-flota-de-emt-madrid-120-nuevos-autobuses-electricos-de-los-que-30-seran-articulados-por-primera-vez/",
    "place_2025": "https://contrataciondelestado.es/wps/poc?uri=deeplink:detalle_licitacion&idEvl=GwK8w6ZtYg7IGlsa0Wad%2Bw%3D%3D",
    "place_2018": "https://contrataciondelestado.es/wps/poc?uri=deeplink:detalle_licitacion&idEvl=qakzRAPzGVuXQV0WE7lYPw%3D%3D",
    "boe_2013": "https://www.boe.es/boe/dias/2013/10/11/pdfs/BOE-B-2013-37950.pdf",
    "enertic": "https://enertic.org/wp-content/uploads/2025/09/Premio-Enertic-EMT-Madrid.pdf",
    "casadomo": "https://casadomo.com/2011/06/09/centro-de-operaciones-de-emt",
    "construible_2009": "https://construible.es/2009/10/29/el-nuevo-centro-de-operaciones-de-la-emt-de-madrid",
    "emt_lines": "https://datos.emtmadrid.es/dataset/lineas-emt",
    "ide_agreement": "https://www.iberdrola.com/sala-comunicacion/noticias/detalle/i-de-suscriben-acuerdo-para-electrificar-autobuses-urbanos-madrid",
}

BRIEF_2021 = "brief section 4.2 (EMT Resumen Ejecutivo 2021, Infraestructuras, p. 26)"

DEPOT_COLS = [
    "depot_name",
    "status",
    "address",
    "latitude",
    "longitude",
    "geocode_method",
    "buses_2021",
    "lines_2021",
    "chargers_reported",
    "chargers_kind",
    "charger_kw_if_stated",
    "chargers_as_of",
    "chargers_url",
    "chargers_quote",
    "electric_buses_based",
    "electric_buses_url",
    "connection_mw_direct",
    "connection_mw_kind",
    "connection_url",
    "connection_quote",
    "capacity_buses_if_published",
    "notes",
]

ANNEX_REF = "tender 24/141/2, annex 'Puntos de suministro potencias contratadas' (published 2025-02-04)"

DEPOTS = [
    {
        "depot_name": "Carabanchel",
        "status": "active",
        "address": "C/ Ventura Diaz Bernardo, s/n (esq. Avda. de los Poblados), 28054 Madrid [V: EMT syllabus 31 Mar 2025]",
        "latitude": "40.371920",
        "longitude": "-3.724516",
        "geocode_method": "D: centre of OpenStreetMap polygon relation/1519753 'EMT - Deposito de Carabanchel' (277 x 284 m), found within 700 m of the map link on EMT's facilities page; reverse geocode gives Buenavista, Carabanchel, Madrid, 28054 (postcode matches the syllabus address)",
        "buses_2021": "458",
        "lines_2021": "51",
        "chargers_reported": "320",
        "chargers_kind": "mixed (230 inverted pantograph + 90 plug)",
        "charger_kw_if_stated": "100 kW per pantograph (52 points, phase 2); 100-120 kW plug chargers (phase 1); 40 chargers of 360 kW feed the 118 phase-3 pantographs (360 kW to one or 120 kW to three)",
        "chargers_as_of": "2025-12 (end state of the four phases; 260 points verified in service on 2024-03-18)",
        "chargers_url": U["carab_118"],
        "chargers_quote": "un total de 320 puntos de recarga: 230 por el sistema de pantógrafo invertido y 90 por enchufe",
        "electric_buses_based": "not_found",
        "electric_buses_url": "",
        "connection_mw_direct": "17.3",
        "connection_mw_kind": "grid connection: contracted access power, sum of three supply points (15.0 MW on the two electric-bus supply points + 2.3 MW general supply)",
        "connection_url": U["place_2025"],
        "connection_quote": "Annex rows: EC Carabanchel P6 2300; EC Carabanchel Buses Electricos 7500; Buses Electricos 2 P6 7500 (kW)",
        "capacity_buses_if_published": "not_found",
        "notes": "Chargers: 260 points in service on 18 Mar 2024 [V]; phase 4 = 60 more pantographs, works booked in 2025 accounts [V]; EMT total of 250 pantographs on 16 Dec 2025 = 230 here + 20 at Fuencarral [D]. EMT's Sept 2025 award file says 329 points incl. 234 pantographs (same project, older count of 95 plug points). 2026 budget adds 27 pantograph points. Connection: EMT's FEDER page says the centre's power was raised by 15,000 kW through two new underground medium-voltage lines of 7,500 kW each [V]; transformers 5 MVA (phase 2) + 10 MVA (phase 3), distribution centre 20 MVA [V, press notes 2023 and 2024]. Distributor i-DE (Iberdrola) [V: BOE-B-2013-37950]. Metered hourly maximum on the first electric-bus supply point, Aug 2023-Jul 2024: 7,264 kW, 10.5 GWh in the year [D: tender load curves]. Electric buses based: no published count; proxy = 36 fully electric lines with 325 peak buses on 31 Dec 2025 [P: ze_lines_2025.csv x depot listing]. 30 articulated e-buses for line 34 assigned here for 2026-27 [V]. 453 buses and 48 lines based here in Sept 2019 [V, press note]. 2021 counts from "
        + BRIEF_2021
        + ".",
    },
    {
        "depot_name": "Fuencarral",
        "status": "active (closure announced for the Madrid Nuevo Norte development; to be replaced by Las Tablas; hosts La Elipa's fleet since March 2022)",
        "address": "C/ Mauricio Legendre 42, 28046 Madrid [V: EMT syllabus 31 Mar 2025]",
        "latitude": "40.479401",
        "longitude": "-3.682288",
        "geocode_method": "D: centre of OpenStreetMap polygon way/31719863 'EMT - Deposito de Fuencarral' (276 x 791 m); reverse geocode gives Calle de Mauricio Legendre, Castilla, Chamartin, Madrid, 28046 (matches the syllabus address; the site is administratively in Chamartin district)",
        "buses_2021": "486",
        "lines_2021": "41",
        "chargers_reported": "20",
        "chargers_kind": "inverted pantograph (smart-charging bay); plug chargers also exist, count not published",
        "charger_kw_if_stated": "up to 180 kW per point (2022 project note); up to 2,000 kW managed across the bay (EMT award file, Sept 2025)",
        "chargers_as_of": "2025-03-18",
        "chargers_url": U["fuen_2025"],
        "chargers_quote": "100 % automatizado, de un total de 20 autobuses eléctricos conectados",
        "electric_buses_based": "not_found",
        "electric_buses_url": "",
        "connection_mw_direct": "7.75",
        "connection_mw_kind": "grid connection: contracted access power, sum of three supply points (EC Fuencarral 5.3 MW + EC Fuencarral Norte 2.0 MW + Fuencarral Eficiencia 0.451 MW)",
        "connection_url": U["place_2025"],
        "connection_quote": "Annex rows: EC Fuencarral P6 5300; EC Fuencarral Norte P6 2000; Fuencarral Eficiencia P6 451 (kW)",
        "capacity_buses_if_published": "not_found",
        "notes": "Plug chargers: EMT reported 160 plug points in total on 16 Dec 2025 across four centres; minus Carabanchel 90, Sanchinarro 20, Entrevias 10 leaves about 40 here [D residual, not published per depot], so about 60 points in all. A 1 MWh / 500 kW second-life battery container supports the charging bay [V, 16 Dec 2025]. Contracted power was 1.56 MW in 2018 and 2.0 MW in 2013 on the main supply point [V, earlier tenders]. Metered hourly maximum Mar-Jul 2024: 4,462 kW on the main supply point and 1,214 kW on Fuencarral Norte at night [D]. Distributor i-DE (Iberdrola) [V: BOE-B-2013-37950]. Since March 2022 the centre also houses La Elipa's 315 buses and 36 day lines [V]. Electric buses based: no published count; proxy = 7 fully electric lines with 73 peak buses on 31 Dec 2025 [P]. 40 Mercedes eCitaro assigned here for 2026-27 [V]. No closure date published. 2021 counts from "
        + BRIEF_2021
        + ".",
    },
    {
        "depot_name": "La Elipa",
        "status": "closed for rebuild since 7 March 2022; not operating in 2025; works awarded 30 Sep 2026 with a 32-month limit",
        "address": "Avenida de las Trece Rosas 3, 28017 Madrid [V: EMT syllabus 31 Mar 2025]",
        "latitude": "40.420265",
        "longitude": "-3.649686",
        "geocode_method": "D: centre of OpenStreetMap polygon way/48545911 'EMT - Deposito de La Elipa' (188 x 371 m); reverse geocode gives Avenida de las Trece Rosas, La Elipa, Ciudad Lineal, Madrid, 28017 (matches the syllabus address)",
        "buses_2021": "314",
        "lines_2021": "36",
        "chargers_reported": "0 in service (318 planned)",
        "chargers_kind": "inverted pantograph (planned)",
        "charger_kw_if_stated": "not stated",
        "chargers_as_of": "2026-09-30",
        "chargers_url": U["elipa_award"],
        "chargers_quote": "la instalación de 318 pantógrafos invertidos",
        "electric_buses_based": "0",
        "electric_buses_url": U["elipa_close"],
        "connection_mw_direct": "20",
        "connection_mw_kind": "planned: on-site electrical substation of up to 20 MW in the new depot",
        "connection_url": U["elipa_award"],
        "connection_quote": "contará con una subestación eléctrica de hasta 20 MW",
        "capacity_buses_if_published": "318 (planned, 20 of them articulated)",
        "notes": "The brief lists La Elipa among the five centres, but the site has held no buses since 7 Mar 2022: its 315 buses and 36 day lines moved to Fuencarral; five night lines and the Canada Real special service moved to Entrevias [V]. Today's only supply point is a provisional 43.64 kW low-voltage one (CUPS prefix ES0022 = UFD) [V/D: tender annex]. New depot: 318 e-buses, 318 pantographs, 4,732 solar panels (over 2 MW), substation up to 20 MW; awarded for 112.1 million euros to OHLA-Seranco; 5 + 24 + 3 months, so opening about mid-2029 if signed in late 2026 [D]. A 2019 trade article quoted a 40 MW substation for an earlier design [secondary, superseded]. 2021 counts from "
        + BRIEF_2021
        + ".",
    },
    {
        "depot_name": "Entrevías",
        "status": "active",
        "address": "Avenida de Santa Catalina 11, 28053 Madrid [V: EMT syllabus 31 Mar 2025]",
        "latitude": "40.374508",
        "longitude": "-3.676009",
        "geocode_method": "D: centre of OpenStreetMap polygon way/28816296 'Centro de operaciones de Entrevias', operator EMT Madrid (270 x 343 m); reverse geocode gives Avenida de Santa Catalina, Entrevias, Puente de Vallecas, Madrid, 28053 (matches the syllabus address)",
        "buses_2021": "399",
        "lines_2021": "42",
        "chargers_reported": "10",
        "chargers_kind": "plug",
        "charger_kw_if_stated": "not stated",
        "chargers_as_of": "2025-12-31",
        "chargers_url": U["accounts_2025"],
        "chargers_quote": "la instalación de diez cargadores para autobuses eléctricos en Entrevías (263.333 euros)",
        "electric_buses_based": "0 battery-electric (10 hydrogen fuel-cell buses refuel here)",
        "electric_buses_url": U["fleet_450"],
        "connection_mw_direct": "2.65",
        "connection_mw_kind": "grid connection: contracted access power, sum of two supply points (EC Entrevias 2.2 MW + Entrevias Eficiencia 0.451 MW); unchanged since 2018, so it is the pre-electrification level",
        "connection_url": U["place_2025"],
        "connection_quote": "Annex rows: EC Entrevias P6 2200; Entrevias Eficiencia P6 451 (kW)",
        "capacity_buses_if_published": "not_found",
        "notes": "Hydrogen station on site (electrolyser of about 18 kg H2 per hour, 2,780 solar panels) serves the ten hydrogen buses [V]. A municipal slide lists the ten chargers as '10 cargadores H2', i.e. for the plug-in hydrogen buses [secondary]. No fully battery-electric line is based here on 31 Dec 2025; line 145 (hydrogen, 8 peak buses) is [P]. Metered hourly maximum Aug 2023-Jul 2024: 1,666 kW at 23:00 (non-charging load) [D]. Distributor UFD (Naturgy) [D: CUPS prefix ES0022]. No electrification works for this centre found in 2026 press or budget notes. 2021 counts from "
        + BRIEF_2021
        + ".",
    },
    {
        "depot_name": "Sanchinarro",
        "status": "active",
        "address": "Avenida Niceto Alcala Zamora 4, 28050 Madrid [V: EMT syllabus 31 Mar 2025]",
        "latitude": "40.483769",
        "longitude": "-3.646270",
        "geocode_method": "D: OpenStreetMap building 'EMT - Cocheras de Sanchinarro, 4, Avenida de Niceto Alcala Zamora' returned by Nominatim; reverse geocode gives Valdefuentes, Hortaleza, Madrid (OSM postcode 28033, syllabus says 28050; same street and number)",
        "buses_2021": "438",
        "lines_2021": "49",
        "chargers_reported": "20 in service (114 inverted pantographs contracted March 2026)",
        "chargers_kind": "plug (in service); inverted pantograph (contracted, not built)",
        "charger_kw_if_stated": "not stated",
        "chargers_as_of": "2026-03-29",
        "chargers_url": U["sanch_114"],
        "chargers_quote": "sólo contaba con 20 puntos de recarga eléctrica por enchufe",
        "electric_buses_based": "not_found",
        "electric_buses_url": "",
        "connection_mw_direct": "3.235",
        "connection_mw_kind": "grid connection: contracted access power, sum of two supply points (EC Sanchinarro 2.3 MW + Sanchinarro Eficiencia 0.935 MW). Planned: new main connection of 8 MW plus a 5 MW backup",
        "connection_url": U["place_2025"],
        "connection_quote": "Annex rows: EC Sanchinarro P6 2300; Sanchinarro Eficiencia P6 935 (kW)",
        "capacity_buses_if_published": "more than 400 (secondary: 2011 trade article)",
        "notes": "Planned connection [V, press note 29 Mar 2026, "
        + U["sanch_114"]
        + "]: 'una acometida principal con una potencia de 8 megavatios (MW), complementada por un suministro de respaldo de 5 MW', from two different substations; the backup is not additive. Contract awarded to Seranco for 12.58 million euros, 12 months of works after the building licence, so in service 2027 at the earliest [D]. Metered hourly maximum Aug 2023-Jul 2024: 2,139 kW at 23:00, mostly gas compression at night [D]. Distributor UFD (Naturgy) [D: CUPS prefix ES0022]. Electric buses based: no published count; proxy = 2 fully electric lines (87, 101) with 11 peak buses on 31 Dec 2025 [P]. 50 Irizar ieBus assigned here for 2026-27 [V]. Site of 58,000 m2, opened 2010 as a gas-only depot [V, 2009 press]. 2021 counts from "
        + BRIEF_2021
        + ".",
    },
    {
        "depot_name": "Las Tablas",
        "status": "planned (design contract awarded 28 Mar 2026; not built; no buses in 2025)",
        "address": "Parcel of about 95,000 m2 with its main access on the M-603 (Carretera de Fuencarral a Alcobendas), Las Tablas, Fuencarral-El Pardo, Madrid; no street number published",
        "latitude": "40.5160",
        "longitude": "-3.6740",
        "geocode_method": "P: approximate point, good to about 500 m. Placed from the published boundary of the planning area (M-40 to the north and north-east, M-603 to the south-east, artillery school block to the south-west); reverse geocode gives Carretera de Fuencarral a Alcobendas, El Goloso, Fuencarral-El Pardo, Madrid",
        "buses_2021": "",
        "lines_2021": "",
        "chargers_reported": "0 (planned, count not published)",
        "chargers_kind": "planned; charging installation carried by the parking canopy",
        "charger_kw_if_stated": "not stated",
        "chargers_as_of": "2026-03-28",
        "chargers_url": U["tablas_award"],
        "chargers_quote": "sustentará la instalación para la recarga eléctrica de los autobuses de EMT Madrid",
        "electric_buses_based": "0",
        "electric_buses_url": U["tablas_award"],
        "connection_mw_direct": "not_found",
        "connection_mw_kind": "planned: the design contract includes the project of a substation and a high-voltage line; no MW published",
        "connection_url": U["tablas_award"],
        "connection_quote": "la redacción del proyecto de la subestación y la línea de alta tensión eléctrica",
        "capacity_buses_if_published": "620 (planned; 650 in the Sept 2024 plan note, 680 in an EMT file of Sept 2025)",
        "notes": "Not in the mandatory files. Replaces Fuencarral, which closes for Madrid Nuevo Norte [V]. Timeline: special plan approved 24 Sep 2024; design awarded 28 Mar 2026 with 12 months (3 basic design + 5 construction design + 4 licence); works tender, start and opening dates not published. See las_tablas.md.",
    },
]

SUPPLY_COLS = [
    "depot_name",
    "supply_point_name",
    "cups",
    "distributor",
    "distributor_evidence",
    "tariff",
    "p1_kw",
    "p2_kw",
    "p3_kw",
    "p4_kw",
    "p5_kw",
    "p6_kw",
    "max_contracted_kw",
    "as_of",
    "source_url",
    "source_ref",
    "metered_hourly_max_kw",
    "metered_hourly_max_23h_06h_kw",
    "metered_period",
    "metered_energy_kwh",
    "class",
    "notes",
]

# CUPS -> depot for the 2025 annex (names as printed in the annex)
ANNEX_CUPS = {
    "ES0021000016799160NA": ("Carabanchel", "general supply of the centre"),
    "ES0021000040157808VN": (
        "Carabanchel",
        "electric-bus charging supply 1 (one of the two 7,500 kW medium-voltage lines)",
    ),
    "ES0021000040157811VS": (
        "Carabanchel",
        "electric-bus charging supply 2; no load curve published for it",
    ),
    "ES0021000012940077XK": ("Fuencarral", "main supply of the centre"),
    "ES0021000039632576CP": (
        "Fuencarral",
        "supply at C/ Viejas 1, north end of the site; metered from Feb 2024; 2,000 kW equals the power EMT quotes for the smart-charging bay (link inferred, not stated)",
    ),
    "ES0021000005094526JT": (
        "Fuencarral",
        "secondary supply at C/ Mauricio Legendre 42",
    ),
    "ES0022000009127265AR": ("Entrevías", "main supply of the centre"),
    "ES0022000005731281BJ": ("Entrevías", "secondary supply"),
    "ES0022000008862658KD": ("Sanchinarro", "main supply of the centre"),
    "ES0022000008872698CK": ("Sanchinarro", "secondary supply"),
    "ES0022000001410462JC": (
        "La Elipa",
        "provisional low-voltage supply of the closed site (C/ San Lamberto 2)",
    ),
}

OLDER = [
    # depot, name, cups, tariff, p1..p6, as_of, url, ref, notes
    (
        "Fuencarral",
        "EC Fuencarral",
        "ES0021000012940077XK",
        "6.1A",
        [300, 800, 800, 800, 800, 1560],
        "2018-09-24",
        U["place_2018"],
        "tender 18/118/2, technical specification, supply-point table, Lote 1",
        "estimated use 4,011,858 kWh per year",
    ),
    (
        "Carabanchel",
        "EC Carabanchel",
        "ES0021000016799160NA",
        "6.1A",
        [900, 1000, 1000, 1000, 1000, 1700],
        "2018-09-24",
        U["place_2018"],
        "tender 18/118/2, technical specification, supply-point table, Lote 2",
        "estimated use 2,126,500 kWh per year",
    ),
    (
        "Entrevías",
        "EC Entrevias",
        "ES0022000009127265AR",
        "6.1A",
        [1000, 1000, 1000, 1000, 1000, 2200],
        "2018-09-24",
        U["place_2018"],
        "tender 18/118/2, technical specification, supply-point table, Lote 3",
        "estimated use 2,179,374 kWh per year",
    ),
    (
        "Fuencarral",
        "Centro de Operaciones de Fuencarral",
        "ES0021000012940077XK",
        "high voltage, 20,000 V",
        [2000, 2000, 2000, 2000, 2000, 2000],
        "2013-10-11",
        U["boe_2013"],
        "BOE-B-2013-37950, Lote 1",
        "'Potencia Actual contratada: P1=P2=P3=P4=P5=P6= 2.000 Kw'; 'Sociedad Distribuidora: Iberdrola Distribución, S.A.U.'",
    ),
    (
        "Carabanchel",
        "Centro de Operaciones de Carabanchel",
        "ES0021000016799160NA",
        "high voltage, 15,000 V",
        [800, 800, 800, 800, 800, 800],
        "2013-10-11",
        U["boe_2013"],
        "BOE-B-2013-37950, Lote 2",
        "'Potencia contratada: P1=P2=P3=P4=P5=P6=800 KW'; 'Sociedad Distribuidora: Iberdrola Distribución, S.A.U.'",
    ),
]

CODE = {
    "62825": "Fuencarral",
    "62835": "Carabanchel",
    "62845": "La Elipa",
    "62865": "Entrevías",
    "62875": "Sanchinarro",
}

ASSUMPTIONS = [
    [
        "depot_coordinates (five existing depots)",
        "OSM site-polygon centres: Carabanchel 40.371920,-3.724516; Fuencarral 40.479401,-3.682288; La Elipa 40.420265,-3.649686; Entrevias 40.374508,-3.676009; Sanchinarro 40.483769,-3.646270",
        "D",
        U["syllabus"],
        "Depot points drive the empty-running distances in the allocation",
        "Move each point by 300 m (gate position vs polygon centre) and re-run the allocation",
        "M8",
        "ready",
    ],
    [
        "las_tablas_coordinates",
        "40.5160, -3.6740, good to about 500 m",
        "P",
        U["tablas_plan"],
        "Only used in the Las Tablas what-if",
        "Shift 500 m along the M-603",
        "M16",
        "ready, approximate",
    ],
    [
        "distributor_per_depot",
        "Carabanchel and Fuencarral: i-DE (stated in BOE 2013). Entrevias, Sanchinarro, La Elipa: UFD (CUPS prefix ES0022 on EMT's own supply points). Las Tablas: not established",
        "V for i-DE pair; D for UFD trio; A for Las Tablas",
        U["place_2025"],
        "Decides which capacity map is relevant to each depot",
        "For Las Tablas show both networks",
        "M10",
        "ready",
    ],
    [
        "connection_mw_current (contracted access power, Feb 2025)",
        "Carabanchel 17.3 (15.0 for e-bus charging); Fuencarral 7.75; Entrevias 2.65; Sanchinarro 3.235; La Elipa 0.04 (closed)",
        "V (values); A (reading contracted power as the usable connection limit)",
        U["place_2025"],
        "This is direct evidence for connection_mw_estimate and the Ready / Upgrade / Critical flag; contracted power can be raised without new works up to the line rating, which is not published except at Carabanchel (2 x 7.5 MW lines)",
        "Low / base / high per depot in depot_findings.md",
        "M10",
        "ready",
    ],
    [
        "connection_mw_planned",
        "Sanchinarro 8 MW main + 5 MW backup (not additive), in service 2027 at the earliest; La Elipa substation up to 20 MW, about mid-2029; Las Tablas substation and high-voltage line, MW not published",
        "V (announced figures); A (in-service years)",
        U["sanch_114"],
        "Sets when each depot's limit steps up in the roadmap years",
        "Slip each date by one year",
        "M10, M11",
        "ready",
    ],
    [
        "non_charging_night_load",
        "Metered hourly maxima Aug 2023-Jul 2024: Carabanchel general supply 1.80 MW; Fuencarral main 4.46 MW (Mar-Jul 2024 only); Sanchinarro 2.14 MW; Entrevias 1.67 MW; all peak at about 23:00",
        "D",
        U["place_2025"],
        "Part of the contracted power is already used at night by gas compression and site loads; headroom for charging is smaller than the contract, but this load falls as gas buses retire",
        "Subtract 0 %, 50 % and 100 % of the metered base load from the connection",
        "M9, M10, M20",
        "ready, supplementary",
    ],
    [
        "load_curve_unit",
        "ACTIVA_IMPORTACION read as kWh per hour (= average kW); rows are hourly (8,784 per supply point) despite the file name",
        "A",
        U["place_2025"],
        "All metered maxima depend on it",
        "Under the other reading (x4) most supply points would exceed their contract, which EMT's own tender does not report",
        "M9",
        "ready",
    ],
    [
        "simultaneity_factor_evidence",
        "0.58 = 15.0 MW contracted for e-bus charging / (260 points x 100 kW) at Carabanchel in 2024; 0.47 with the 320-point end state; suggested range 0.45-0.60",
        "D",
        U["place_2025"],
        "The team's main connection method is chargers x 100 kW x simultaneity",
        "Sweep 0.45, 0.58, 0.70, 1.00",
        "M10, M15",
        "ready",
    ],
    [
        "charging_shape_evidence",
        "Carabanchel e-bus supply, hourly means Aug 2023-Jul 2024: 70 % of energy falls in 23:00-06:00; mean in window 2.87 MW, highest mean hour 4.21 MW (01:00), highest single hour 7.26 MW",
        "D",
        U["place_2025"],
        "Real charging is front-loaded and starts before 23:00; supports showing unmanaged and managed curves",
        "Compare the simulated depot curve with this shape",
        "M9, M20",
        "ready, supplementary",
    ],
    [
        "chargers_carabanchel",
        "320 (230 pantograph + 90 plug); alternative count 329 (234 + 95)",
        "D",
        U["carab_118"],
        "Input to chargers x 100 kW x simultaneity",
        "Use 260, 320, 329, 347 (with the 27 budgeted for 2026)",
        "M10",
        "ready",
    ],
    [
        "chargers_fuencarral_plug_residual",
        "about 40 plug points (160 EMT total - 90 - 20 - 10); range 35-40; total about 60 with the 20 pantographs",
        "D with A (per-depot split not published)",
        U["points_410"],
        "Fuencarral's charger count is otherwise only the 20 pantographs",
        "Use 20 and 60",
        "M10",
        "ready, weak",
    ],
    [
        "emt_charge_point_total_conflict",
        "410 points (250 pantograph + 160 plug) on 16 Dec 2025 vs 313 points (250 pantograph) on 29 Mar 2026",
        "V (both statements)",
        U["sanch_114"],
        "The two official totals disagree on plug points (160 vs 63); pantograph count agrees",
        "Use pantograph counts as firm, plug counts as a range",
        "M10",
        "open",
    ],
    [
        "la_elipa_status",
        "No buses since 7 Mar 2022; 315 buses and 36 day lines operate from Fuencarral; reopening about mid-2029 as a 318-bus all-electric depot",
        "V (closure, capacity, 32 months); D (opening date)",
        U["elipa_award"],
        "File 3 must carry a La Elipa row, but in 2025 its lines run from Fuencarral; the allocation and the conversion year must say which reading is used",
        "Run the allocation with four active depots plus La Elipa from 2029, and with five",
        "M8, M10, M11",
        "decision needed",
    ],
    [
        "fuencarral_closure_year",
        "Not published. Assumed in service until Las Tablas opens",
        "A",
        U["tablas_award"],
        "Investing in chargers at a depot due to close is a stranded-cost risk",
        "Close Fuencarral in 2030 or 2032 in the what-if",
        "M11, M16",
        "open",
    ],
    [
        "las_tablas_opening_year",
        "Not published. Earliest plausible 2030: design until about spring 2027, then works tender and a build of 24-32 months by analogy with La Elipa",
        "A",
        U["tablas_award"],
        "Decides whether Las Tablas can help before the 2030 target",
        "2030, 2031, 2032",
        "M16",
        "open",
    ],
    [
        "las_tablas_capacity",
        "620 buses (latest official note); 650 and 680 in earlier documents",
        "V",
        U["tablas_award"],
        "Size of the what-if",
        "620-680",
        "M16",
        "ready",
    ],
    [
        "emt_depot_code_decode",
        "linesemt.csv column depo: 62825 Fuencarral, 62835 Carabanchel, 62845 La Elipa, 62865 Entrevias, 62875 Sanchinarro",
        "D",
        U["emt_lines"],
        "Turns EMT's own coded line file into a line-to-depot check for 234 timetable lines",
        "Anchors: line 34 = Carabanchel (press); N6, N7, N8, N9, N25 and SE718 moved 62845 -> 62865 as the La Elipa closure note describes; Wikipedia agrees on 205 of 205 lines",
        "M8",
        "ready",
    ],
    [
        "electric_buses_based_proxy",
        "Peak buses on fully electric lines, 31 Dec 2025: Carabanchel 325 (36 lines), Fuencarral 73 (7), Sanchinarro 11 (2), Entrevias 0 (+8 on the hydrogen line); total 409 of 456 e-buses",
        "P",
        U["emt_lines"],
        "No published split of electric buses by depot",
        "Add 10 % spares",
        "M10, M12",
        "ready",
    ],
    [
        "nearest_node_spare_capacity",
        "See grid_nodes.csv; published values are indicative and non-binding",
        "P",
        "https://www.cnmc.es/prensa/mapas-capacidad-redes-electricas-20260415",
        "Alternative connection hypothesis",
        "Use the serving distributor's nearest substation, medium-voltage busbars only",
        "M10, M15",
        "ready",
    ],
    [
        "depot_capacity_proxy",
        "No design capacity published for Carabanchel, Fuencarral, Entrevias; Sanchinarro 'more than 400' (secondary); La Elipa 318 and Las Tablas 620 (planned)",
        "P / V",
        U["casadomo"],
        "Capacity caps in the allocation use the 2021 counts instead",
        "Scale the 2021 weights by +/-10 %",
        "M8",
        "ready",
    ],
]


TAG_ORDER = "VDPA"
LINE_TAGS = {
    "official": "V: the cited press note names the depot",
    "official (EMT open data; code-to-depot key derived, see assumptions)": "D: depot code as published in EMT's linesemt.csv; the code-to-depot key is derived (see the depots assumptions)",
    "secondary": "P: Spanish Wikipedia infobox (crowd-sourced)",
}


def depot_tag(d):
    """Evidence tag of one depots.csv row: the weakest of the tags written in its cells."""
    tags = set()
    for c in DEPOT_COLS:
        v = str(d[c])
        tags |= set(re.findall(r"\[(V|D|P|A)(?=[:,;\] ])", v))
        tags |= set(re.findall(r"^(V|D|P|A):", v))
    if not tags:
        return "A: no evidence tag is written in this row"
    return (
        "%s: weakest of the tags written in this row (address, geocode_method, notes)"
        % max(tags, key=TAG_ORDER.index)
    )


def w_csv(path, header, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(
        "wrote %s : %d rows"
        % (os.path.relpath(path, ROOT).replace("\\", "/"), len(rows))
    )


def build_supply():
    metered = {}
    p = os.path.join(RES, "depot_load_curve_summary.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                metered[r["cups"]] = r
    rows = []
    wb = load_workbook(
        os.path.join(
            RAW, "depots_tenders", "place_24_141_2_anexo_potencias_contratadas.xlsx"
        ),
        read_only=True,
        data_only=True,
    )
    found = set()
    for i, row in enumerate(wb.worksheets[0].iter_rows(values_only=True), start=1):
        if i == 1 or not row or row[4] is None:
            continue
        cups = str(row[4]).strip()
        if cups not in ANNEX_CUPS:
            continue
        found.add(cups)
        depot, what = ANNEX_CUPS[cups]
        pw = [float(v) for v in row[6:12]]
        dist = "i-DE (Iberdrola)" if cups.startswith("ES0021") else "UFD (Naturgy)"
        ev = (
            "V: BOE-B-2013-37950 names Iberdrola Distribucion for this centre's CUPS ES0021..."
            if cups.startswith("ES0021")
            else "D: CUPS prefix ES0022 is the Union Fenosa Distribucion code; UFD substations are the nearest to the site"
        )
        m = metered.get(cups)
        rows.append(
            [depot, str(row[1]).strip(), cups, dist, ev, str(row[5]).strip()]
            + ["%g" % v for v in pw]
            + [
                "%g" % max(pw),
                "2025-02-04",
                U["place_2025"],
                ANNEX_REF,
                m["raw_max_value"] if m else "",
                m["raw_max_23h_06h"] if m else "",
                ("%s to %s" % (m["first_day"], m["last_day"]))
                if m
                else "no load curve published",
                m["raw_sum_value"] if m else "",
                "V (contract values); D (metered values)",
                what,
            ]
        )
    missing = set(ANNEX_CUPS) - found
    if missing:
        print("WARNING: CUPS not found in annex:", missing)
    for depot, name, cups, tariff, pw, as_of, url, ref, note in OLDER:
        rows.append(
            [
                depot,
                name,
                cups,
                "i-DE (Iberdrola)" if cups.startswith("ES0021") else "UFD (Naturgy)",
                "as above",
                tariff,
            ]
            + ["%g" % v for v in pw]
            + [
                "%g" % max(pw),
                as_of,
                url,
                ref,
                "",
                "",
                "",
                "",
                "V",
                "historical: " + note,
            ]
        )
    order = {
        "Carabanchel": 0,
        "Fuencarral": 1,
        "La Elipa": 2,
        "Entrevías": 3,
        "Sanchinarro": 4,
    }
    rows.sort(key=lambda r: (order[r[0]], r[13] != "2025-02-04", -float(r[12])))
    w_csv(os.path.join(RES, "depot_supply_points.csv"), SUPPLY_COLS, rows)
    tot = {}
    for r in rows:
        if r[13] == "2025-02-04":
            tot[r[0]] = tot.get(r[0], 0.0) + float(r[12])
    print(
        "   contracted kW by depot (sum of max period, Feb 2025 annex):",
        {k: round(v, 1) for k, v in tot.items()},
    )


def build_lines():
    rows = [
        [
            "34",
            "Carabanchel",
            U["buses_120_tender"],
            "se asignarán al Centro de Operaciones de EMT Madrid en Carabanchel y prestarán servicio en la línea 34",
            "2025-12-03",
            "official",
        ],
        [
            "34",
            "Carabanchel",
            U["buses_120_award"],
            "al Centro de Operaciones de Carabanchel, concretamente a la flota de la línea 34 (Cibeles-Las Águilas)",
            "2026-03-30",
            "official",
        ],
        [
            "La Elipa day lines (36 lines, not named in the note)",
            "Fuencarral",
            U["elipa_close"],
            "todas las líneas de La Elipa tendrán como base de operaciones el centro de Fuencarral",
            "2022-03-07",
            "official",
        ],
        [
            "La Elipa night lines (5, not named) and special service to Cañada Real",
            "Entrevías",
            U["elipa_close"],
            "exceptuando las cinco líneas nocturnas y el Servicio Especial a la Cañada Real",
            "2022-03-07",
            "official",
        ],
    ]
    n_official_named = 2
    # EMT open data: one depot code per line (official file, code decoded by us)
    with open(
        os.path.join(RES, "lines_depot_codes.csv"), encoding="utf-8-sig", newline=""
    ) as f:
        codes = [r for r in csv.DictReader(f)]
    n_code = 0
    for r in codes:
        if r.get("in_gtfs_tue_wed") != "True":
            continue
        depot = CODE.get(r["depo_latest"])
        if not depot:
            continue
        extra = ""
        if "|" in r["depo_all"]:
            extra = "; earlier codes " + r["depo_all"]
        if depot == "La Elipa":
            extra += "; La Elipa code, fleet housed at Fuencarral since March 2022"
        rows.append(
            [
                r["label"],
                depot,
                U["emt_lines"],
                "linesemt.csv line=%s depo=%s%s" % (r["line"], r["depo_latest"], extra),
                r["latest_dateIni"][:10],
                "official (EMT open data; code-to-depot key derived, see assumptions)",
            ]
        )
        n_code += 1
    # Spanish Wikipedia infobox (secondary), collected by the fleet research step
    n_wiki = 0
    with open(
        os.path.join(RES, "wikipedia_line_infobox.csv"),
        encoding="utf-8-sig",
        newline="",
    ) as f:
        for r in csv.DictReader(f):
            dep = (r.get("depot_field") or "").strip()
            if not dep:
                continue
            name = dep.replace("C.O.", "").strip()
            rows.append(
                [
                    r["line_id"],
                    name,
                    r["url"],
                    "infobox: depósitos=%s" % dep,
                    r["last_edit"],
                    "secondary",
                ]
            )
            n_wiki += 1
    w_csv(
        os.path.join(RES, "depot_line_evidence.csv"),
        [
            "line_id",
            "depot_name",
            "source_url",
            "quote",
            "date",
            "reliability",
            "class",
        ],
        [r + [LINE_TAGS[r[5]]] for r in rows],
    )
    print(
        "   official named pairings: %d; official group statements: 2; EMT coded lines: %d; Wikipedia lines: %d"
        % (n_official_named, n_code, n_wiki)
    )


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.makedirs(RES, exist_ok=True)
    os.makedirs(GATE, exist_ok=True)
    w_csv(
        os.path.join(RES, "depots.csv"),
        DEPOT_COLS + ["class"],
        [[d[c] for c in DEPOT_COLS] + [depot_tag(d)] for d in DEPOTS],
    )
    build_supply()
    build_lines()
    w_csv(
        os.path.join(GATE, "research-depots.csv"),
        [
            "variable",
            "value_or_range",
            "class",
            "evidence_url",
            "why_it_matters",
            "sensitivity_check",
            "model",
            "status",
        ],
        ASSUMPTIONS,
    )
    for d in DEPOTS:
        for c in ("chargers_quote", "connection_quote"):
            n = len(d[c].split())
            if n >= 20 and not d[c].startswith("Annex"):
                print("WARNING quote of %d words: %s / %s" % (n, d["depot_name"], c))


if __name__ == "__main__":
    main()
