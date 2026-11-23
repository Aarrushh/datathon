"""Write the research-peers evidence tables from the values checked on 2026-11-14.
Label: research-peers.

Usage:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/peers/peers_build_tables.py

Writes:
    pipeline/evidence/data_raw/SOURCES_peers.csv
    pipeline/evidence/tables/peers.csv
    pipeline/evidence/tables/peer_lessons.csv
    pipeline/register/assumptions/research-peers.csv

Every value below was read from a source opened on 2026-11-14 (log of fetches:
pipeline/evidence/data_raw/peers/web_text/_fetch_log.csv). Classes: V verified from the cited source,
D derived from source data, P proxy from indirect evidence, A assumption.
Feed sizes and hashes are recomputed from the local files when this script runs.
"""

import csv
import hashlib
import os
import re

ACC = "accessed 2026-11-14"
RAW = "pipeline/evidence/data_raw/peers/"

# ---------------------------------------------------------------- source URLs
U = {
    "hsl_ebus": "https://www.hsl.fi/en/hsl/electric-buses",
    "hsl_ebus_fi": "https://www.hsl.fi/hsl/sahkobussit",
    "hsl_fig": "https://www.hsl.fi/en/hsl/hsl-in-2025/2025-in-figures",
    "hsl_open": "https://www.hsl.fi/en/opendata",
    "hsl_board_dec25": "https://hslfi.oncloudos.com/kokous/2025294-4.PDF",
    "hsl_accounts24": "https://hslfi.oncloudos.com/kokous/2025258-2-58873.PDF",
    "hsl_tender25": "https://hslfi.oncloudos.com/kokous/2025258-4.PDF",
    "hsl_news24": "https://www.hsl.fi/en/hsl/news/news/2024/new-operators-for-crosstown-bus-routes-and-bus-routes-in-vantaa-and-vuosaari",
    "hsl_stt26": "https://www.sttinfo.fi/tiedote/72080935/hsln-hallituksen-paatoksia-2652026?lang=fi",
    "hsl_depots22": "https://staticfiles.hsl.fi/globalassets/hsl/uutisten-pdf-liitteet/sahkobussivarikot_2022.pdf",
    "bvg_zahlen": "https://www.bvg.de/dam/jcr:b7825abf-7399-4ead-bdd1-5d315d94808a/BVG-in-Zahlen-2025.pdf",
    "bvg_lage": "https://www.bvg.de/dam/jcr:f9b658f4-e2f6-4c3d-902c-59b45674b701/BVG-Lagebericht-Jahresabschluss-2025.pdf",
    "bvg_emob": "https://www.bvg.de/de/unternehmen/nachhaltige-mobilitaet/flotte/e-mobilitaet",
    "bvg_pm0318": "https://www.bvg.de/de/unternehmen/medienportal/pressemitteilungen/2026-03-18-voll-auf-kurs-zur-elektromoilitaet",
    "bvg_pm0511": "https://www.bvg.de/de/unternehmen/medienportal/pressemitteilungen/20260511-pm-subunternehmen-e-busse",
    "mobg": "https://www.berlin.de/sen/uvk/_assets/verkehr/verkehrspolitik/mobilitaetsgesetz/berliner-mobilitaetsgesetz-mit-begruendungen.pdf",
    "electrive_hvo": "https://www.electrive.net/2025/01/13/nicht-rein-elektrisch-bvg-weicht-e-bus-ziele-auf/",
    "heise": "https://www.heise.de/en/news/But-not-fully-electric-by-2030-Berlin-cancels-its-e-bus-ambitions-10436963.html",
    "sb_marzahn": "https://www.sustainable-bus.com/news/bvg-fast-charging-station-marzahn-s-bahn/",
    "electrive_ebusco": "https://www.electrive.com/2026/01/07/small-cracks-bvg-withdraws-70-ebusco-e-euses-from-service",
    "iamexpat": "https://www.iamexpat.de/expat-info/germany-news/bvg-pulls-70-e-buses-out-service",
    "vbb": "https://unternehmen.vbb.de/digitale-services/datensaetze/",
    "stib_ar": "https://2025.stib-activityreports.brussels/entreprise",
    "stib_stats": "https://2025.stib-activityreports.brussels/img/STIB_statistic_report_en.pdf",
    "newmob": "https://newmobility.news/en/2025/06/17/brussels-mivb-stib-goes-for-300-additional-new-e-buses/",
    "belgmob": "https://data.belgianmobility.io/en/data.html?agency=stibmivb",
    "belgmob_terms": "https://data.belgianmobility.io/en/terms.html",
    "ratp_dp": "https://ratpgroup.com/api/media/20251216---dp---prochain-arret-2026.pdf",
    "ratp_res": "https://ratpgroup.com/api/media/20260313---cp---resultats-annuels-2025-du-groupe-ratp.pdf",
    "ratp_pdj": "https://ratpgroup.com/api/media/20250205-CP-CB-Point-du-Jour-1000e-bus-electrique-1.pdf",
    "ratp_pav": "https://ratpgroup.com/api/media/06032025_CP_CONVERSION-COB-PAVILLONS_SOUS_BOIS_BIOMETHANE.pdf",
    "idfm_bus2025": "https://www.iledefrance-mobilites.fr/medias/portail-idfm/82709a6f-0dfe-4390-9ce2-6c0b4e47fc40_Transition%20energ%C3%A9tique%20des%20bus%20Paris%20et%20petite%20couronne.pdf",
    "ratp_comp": "https://ratpgroup.com/en/business-cases/opening-up-the-bus-network-to-competition/",
    "transbus25": "https://www.transbus.org/actualite/actu-2025-11-idfm-ratp-ouverture-concurrence-lignes-de-bus.html",
    "transbus26": "https://www.transbus.org/actualite/actu-2026-11-idfm-concurrence-rive-gauche-rive-droite.html",
    "bluebus22": "https://www.connexionfrance.com/practical/149-electric-buses-suspended-in-paris-area-after-two-fires-in-a-month/265070",
    "bluebus24": "https://www.connaissancedesenergies.org/afp/les-bus-electriques-bollore-sont-de-retour-sur-le-reseau-de-la-ratp-apres-2-ans-darret-240415",
    "idfm_ds": "https://data.iledefrance-mobilites.fr/explore/dataset/offre-horaires-tc-gtfs-idfm/information/",
    "idfm_api": "https://data.iledefrance-mobilites.fr/api/explore/v2.1/catalog/datasets/offre-horaires-tc-gtfs-idfm",
    "tdg": "https://transport.data.gouv.fr/resources/80921",
    "eea": "https://www.eea.europa.eu/en/analysis/indicators/greenhouse-gas-emission-intensity-of-1",
    "eea_csv": "https://www.eea.europa.eu/en/analysis/indicators/greenhouse-gas-emission-intensity-of-1/greenhouse-gas-emission-intensity-of-electricity-generation/@@download/file",
    "ember": "https://ember-energy.org/data/yearly-electricity-data/",
    "ember_csv": "https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_lower.csv",
}


