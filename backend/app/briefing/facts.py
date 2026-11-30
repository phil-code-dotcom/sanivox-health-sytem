"""
Build the facts dictionary sent to the AI for briefing generation.
"""
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
from ..config import ICU_PRESSURE_THRESHOLD
from ..scoring import compute_driver_correlations


def build_facts(
    iso3: str,
    country: pd.DataFrame,
    country_phase: pd.DataFrame,
    country_quarter: pd.DataFrame,
    country_year_wf: pd.DataFrame,
    strain_df: pd.DataFrame,
    recovery_df: pd.DataFrame,
    quadrant_df: pd.DataFrame,
    efficiency_df: pd.DataFrame,
    efficiency_model: Dict,
    waste_df: pd.DataFrame,
    driver_pairs: List[Dict],
    driver_caveat: str,
) -> Dict[str, Any]:
    """
    Build the facts dictionary for a country briefing.
    Returns a JSON-serializable dict.
    """
    # Get country info
    c_row = country[country["iso3"] == iso3].iloc[0]
    c_id = c_row["country_id"]
    name = c_row["country_name"]
    who_region = c_row["who_region"]
    income_group = c_row["income_group"]
    healthcare_model = c_row["healthcare_model"]
    is_eu = bool(c_row["is_eu_member"])
    is_oecd = bool(c_row["is_oecd_member"])
    pop_millions = float(c_row["population_millions"])

    # Scores
    strain_row = strain_df[strain_df["country_id"] == c_id].iloc[0]
    strain_score = float(strain_row["strain_score"])

    recovery_row = recovery_df[recovery_df["country_id"] == c_id].iloc[0]
    recovery_score = float(recovery_row["recovery_score"]) if recovery_row["recovery_score"] is not None else None

    quadrant_row = quadrant_df[quadrant_df["country_id"] == c_id].iloc[0]
    quadrant = quadrant_row["quadrant"]
    strain_median = float(quadrant_row["strain_median"])
    recovery_median = float(quadrant_row["recovery_median"])

    # Recovery by metric
    recovery_by_metric = {
        "icu": float(recovery_row["icu_recovered_pct"]) if recovery_row["icu_recovered_pct"] is not None else None,
        "ed": float(recovery_row["ed_recovered_pct"]) if recovery_row["ed_recovered_pct"] is not None else None,
        "wait": float(recovery_row["wait_recovered_pct"]) if recovery_row["wait_recovered_pct"] is not None else None,
    }

    # Efficiency
    eff_row = efficiency_df[efficiency_df["country_id"] == c_id].iloc[0]
    efficiency_score = float(eff_row["efficiency_score"])

    # Phase table for ICU, ED, elective wait
    pre = country_phase[(country_phase["country_id"] == c_id) & (country_phase["pandemic_phase"] == "Pre-Pandemic")].iloc[0]
    acute = country_phase[(country_phase["country_id"] == c_id) & (country_phase["pandemic_phase"] == "Acute Pandemic")].iloc[0]
    recovery_phase = country_phase[(country_phase["country_id"] == c_id) & (country_phase["pandemic_phase"] == "Recovery")].iloc[0]
    post = country_phase[(country_phase["country_id"] == c_id) & (country_phase["pandemic_phase"] == "Post-Pandemic")].iloc[0]

    # Peak values (worse of Acute and Recovery)
    icu_peak = max(acute["icu_occupancy_pct"], recovery_phase["icu_occupancy_pct"])
    ed_peak = min(acute["ed_4hr_pct"], recovery_phase["ed_4hr_pct"])  # lower is worse
    wait_peak = max(acute["elective_wait_weeks"], recovery_phase["elective_wait_weeks"])

    # Shocks
    icu_shock = icu_peak - pre["icu_occupancy_pct"]
    ed_shock = pre["ed_4hr_pct"] - ed_peak
    wait_shock_rel = (wait_peak - pre["elective_wait_weeks"]) / pre["elective_wait_weeks"] if pre["elective_wait_weeks"] > 0 else 0

    # Phase table
    phase_table = [
        {
            "metric": "icu_occupancy_pct",
            "label": "ICU occupancy",
            "unit": "%",
            "higher_is_worse": True,
            "pre": round(float(pre["icu_occupancy_pct"]), 1),
            "acute": round(float(acute["icu_occupancy_pct"]), 1),
            "recovery": round(float(recovery_phase["icu_occupancy_pct"]), 1),
            "post": round(float(post["icu_occupancy_pct"]), 1),
            "peak": round(float(icu_peak), 1),
            "shock": round(float(icu_shock), 1),
            "recovered_pct": recovery_by_metric["icu"],
        },
        {
            "metric": "ed_4hr_pct",
            "label": "ED 4-hour performance",
            "unit": "%",
            "higher_is_worse": False,
            "pre": round(float(pre["ed_4hr_pct"]), 1),
            "acute": round(float(acute["ed_4hr_pct"]), 1),
            "recovery": round(float(recovery_phase["ed_4hr_pct"]), 1),
            "post": round(float(post["ed_4hr_pct"]), 1),
            "peak": round(float(ed_peak), 1),
            "shock": round(float(ed_shock), 1),
            "recovered_pct": recovery_by_metric["ed"],
        },
        {
            "metric": "elective_wait_weeks",
            "label": "Elective wait",
            "unit": "weeks",
            "higher_is_worse": True,
            "pre": round(float(pre["elective_wait_weeks"]), 1),
            "acute": round(float(acute["elective_wait_weeks"]), 1),
            "recovery": round(float(recovery_phase["elective_wait_weeks"]), 1),
            "post": round(float(post["elective_wait_weeks"]), 1),
            "peak": round(float(wait_peak), 1),
            "shock": round(float(wait_shock_rel * 100), 1),  # as percentage
            "recovered_pct": recovery_by_metric["wait"],
        },
    ]

    # Workforce: burnout and vacancy for 2022, 2024, and peak year
    wf_country = country_year_wf[country_year_wf["country_id"] == c_id].sort_values("survey_year")
    burnout_2022 = wf_country[wf_country["survey_year"] == 2022]["burnout_index"].values
    burnout_2024 = wf_country[wf_country["survey_year"] == 2024]["burnout_index"].values
    vacancy_2022 = wf_country[wf_country["survey_year"] == 2022]["vacancy_rate_pct"].values
    vacancy_2024 = wf_country[wf_country["survey_year"] == 2024]["vacancy_rate_pct"].values

    peak_burnout_row = wf_country.loc[wf_country["burnout_index"].idxmax()]
    peak_burnout_year = int(peak_burnout_row["survey_year"])
    peak_burnout_value = float(peak_burnout_row["burnout_index"])

    workforce = {
        "burnout_2022": float(burnout_2022[0]) if len(burnout_2022) > 0 else None,
        "burnout_2024": float(burnout_2024[0]) if len(burnout_2024) > 0 else None,
        "vacancy_2022": float(vacancy_2022[0]) if len(vacancy_2022) > 0 else None,
        "vacancy_2024": float(vacancy_2024[0]) if len(vacancy_2024) > 0 else None,
        "peak_burnout_year": peak_burnout_year,
        "peak_burnout_value": round(peak_burnout_value, 1),
    }

    # Spend vs peer median (income group)
    post_spend = post["health_spend_per_capita_usd"]
    peer_countries = country[country["income_group"] == income_group]["country_id"].tolist()
    peer_spend = country_phase[
        (country_phase["country_id"].isin(peer_countries)) &
        (country_phase["pandemic_phase"] == "Post-Pandemic")
    ]["health_spend_per_capita_usd"].mean()
    spend_vs_peer = {
        "country": round(float(post_spend), 0),
        "peer_median": round(float(peer_spend), 0),
        "gap": round(float(post_spend - peer_spend), 0),
    }

    # Waste proxies
    waste_row = waste_df[waste_df["country_id"] == c_id].iloc[0]
    waste_proxies = {
        "readmission_bed_days_per_100_pre": round(float(waste_row["readmission_bed_days_per_100_pre"]), 1),
        "readmission_bed_days_per_100_post": round(float(waste_row["readmission_bed_days_per_100_post"]), 1),
        "los_change_days": round(float(waste_row["los_change_days"]), 1),
        "icu_high_pressure_share": round(float(waste_row["icu_high_pressure_share"]), 3),
        "spend_per_capita_usd_post": round(float(waste_row["spend_per_capita_usd_post"]), 0),
    }

    # Top 3 driver correlations by absolute r
    sorted_pairs = sorted(driver_pairs, key=lambda x: abs(x["r"]), reverse=True)
    top3_drivers = sorted_pairs[:3]

    # Caveats
    caveats = [
        "All data is synthetic: simulated for a training challenge; not real-world evidence.",
        "Strain, recovery, and efficiency scores are relative rankings within this 32-country set, not absolute measures.",
        "Waste and environmental measures are proxies (readmissions, length of stay, ICU pressure), not direct waste measures.",
        "Correlation does not imply causation; driver correlations are across 32 synthetic countries.",
    ]

    return {
        "country_name": name,
        "iso3": iso3,
        "who_region": who_region,
        "income_group": income_group,
        "healthcare_model": healthcare_model,
        "is_eu_member": is_eu,
        "is_oecd_member": is_oecd,
        "population_millions": round(pop_millions, 1),
        "strain_score": round(strain_score, 1),
        "recovery_score": round(recovery_score, 1) if recovery_score is not None else None,
        "efficiency_score": round(efficiency_score, 1),
        "quadrant": quadrant,
        "strain_median": round(strain_median, 1),
        "recovery_median": round(recovery_median, 1),
        "recovery_by_metric": {k: round(v, 1) if v is not None else None for k, v in recovery_by_metric.items()},
        "phase_table": phase_table,
        "workforce": {k: round(v, 1) if v is not None else None for k, v in workforce.items()},
        "spend_vs_peer": spend_vs_peer,
        "waste_proxies": waste_proxies,
        "efficiency": {
            "score": round(efficiency_score, 1),
            "r2": round(efficiency_model["r2"], 3),
            "n": efficiency_model["n"],
            "coefficients": {k: round(v, 3) for k, v in efficiency_model["coefficients"].items()},
        },
        "top_driver_correlations": top3_drivers,
        "caveats": caveats,
    }