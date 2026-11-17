"""src-madrid: compute the 2025 Spanish annual-average electricity generation CO2 factor from REE raw JSON.

Run from the project root:
    pipeline/.venv/Scripts/python.exe -I pipeline/evidence/madrid/src_madrid_elec_factor.py
Reads pipeline/evidence/data_raw/ree/*.json (downloaded by src_madrid_download.py), writes
pipeline/evidence/tables/electricity_factor_facts.json and prints it. JSON is parsed as data only.
"""

import json
import os

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
)
REE = os.path.join(ROOT, "pipeline", "evidence", "data_raw", "ree")
OUT = os.path.join(
    ROOT, "pipeline", "evidence", "tables", "electricity_factor_facts.json"
)


def load(name):
    with open(os.path.join(REE, name), encoding="utf-8") as f:
        return json.load(f)


def series(j):
    """{series title: [(datetime, value), ...]} for every item in 'included'."""
    out = {}
    for it in j["included"]:
        a = it["attributes"]
        out[it["type"]] = {
            "id": it["id"],
            "group": it.get("groupId"),
            "kind": a.get("type"),
            "last_update": a.get("last-update"),
            "values": [(v["datetime"], v["value"]) for v in a["values"]],
        }
    return out


def main():
    F = {}
    for scope in ("nacional", "peninsular"):
        em = series(load("ree_2025_emisiones_%s_year.json" % scope))
        ge = series(load("ree_2025_estructura_generacion_%s_year.json" % scope))
        tot_e = em["Total tCO2 eq."]["values"][0][1]
        parts = {
            k: v["values"][0][1]
            for k, v in em.items()
            if k not in ("Total tCO2 eq.", "tCO2 eq./MWh")
        }
        ree_factor = em["tCO2 eq./MWh"]["values"][0][1]
        tot_g = ge["Generación total"]["values"][0][1]
        gparts = {
            k: v["values"][0][1] for k, v in ge.items() if k != "Generación total"
        }
        ren = sum(v["values"][0][1] for k, v in ge.items() if v["kind"] == "Renovable")
        F[scope] = {
            "emissions_tco2eq_total": tot_e,
            "emissions_sum_of_technologies": sum(parts.values()),
            "emissions_by_technology": parts,
            "generation_mwh_total": tot_g,
            "generation_sum_of_technologies": sum(gparts.values()),
            "generation_by_technology_mwh": gparts,
            "renewable_share_pct": 100 * ren / tot_g,
            "factor_published_by_ree_tco2eq_per_mwh": ree_factor,
            "factor_computed_tco2eq_per_mwh": tot_e / tot_g,
            "factor_computed_g_per_kwh": 1000 * tot_e / tot_g,
            "computed_minus_published": tot_e / tot_g - ree_factor,
            "value_datetime": em["Total tCO2 eq."]["values"][0][0],
            "n_values_in_year_series": len(em["Total tCO2 eq."]["values"]),
            "emissions_last_update": load("ree_2025_emisiones_%s_year.json" % scope)[
                "data"
            ]["attributes"]["last-update"],
            "generation_last_update": load(
                "ree_2025_estructura_generacion_%s_year.json" % scope
            )["data"]["attributes"]["last-update"],
            "series_last_updates_emissions": {
                k: v["last_update"] for k, v in em.items()
            },
        }
    # monthly cross-check (national)
    emm = series(load("ree_2025_emisiones_nacional_month.json"))
    gem = series(load("ree_2025_estructura_generacion_nacional_month.json"))
    me = emm["Total tCO2 eq."]["values"]
    mg = gem["Generación total"]["values"]
    mf = emm["tCO2 eq./MWh"]["values"]
    F["monthly_national"] = {
        "months": [d[:7] for d, _ in me],
        "n_months": len(me),
        "emissions_tco2eq": [v for _, v in me],
        "generation_mwh": [v for _, v in mg],
        "factor_published": [v for _, v in mf],
        "sum_emissions": sum(v for _, v in me),
        "sum_generation": sum(v for _, v in mg),
        "generation_weighted_factor": sum(v for _, v in me) / sum(v for _, v in mg),
        "simple_mean_of_monthly_factors": sum(v for _, v in mf) / len(mf),
        "min_month_factor": min(v for _, v in mf),
        "max_month_factor": max(v for _, v in mf),
    }
    n = F["nacional"]
    F["monthly_national"]["sum_emissions_minus_annual"] = (
        F["monthly_national"]["sum_emissions"] - n["emissions_tco2eq_total"]
    )
    F["monthly_national"]["sum_generation_minus_annual"] = (
        F["monthly_national"]["sum_generation"] - n["generation_mwh_total"]
    )
    # value the team's notebook printed when it called the same endpoint earlier in November 2026
    team = 0.10842352300681778
    F["team_notebook_value_tco2_per_mwh"] = team
    F["drift_vs_team_notebook_pct"] = 100 * (
        n["factor_published_by_ree_tco2eq_per_mwh"] / team - 1
    )
    F["recommended"] = {
        "tco2_per_mwh": round(n["factor_computed_tco2eq_per_mwh"], 4),
        "g_per_kwh": round(n["factor_computed_g_per_kwh"], 1),
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(F, f, indent=1, ensure_ascii=False)
    print(json.dumps(F, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