def sha_bytes(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return os.path.getsize(path), h.hexdigest()


def write(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            assert len(r) == len(cols), (path, len(r), len(cols), r[:2])
            w.writerow(r)
    print(path, "rows:", len(rows))


# ---------------------------------------------------------------- SOURCES_peers.csv
def sources():
    cols = [
        "city",
        "landing_url",
        "file_url",
        "local_path",
        "bytes",
        "sha256",
        "downloaded_utc",
        "feed_valid_from",
        "feed_valid_to",
        "licence_note",
        "notes",
    ]
    spec = [
        [
            "Helsinki",
            U["hsl_open"],
            "https://infopalvelut.storage.hsldev.com/gtfs/hsl.zip",
            RAW + "helsinki/hsl.zip",
            "2026-11-14T17:37:44Z",
            "2026-11-13",
            "2027-01-11",
            "CC BY 4.0 (HSL open data terms). Cite HSL and the delivery date.",
            "feed_info: feed_version 2026-11-14 07:22:01. No key, no login. URL re-checked 2026-11-14T19:28Z: same byte size. "
            "Published window is two months from extraction.",
        ],
        [
            "Berlin",
            U["vbb"],
            "https://unternehmen.vbb.de/gtfs",
            RAW + "berlin/vbb_gtfs.zip",
            "2026-11-14T17:37:47Z",
            "2026-11-13",
            "2027-12-11",
            "CC BY 4.0 (VBB). Cite VBB.",
            "No feed_info.txt; validity from calendar.txt and calendar_dates.txt. Updated twice a week. No key, no login. "
            "URL re-checked 2026-11-14T19:28Z: same byte size.",
        ],
        [
            "Brussels",
            U["belgmob"],
            "https://api-management-discovery-production.azure-api.net/api/gtfs/feed/stibmivb/static",
            RAW + "brussels/stib_gtfs.zip",
            "2026-11-14T18:03:21Z",
            "2026-11-09",
            "2026-12-06",
            "CC BY 4.0 (Belgian Mobility Open Data Portal terms of use, section 3). Attribution required.",
            "feed_info: feed_version 2_25_20261109_010702. No key or account was used. The web page shows a terms-of-use "
            "consent box before download (anonymous limits: 100 requests per day, 10 per minute); the file was fetched from "
            "the direct link. The team should read the terms before publishing. URL re-checked 2026-11-14T19:28Z: same byte size.",
        ],
        [
            "Paris",
            U["idfm_ds"],
            "https://eu.ftp.opendatasoft.com/stif/GTFS/IDFM-gtfs.zip",
            RAW + "paris/IDFM-gtfs.zip",
            "2026-11-14T17:37:50Z",
            "2026-11-11",
            "2026-12-13",
            "Licence Mobilite (dataset metadata field 'license'; text at https://cloud.fabmob.io/s/eYWWJBdM3fQiFNm). Not read in full.",
            "No feed_info.txt; validity from calendar files; the dataset describes the next 30 days and is refreshed three times a day. "
            "No key, no login. URL re-checked 2026-11-14T19:28Z: same byte size.",
        ],
        [
            "Paris (snapshot 2025-12-31, used only to list the lines RATP operated on that day)",
            U["tdg"],
            "https://transport-data-gouv-fr-resource-history-prod.cellar-c2.services.clever-cloud.com/80921/80921.20251231.181642.325114.zip",
            RAW + "paris_snapshot_20251231/IDFM-gtfs_20251231.zip",
            "2026-11-14T18:06:24Z",
            "2025-12-28",
            "2026-01-29",
            "Same dataset and licence as the Paris feed; archived copy kept by transport.data.gouv.fr (resource 80921).",
            "Archive row saved next to the zip (tdg_resource_history_row.csv): downloaded by the archive on 2025-12-31T18:16:42Z. "
            "Not used for km. Used by pipeline/evidence/peers/peers_paris_perimeter.py.",
        ],
        [
            "all (grid factor)",
            U["eea"],
            U["eea_csv"],
            RAW + "grid_eea/eea_ghg_intensity_electricity_country_level.csv",
            "2026-11-14T17:47:00Z",
            "1990",
            "2025",
            "EEA standard re-use policy (not read in full).",
            "Country-level figure data of the EEA indicator published 2026-11-09. Unit g CO2e per kWh. 2025 values are EEA estimates. "
            "Re-downloaded 2026-11-14T19:33:46Z: identical sha256.",
        ],
        [
            "all (grid factor cross-check)",
            U["ember"],
            U["ember_csv"],
            RAW + "grid_ember/release_generation_yearly_lower.csv",
            "2026-11-14T17:45:00Z",
            "1990",
            "2025",
            "Ember data, CC BY 4.0 as stated by Ember (not re-read).",
            "Yearly electricity data. Life-cycle based intensity, so higher than the EEA figures. Cross-check only. "
            "File on server last modified 2026-11-03.",
        ],
    ]
    rows = []
    for city, landing, furl, path, dl, vf, vt, lic, notes in spec:
        size, sha = sha_bytes(path)
        rows.append([city, landing, furl, path, size, sha, dl, vf, vt, lic, notes])
    write("pipeline/evidence/data_raw/SOURCES_peers.csv", cols, rows)


# ---------------------------------------------------------------- peers.csv
def peers():
    cols = ["city", "field", "value", "as_of", "class", "source_url", "quote", "notes"]
    eea_q = "EEA country-level data.csv, column 2025, row %s = %s"
    R = [
        # ---------------- Helsinki
        [
            "Helsinki",
            "operator",
            "HSL (Helsinki Region Transport), authority that tenders the bus services",
            "2026-11",
            "V",
            U["hsl_ebus"],
            "Electric buses on the services we procure",
            "Brief perimeter: HSL bus network, whole HSL area. HSL owns no buses; operators do. "
            + ACC,
        ],
        [
            "Helsinki",
            "fleet_total",
            "1304",
            "2025-12",
            "P",
            U["hsl_board_dec25"] + ";" + U["hsl_ebus"],
            "sähköbusseja (n. 46 % kalustosta)",
            "Proxy. HSL publishes no total. Derived: 600 electric buses / 0.46 = 1,304. Board paper dated 10.12.2025. "
            "Cross-checks: end 2024, 547 electric = 'noin 42 prosenttia' of buses, so 1,302 (HSL accounts 2024, "
            + U["hsl_accounts24"]
            + "); weekday peak need 'noin 1 170 autoa' ("
            + U["hsl_tender25"]
            + "). "
            "The share printed in HSL's own table (52) would give 1,154. Range 1,154 to 1,304. "
            + ACC,
        ],
        [
            "Helsinki",
            "ze_fleet",
            "600",
            "2025",
            "V",
            U["hsl_ebus"],
            "2025 600 52",
            "Table 'Electric buses on the services we procure' (columns Year, Number, Share of buses %). Battery-electric. "
            "The same page says 'approximately 650 buses' for 2025 in running text. Day of the year not stated. "
            "End 2024 was 547. Hydrogen buses are not mentioned by HSL. ze_share = 600 / 1,304 = 46.0% (P). "
            + ACC,
        ],
        [
            "Helsinki",
            "fleet_data_year",
            "2025",
            "2025",
            "D",
            U["hsl_ebus"],
            "2025 600 52",
            "Year of the electric count. The total is a proxy for December 2025.",
        ],
        [
            "Helsinki",
            "ze_target_year",
            "2035",
            "2026-11",
            "V",
            U["hsl_ebus"],
            "public transport in the Helsinki region to be completely emission-free by 2035",
            "Stated as 'our goal' for all HSL public transport, so it covers buses. Finnish page says the same. "
            "On 26.5.2026 the HSL board replaced carbon-neutral targets with net-zero targets (-50% by 2029, -90% by 2050) "
            "and did not restate a bus date ("
            + U["hsl_stt26"]
            + "). Judgement: we read it as a 100% zero-emission commitment. "
            + ACC,
        ],
        [
            "Helsinki",
            "charging_model",
            "Depot",
            "2026-11",
            "D",
            U["hsl_ebus"],
            "As a rule, electric buses are charged in bus depots at night and during daytime breaks.",
            "Predominant strategy. Terminus quick charging exists 'on some routes' and HSL itself pays for chargers at "
            "Leppävaara and Eira (accounts 2024). 'Mixed' is defensible if the team reads that as material use. "
            + ACC,
        ],
        [
            "Helsinki",
            "grid_co2_g_kwh",
            "24",
            "2025",
            "V",
            U["eea"] + ";" + U["eea_csv"],
            eea_q % ("Finland", "24"),
            "Finland national average, g CO2e per kWh generated, EEA estimate for 2025 (indicator published 2026-11-09). "
            "2024 final: 27. Ember 2025 (life-cycle basis): 58.8. " + ACC,
        ],
        # ---------------- Berlin
        [
            "Berlin",
            "operator",
            "BVG (Berliner Verkehrsbetriebe)",
            "2025-12-31",
            "V",
            U["bvg_zahlen"],
            "BVG in Zahlen Stand 31.12.2025",
            "Brief perimeter: BVG bus network. About 8% of line service is run by subcontractors under the BVG name. "
            + ACC,
        ],
        [
            "Berlin",
            "fleet_total",
            "1532",
            "2025-12-31",
            "V",
            U["bvg_zahlen"],
            "Fahrzeugbestand Omnibus Fahrzeuge gesamt 1.532",
            "BVG's own buses, including 16 special vehicles. It leaves out the buses of subcontractors, who run "
            "'rund acht Prozent' of line service on about 25 routes that sit inside the GTFS filter ("
            + U["bvg_pm0511"]
            + "). "
            "No subcontractor fleet count found; the 2030 retender asks for 106 buses. Editorial deadline April 2026. "
            + ACC,
        ],
        [
            "Berlin",
            "ze_fleet",
            "277",
            "2025-12-31",
            "V",
            U["bvg_zahlen"],
            "davon Elektrobusse 277",
            "Battery-electric. No hydrogen buses listed. The 2025 management report says 278 ("
            + U["bvg_lage"]
            + "). "
            "About 70 of them (Ebusco) were parked for frame repairs at year end but remain in stock. "
            "ze_share = 277 / 1,532 = 18.1%. " + ACC,
        ],
        [
            "Berlin",
            "fleet_data_year",
            "2025",
            "2025-12-31",
            "V",
            U["bvg_zahlen"],
            "Stand 31.12.2025",
            "Exact stock date.",
        ],
        [
            "Berlin",
            "ze_target_year",
            "",
            "2026-11",
            "V",
            U["mobg"] + ";" + U["bvg_pm0318"],
            "vollständigen Betrieb mit alternativen Antrieben beziehungsweise nicht fossilen Antriebsenergien",
            "Left empty on purpose. The Mobility Act (section 26, paragraph 10) sets 2030 for alternative drives OR non-fossil "
            "energy, which is not a zero-tailpipe rule. BVG now says 'Bis 2035' and 'komplett fossilfrei'; its CEO keeps "
            "HVO100 for 10 to 20% of buses ("
            + U["electrive_hvo"]
            + "). If the team overrules: 2030 (law) or 2035 (BVG). "
            "The July 2026 amendment of the Act does not touch this clause (text searched). "
            + ACC,
        ],
        [
            "Berlin",
            "charging_model",
            "Depot",
            "2025-12-31",
            "D",
            U["bvg_emob"],
            "künftig nicht nur auf den Betriebshöfen laden, sondern zusätzlich an wichtigen Endstellen",
            "State at the fleet stock date: depot charging. Terminus fast charging at up to 20 sites is being built; the first "
            "site (S Marzahn) entered test operation in June 2026 ("
            + U["sb_marzahn"]
            + "). The declared strategy from "
            "2026-27 is Mixed. " + ACC,
        ],
        [
            "Berlin",
            "grid_co2_g_kwh",
            "291",
            "2025",
            "V",
            U["eea"] + ";" + U["eea_csv"],
            eea_q % ("Germany", "291"),
            "Germany national average, g CO2e per kWh generated, EEA estimate for 2025. 2024 final: 291. "
            "Ember 2025 (life-cycle basis): 334.1. " + ACC,
        ],
        # ---------------- Brussels
        [
            "Brussels",
            "operator",
            "STIB/MIVB",
            "2025-12-31",
            "V",
            U["stib_stats"],
            "Fleet of rolling stock in operation 2025",
            "Brief perimeter: STIB/MIVB bus network. Single agency in the feed. " + ACC,
        ],
        [
            "Brussels",
            "fleet_total",
            "862",
            "2025-12-31",
            "V",
            U["stib_stats"],
            "Bus ... Total 862 (table 'Fleet of rolling stock in operation', page 20)",
            "Includes 12 TaxiBus (door-to-door service for people with reduced mobility, not a bus line in the feed). "
            "Without them: 850. STIB reports no separate date; read as year end 2025. "
            + ACC,
        ],
        [
            "Brussels",
            "ze_fleet",
            "93",
            "2025-12-31",
            "V",
            U["stib_ar"],
            "93 electric buses in circulation at the end of the year",
            "Battery-electric: 5 standard + 81 articulated + 7 midibus (statistics report page 20). No hydrogen buses listed. "
            "400 hybrids are not counted. ze_share = 93 / 862 = 10.8% (10.9% on 850; STIB says 11%). "
            + ACC,
        ],
        [
            "Brussels",
            "fleet_data_year",
            "2025",
            "2025-12-31",
            "V",
            U["stib_stats"],
            "Fleet of rolling stock in operation 2025",
            "Year-end stock of the 2025 report.",
        ],
        [
            "Brussels",
            "ze_target_year",
            "2035",
            "2026-11",
            "V",
            U["stib_ar"],
            "full electrification, scheduled for 2035",
            "STIB activity report 2025. Press links it to the regional 2035 ban on diesel and petrol vehicles ("
            + U["newmob"]
            + "). "
            + ACC,
        ],
        [
            "Brussels",
            "charging_model",
            "Mixed",
            "2025-12-31",
            "V",
            U["stib_ar"],
            "recharged overnight at the depot, but also during the day on the network",
            "81 of 93 electric buses are articulated and use terminus charging: 'Seven terminus are equipped with a total of "
            "16 rapid charging masts'. Standard buses charge at the depot. " + ACC,
        ],
        [
            "Brussels",
            "grid_co2_g_kwh",
            "160",
            "2025",
            "V",
            U["eea"] + ";" + U["eea_csv"],
            eea_q % ("Belgium", "160"),
            "Belgium national average, g CO2e per kWh generated, EEA estimate for 2025. 2024 final: 155. "
            "Ember 2025 (life-cycle basis): 151.3. " + ACC,
        ],
        # ---------------- Paris
        [
            "Paris",
            "operator",
            "RATP (former RATP bus network, now Île-de-France Mobilités contract lots)",
            "2025-12-31",
            "V",
            U["ratp_comp"],
            "bus routes have been divided into 12 lots",
            "Brief perimeter: lines operated by RATP on 31 Dec 2025, Paris and inner ring. Lots moved to new operators "
            "between 1 Nov 2025 and 1 Nov 2026. See peer_feed_notes.md for the two readings (A and B). "
            + ACC,
        ],
        [
            "Paris",
            "fleet_total",
            "4700",
            "2025-12",
            "P",
            U["ratp_dp"],
            "compte aujourd’hui 4 700 véhicules à faibles émissions",
            "Proxy. Rounded figure in a RATP press kit dated 16 Dec 2025: buses RATP operates for Île-de-France Mobilités under "
            "the Bus2025 programme. It probably still counts the three lots moved on 1 Nov 2025 (about 580 buses to RATP Cap, "
            "115 to Keolis: "
            + U["transbus25"]
            + "). Other published totals: 'Les 5 000 bus' (Nov 2025) and 'près de 5 500 bus' "
            "(Nov 2026, "
            + U["transbus26"]
            + "). Fits perimeter reading B best. For reading A subtract about 580. "
            + ACC,
        ],
        [
            "Paris",
            "ze_fleet",
            "1100",
            "2025-12",
            "P",
            U["ratp_dp"],
            "environ 1 400 fonctionnant au biométhane et 1 100 à l’électrique",
            "Proxy. Rounded ('environ'), same press kit. Battery-electric. February 2025: 1,000 electric and 1,320 biomethane "
            "("
            + U["ratp_pdj"]
            + "). Biomethane and hybrid buses are not zero-emission and are not counted. No hydrogen buses in "
            "the published fleet figures. ze_share = 1,100 / 4,700 = 23.4% (P). " + ACC,
        ],
        [
            "Paris",
            "fleet_data_year",
            "2025",
            "2025-12",
            "D",
            U["ratp_dp"],
            "press kit dated 16 December 2025",
            "Two weeks before the mandated stock date.",
        ],
        [
            "Paris",
            "ze_target_year",
            "",
            "2026-11",
            "V",
            U["ratp_pdj"],
            "atteindre une flotte de bus 100 % propre dans les zones denses d’ici 2025",
            "Left empty on purpose. The target of Île-de-France Mobilités is '100 % propre', which means electric plus "
            "biomethane: a clean-fleet target, not zero tailpipe. Half of the depots were converted to biomethane. "
            + ACC,
        ],
        [
            "Paris",
            "charging_model",
            "Depot",
            "2025-12",
            "V",
            U["idfm_bus2025"],
            "la recharge des bus électriques la nuit, dans les centres bus",
            "RATP's stated reference model (Bus2025 brochure, October 2020). No terminus charging in material use found. "
            + ACC,
        ],
        [
            "Paris",
            "grid_co2_g_kwh",
            "35",
            "2025",
            "V",
            U["eea"] + ";" + U["eea_csv"],
            eea_q % ("France", "35"),
            "France national average, g CO2e per kWh generated, EEA estimate for 2025. 2024 final: 36. "
            "Ember 2025 (life-cycle basis): 41.2. " + ACC,
        ],
    ]
    write("pipeline/evidence/tables/peers.csv", cols, R)


# ---------------------------------------------------------------- peer_lessons.csv
def lessons():
    cols = [
        "city",
        "lesson",
        "what_happened",
        "source_url",
        "transferable_to_madrid_because",
        "limits",
    ]
    R = [
        # ---------------- Helsinki
        [
            "Helsinki",
            "Set a minimum electric share and let the operator place the buses",
            "HSL sets a minimum share of route km that must run electric in each tender. Bids go beyond it. 2024 tender: "
            "'About 93 percent of the kilometers driven will be by electric buses' against 74% required, operating cost down "
            "about 15.5%. 2026 tender: about 92% electric against an 80% emission target, cost down an estimated 6.7%.",
            U["hsl_news24"] + ";" + U["hsl_stt26"],
            "EMT can set a yearly electric-km floor per depot instead of fixing every line years ahead. Two tenders show "
            "electric operation priced below the service it replaced. Supports H3: the question is cost and timing.",
            "HSL buys service from private operators who own buses, depots and chargers. EMT owns everything, so the capex "
            "sits with EMT. A tender price mixes many effects.",
        ],
        [
            "Helsinki",
            "Overnight depot charging is the rule, terminus charging the exception",
            "'As a rule, electric buses are charged in bus depots at night and during daytime breaks.' Quick chargers serve "
            "'some routes'. HSL requires new electric buses to run four hours on one charge. 600 electric buses in 2025, "
            "about 46% of the fleet (P).",
            U["hsl_ebus"],
            "A network close to half electric runs mainly on depot charging in a colder climate than Madrid. Supports H1.",
            "Daytime top-ups at the depot are part of the rule, so it is not a pure overnight model. HSL does not publish "
            "the share of duties covered by one night charge.",
        ],
        [
            "Helsinki",
            "Order the depot grid connection first: it takes months to years",
            "HSL depot study (2022): depots over 100 buses need several medium-voltage connections or a high-voltage one. "
            "Delivery time 'kuudesta kuukaudesta kahteen vuoteen' for medium voltage and '1–5 vuotta' for high voltage. "
            "Moving the depot's peak to the night makes a connection easier to get.",
            U["hsl_depots22"],
            "Every EMT depot is far above 100 buses, so each needs medium or high-voltage works. A lead time of half a year "
            "to five years belongs on the critical path of the depot order. Supports H2.",
            "Finnish grid companies and 2022 conditions. Lead times of the Madrid distributor were not verified here.",
        ],
        [
            "Helsinki",
            "A terminus charger costs a year of lead time and about ten times a depot charger",
            "'planning and constructing a charging station takes slightly over a year'. HSL rule of thumb: 'a charger used "
            "in a depot costs EUR 30,000 and a quick charger EUR 350,000'.",
            U["hsl_ebus"],
            "For Madrid lines that fail the range screen, an Opportunity label brings about a year of lead time and a higher "
            "unit cost. Use as a supplementary cost check only.",
            "Rule of thumb with no year given. Street works and permits in Madrid may take longer.",
        ],
        [
            "Helsinki",
            "Supplier concentration is a named risk",
            "HSL accounts 2024: 'Valtaosa HSL-alueen sähköbusseista on valmistettu Kiinassa' and few suppliers are active "
            "in Finland. HSL lists this as the main risk of its electric fleet.",
            U["hsl_accounts24"],
            "S1 needs several hundred buses a year. Spread orders across makers and keep CNG buses until replacements are "
            "accepted. Bears on H3 timing.",
            "EMT's supplier mix was not researched here. The risk may be smaller in Madrid.",
        ],
        # ---------------- Berlin
        [
            "Berlin",
            "Depots set the pace, not buses",
            "Berlin Senate, June 2025: conversion by 2030 'cannot be achieved'; main reason 'the delay in the construction of "
            "new, e-bus-friendly depots'; conversion of existing depots was 'completely halted'. BVG report 2025: new depots "
            "due in 2027 (Köpenicker Landstraße) and 2028 (Säntisstraße, Rummelsburger Landstraße).",
            U["heise"] + ";" + U["bvg_lage"],
            "S1 in Madrid depends on five depot conversions finishing on time. Berlin lost about five years on depots while "
            "buses were available. Supports H2 and limits H3: depot works set the earliest credible year.",
            "Berlin builds new depots on new land. EMT mostly converts existing sites. Staff shortage was a stated cause in Berlin.",
        ],
        [
            "Berlin",
            "A 2030 legal target slipped to 2035 and turned fossil-free instead of all-electric",
            "Mobility Act: by 2030 'alternativen Antrieben beziehungsweise nicht fossilen Antriebsenergien'. BVG, March 2026: "
            "'Bis 2035 wird die Flotte schrittweise ... umgestellt'. The CEO expects battery buses at 80 to 90% and HVO100 for the rest.",
            U["mobg"] + ";" + U["bvg_pm0318"] + ";" + U["electrive_hvo"],
            "A date without a funded depot plan did not hold, and a bridging fuel was kept. Madrid's bridge is CNG or "
            "biomethane in S0. Weakens a reading of H3 where 2030 is only a matter of paying more.",
            "HVO and biomethane are not zero-emission under the brief. Berlin's base fleet is diesel, Madrid's is CNG.",
        ],
        [
            "Berlin",
            "Terminus fast charging is added for articulated and long-running lines",
            "BVG: the best balance of reliability and cost comes when buses 'künftig nicht nur auf den Betriebshöfen laden'. "
            "Fast chargers at up to 20 termini; the first (S Marzahn) entered test operation in June 2026; 270 articulated "
            "electric buses are on order.",
            U["bvg_emob"] + ";" + U["sb_marzahn"],
            "For Madrid's articulated lines above the 240 km screen, terminus charging is what a peer chose. Qualifies H1: "
            "depot-only charging does not cover every line.",
            "BVG gives no line-level km. Its articulated buses are bought for pantograph charging; the brief fixes range and charger.",
        ],
        [
            "Berlin",
            "Load management is part of the depot design",
            "BVG runs a depot management system with load and charging management that 'verhindert Netzüberlastungen und "
            "senkt Betriebskosten'. New depots charge by roof pantograph.",
            U["bvg_emob"],
            "Managed charging is what moves a depot from Critical to Ready in File 3. Supports H2.",
            "No MW figures per depot are published.",
        ],
        [
            "Berlin",
            "A vehicle defect can remove a quarter of the electric fleet at once",
            "January 2026: about 70 of 270 electric buses (Ebusco 2.2) were withdrawn for frame cracks. They were replaced "
            "'by other vehicles' while the maker repairs them under warranty.",
            U["electrive_ebusco"] + ";" + U["iamexpat"],
            "Keep a reserve of CNG buses while the electric fleet grows. Do not retire a CNG bus in the same year its "
            "replacement arrives. Feeds the reserve ratio of the fleet ledger (M12).",
            "One maker in financial trouble. Press reports, not a BVG document.",
        ],
        # ---------------- Brussels
        [
            "Brussels",
            "Convert one depot completely, then move on",
            "Marly is 'the first 100% electric depot'. The Marly II site (parking, charging and maintenance for electric buses) "
            "was about 47% complete at the end of 2025; a new substation supplies it in 2026. New electric buses are based there.",
            U["stib_ar"],
            "Same logic as our depot-led ranking: finish one depot, base the new buses there, then start the next. "
            "Supports the 'one depot at a time' rule behind H2 and H3.",
            "STIB has five bus depots for 862 buses. EMT's depots are larger, so one closure removes more capacity.",
        ],
        [
            "Brussels",
            "Articulated buses use mixed charging",
            "The articulated eCitaros 'are recharged overnight at the depot, but also during the day on the network'. "
            "'Seven terminus are equipped with a total of 16 rapid charging masts', with more planned for 2026.",
            U["stib_ar"],
            "A peer needed daytime top-up for 18 m buses on busy lines. Qualifies H1 for articulated lines and supports an "
            "Opportunity label where the 240 km screen fails.",
            "STIB publishes no battery size or daily km for these buses here. The brief fixes both for Madrid.",
        ],
        [
            "Brussels",
            "Depot power limits how many buses charge at once",
            "STIB's CEO, June 2025: depots must be built or rebuilt, also because 'the buses cannot all be charged at the "
            "same time, as that would overload' the company's electrical network.",
            U["newmob"],
            "A peer operator states H2 in plain words: simultaneous charging exceeds the supply. Supports the "
            "managed versus unmanaged split in File 3.",
            "Press report of a remark. No MW figure.",
        ],
        [
            "Brussels",
            "Buy electric when buses reach end of life; hybrids carried the gap",
            "400 of 862 buses are hybrid. The electric share rose from 4% to 11% in 2025. The next tender, for up to 300 "
            "standard electric buses, replaces 'the next series of buses that will reach the end of their service life'.",
            U["stib_stats"] + ";" + U["stib_ar"],
            "Buying at retirement avoids writing off young buses. This is our 'convenient to implement' measure and the "
            "early-retired CNG value in M14. Helps price the S1 premium (H3).",
            "Hybrids are not zero-emission. EMT's bridge fleet is CNG.",
        ],
        [
            "Brussels",
            "Regulation and budget fix the end date",
            "Full electrification is 'scheduled for 2035'. Press: the region bans diesel and petrol vehicles by 2035 and STIB "
            "'counts on nearly 1 billion euros for the switch to electric, including the purchase of vehicles'.",
            U["stib_ar"] + ";" + U["newmob"],
            "A peer with a municipal operator and five depots chose 2035. About EUR 1.2 million per bus all-in "
            "(D: 1,000 million / 860) is an order-of-magnitude check for Madrid capex. Supplementary. Bears on H3.",
            "Press figure with no breakdown. Not comparable with the brief's fixed bus prices.",
        ],
        # ---------------- Paris
        [
            "Paris",
            "Converting a depot in service takes about three years",
            "Point du Jour depot: works 'entrepris par la RATP en 2021 et achevés en août 2024', EUR 28.6 million, 90 charging "
            "points, high-voltage connection by Enedis. Across the programme 'Jusqu’à 15 centres bus ont été en travaux simultanément'.",
            U["ratp_pdj"] + ";" + U["ratp_dp"],
            "Gives a duration and a cost for converting an urban depot while it runs. A check for conversion_year in File 3 "
            "and for depot works cost in M14. Supports H2 and H3.",
            "Dense Paris site with extra fire-safety works. Cost scope is not itemised. RATP had 25 depots to move buses between; EMT has five.",
        ],
        [
            "Paris",
            "Agree the grid connection with the distributor before the buses",
            "RATP and Enedis signed a partnership in March 2018. Enedis had to connect 13 depots 'dans des délais très "
            "contraints' and supply 'environ 10 à 15 MW par centre'.",
            U["idfm_bus2025"],
            "A benchmark for File 3: a large electric depot needs about 10 to 15 MW. EMT should hold a signed connection "
            "plan before ordering buses. Supports H2.",
            "Brochure of October 2020. Node capacity and distributor differ in Madrid (see depot grid research).",
        ],
        [
            "Paris",
            "Biomethane is a fast bridge but it is not zero-emission",
            "Half of the depots went to biomethane. End 2025: about 1,400 biomethane and 1,100 electric buses. The regional "
            "target is '100 % propre'. Converting Pavillons-sous-Bois (227 buses) to biomethane cost EUR 18.15 million.",
            U["ratp_dp"] + ";" + U["ratp_pav"],
            "EMT already runs CNG buses and gas depots. Biomethane supply would cut CO2 with no depot power works. "
            "It can be a labelled supplementary bridge in S0. Bears on H3.",
            "Not zero tailpipe, so it cannot enter ze_share or the mandatory files. Supply and price in Spain were not researched.",
        ],
        [
            "Paris",
            "Smart charging is rolled out depot by depot",
            "'Le smart charging dynamique des centres bus est désormais déployé sur sept centres bus', four of them added in "
            "2025, under a contract with DREEV (EDF).",
            U["ratp_res"],
            "The largest peer treats managed charging as standard equipment. Supports H2: managed charging decides whether "
            "a depot connection is enough.",
            "No published MW saved per depot.",
        ],
        [
            "Paris",
            "A battery fault grounded a whole bus series for two years",
            "April 2022: RATP withdrew 149 Bluebus electric buses after two fires in a month. They returned in April 2024, "
            "'après 2 ans d'arrêt', after an agreement with the maker.",
            U["bluebus22"] + ";" + U["bluebus24"],
            "Do not rely on one model. Keep CNG reserve capacity during the ramp-up. Feeds the reserve ratio in M12 "
            "and the delivery-risk note for S1.",
            "One maker and one battery batch. The AFP text counts 148 buses, the 2022 report 149.",
        ],
    ]
    write(
        "pipeline/evidence/tables/peer_lessons.csv",
        cols + ["class"],
        [r + [lesson_tag(r)] for r in R],
    )


def lesson_tag(row):
    """Evidence tag of one lesson: V (quoted from the cited sources) unless a cell carries a weaker tag."""
    tags = {"V"}
    for v in row:
        tags |= set(re.findall(r"\((V|D|P|A)(?=[:)])", v))
    w = max(tags, key="VDPA".index)
    if w == "V":
        return "V: what_happened is quoted from the cited source(s)"
    return (
        "%s: weakest tag written in this row; what_happened is quoted from the cited source(s)"
        % w
    )


# ---------------------------------------------------------------- assumptions
def assumptions():
    cols = [
        "variable",
        "value_or_range",
        "class",
        "evidence_url",
        "why_it_matters",
        "sensitivity_check",
        "model",
        "status",
    ]
    R = [
        [
            "peer_reference_date",
            "Tuesday 2026-11-17 and Wednesday 2026-11-18 for all four cities",
            "D",
            "pipeline/evidence/tables/peer_refday_candidates.csv",
            "File 1 reference_date and all timetable metrics. Same week as Madrid's 18 Nov 2026.",
            "Compare with 24 and 25 Nov: trip counts are identical or within 1.3% in every feed.",
            "M17",
            "open: team lead picks one date",
        ],
        [
            "paris_perimeter_reading",
            "B: RATP itself plus the two RATP Cap lots on 2025-12-31 (303 routes in feed). A: RATP itself only (254 routes)",
            "A",
            U["ratp_comp"] + ";" + U["transbus25"],
            "Sets n_bus_lines and daily_bus_km for Paris: about 523,000 km (B) against 450,000 km (A), preliminary.",
            "Run both; report A as the strict legal-entity reading.",
            "M17",
            "open: needs team lead decision",
        ],
        [
            "paris_line_list_source",
            "route_id list from the IDFM feed archived on 2025-12-31 (309 routes; 6 no longer in the current feed)",
            "D",
            U["tdg"],
            "The current feed no longer shows RATP as operator, so the perimeter needs a dated list.",
            "Check the 6 dropped routes (V4, V6, 291, 564, ROISSYBUS, BUS T1) against service notices.",
            "M17",
            "done",
        ],
        [
            "paris_fleet_total",
            "4,700 (range 4,000 to 5,500)",
            "P",
            U["ratp_dp"],
            "File 1 fleet_total and ze_share_pct for Paris.",
            "Recompute ze_share with 4,120 (reading A, minus about 580 RATP Cap buses) and with 5,000.",
            "M18",
            "proxy in use",
        ],
        [
            "paris_ze_fleet",
            "1,100 (rounded, 'environ')",
            "P",
            U["ratp_dp"],
            "File 1 ze_fleet for Paris.",
            "Use 1,000 (February 2025) as lower bound.",
            "M18",
            "proxy in use",
        ],
        [
            "helsinki_fleet_total",
            "1,304 (range 1,154 to 1,304)",
            "P",
            U["hsl_board_dec25"] + ";" + U["hsl_ebus"],
            "File 1 fleet_total and ze_share_pct for Helsinki. HSL publishes no total.",
            "Recompute ze_share with 1,154 (gives 52.0%) and 1,170 (weekday peak need).",
            "M18",
            "proxy in use",
        ],
        [
            "helsinki_ze_fleet_stock_date",
            "600 read as the December 2025 stock",
            "A",
            U["hsl_ebus"],
            "The HSL table gives a year, not a day. The page text says about 650.",
            "Use 650 as upper bound.",
            "M18",
            "open",
        ],
        [
            "berlin_fleet_excludes_subcontractors",
            "1,532 BVG-owned buses; subcontractor buses (about 8% of service) not added",
            "A",
            U["bvg_zahlen"] + ";" + U["bvg_pm0511"],
            "The GTFS filter (agency BVG) includes subcontracted routes, the fleet figure does not. ze_share may be about 1 point too high.",
            "Add 106 diesel buses (size of the 2030 retender) as a proxy: ze_share 16.9%.",
            "M18",
            "open",
        ],
        [
            "brussels_fleet_includes_taxibus",
            "862 including 12 TaxiBus; 850 without",
            "A",
            U["stib_stats"],
            "TaxiBus is not a scheduled bus line. Effect on ze_share: 10.8% against 10.9%.",
            "Use 850.",
            "M18",
            "minor",
        ],
        [
            "ze_target_year_rule",
            "Helsinki 2035, Brussels 2035, Berlin empty, Paris empty",
            "A",
            U["hsl_ebus"] + ";" + U["stib_ar"] + ";" + U["mobg"] + ";" + U["ratp_pdj"],
            "The brief forbids clean-only targets. Berlin (fossil-free with HVO) and Paris (electric plus biomethane) are read as clean-only.",
            "Alternative for Berlin: 2030 (Mobility Act) or 2035 (BVG). Report the choice in the annex.",
            "M18",
            "open: judgement",
        ],
        [
            "charging_model_rule",
            "Helsinki Depot, Berlin Depot, Brussels Mixed, Paris Depot",
            "A",
            U["hsl_ebus"]
            + ";"
            + U["bvg_emob"]
            + ";"
            + U["stib_ar"]
            + ";"
            + U["idfm_bus2025"],
            "File 1 charging_model. 'Material use' is a judgement for Helsinki (terminus chargers on some routes) and Berlin (20 termini being built).",
            "Alternative labels: Helsinki Mixed, Berlin Mixed from 2026-27.",
            "M18",
            "open: judgement",
        ],
        [
            "peer_grid_factor_source",
            "EEA indicator, 2025 estimates: FI 24, DE 291, BE 160, FR 35 g CO2e/kWh",
            "V",
            U["eea"],
            "File 1 grid_co2_g_kwh. Madrid uses the REE factor (108.4). EEA gives Spain 116 for 2025, so the two methods differ by about 7%.",
            "Use EEA 2024 final values (27, 291, 155, 36) or Ember 2025 (58.8, 334.1, 151.3, 41.2).",
            "M18",
            "in use",
        ],
        [
            "peer_km_method",
            "trip count x shape length; haversine where the feed has no shape_dist_traveled (Berlin, Paris)",
            "A",
            "pipeline/evidence/tables/peer_feed_stats.csv",
            "daily_bus_km for the peers. Assumes every trip runs its whole shape.",
            "Helsinki and Brussels: haversine against the feed's own distance differs by 0.2 to 0.4%. Compare with stop-to-stop distance in NB3.",
            "M17",
            "preliminary",
        ],
        [
            "peer_line_count_rule",
            "one line = one route_id with at least one trip on the day (Helsinki 390, Berlin 215, Brussels 52 or 53, Paris 302 or 303 B, 253 or 254 A)",
            "A",
            "pipeline/evidence/tables/peer_feed_stats.csv",
            "File 1 n_bus_lines. In Helsinki letter variants (22 and 22B) are separate route_ids; HSL itself reports 268 bus routes.",
            "Count Helsinki lines after removing the letter suffix and report both.",
            "M17",
            "open",
        ],
        [
            "helsinki_bus_route_types",
            "route_type 701, 702 and 704 are all HSL buses (range 700 to 799)",
            "A",
            U["hsl_open"],
            "Perimeter filter for Helsinki. The feed has one agency, so no operator filter is possible or needed.",
            "List the 14 routes of type 702 and 45 of type 704 and confirm they are bus lines.",
            "M17",
            "open",
        ],
    ]
    write("pipeline/register/assumptions/research-peers.csv", cols, R)


if __name__ == "__main__":
    sources()
    peers()
    lessons()
    assumptions()
