"""
Aggregation module implementing Section 5 rules.
Computes country-quarter, country-phase, and country-average values.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from .config import PANDEMIC_PHASES


# Performance metrics that use population-weighted mean
PERFORMANCE_METRICS = [
    "beds_per_1000",
    "icu_occupancy_pct",
    "ed_4hr_pct",
    "elective_wait_weeks",
    "excess_mortality_per_100k",
    "mortality_per_1000",
    "readmission_30d_pct",
    "avg_length_of_stay_days",
    "cardiovascular_prevalence_pct",
    "diabetes_prevalence_pct",
    "cancer_incidence_per_100k",
    "respiratory_illness_pct",
    "health_spend_per_capita_usd",
]

# Workforce metrics
WORKFORCE_METRICS = [
    "doctors_per_1000",
    "nurses_per_1000",
    "vacancy_rate_pct",
    "burnout_index",
    "international_recruit_pct",
]

# Metrics where higher is worse (for orientation)
HIGHER_IS_WORSE = {
    "icu_occupancy_pct": True,
    "ed_4hr_pct": False,  # lower is worse
    "elective_wait_weeks": True,
    "excess_mortality_per_100k": True,
    "mortality_per_1000": True,
    "readmission_30d_pct": True,
    "avg_length_of_stay_days": True,
    "cardiovascular_prevalence_pct": True,
    "diabetes_prevalence_pct": True,
    "cancer_incidence_per_100k": True,
    "respiratory_illness_pct": True,
    "health_spend_per_capita_usd": False,  # context only
    "beds_per_1000": False,  # context only
    "vacancy_rate_pct": True,
    "burnout_index": True,
    "doctors_per_1000": False,
    "nurses_per_1000": False,
    "international_recruit_pct": False,
}


def wmean(df: pd.DataFrame, keys: List[str], cols: List[str]) -> pd.DataFrame:
    """
    Population-weighted mean using health_system.population_thousands as weights.
    From Section 5.
    """
    w = df["population_thousands"]
    t = df[cols].mul(w, axis=0)
    t[keys] = df[keys]
    t["w"] = w
    g = t.groupby(keys).sum()
    return g[cols].div(g["w"], axis=0).reset_index()


def compute_country_quarter(
    performance: pd.DataFrame,
    health_system: pd.DataFrame,
    date: pd.DataFrame,
) -> pd.DataFrame:
    """
    Step 1: Country-quarter values.
    Population-weighted mean over regions for each country and quarter.
    """
    # Merge performance with health_system to get population weights
    perf_with_pop = performance.merge(
        health_system[["system_id", "population_thousands", "country_id"]],
        on="system_id",
        suffixes=("", "_hs"),
    )
    # Verify country_id matches (already validated at startup)

    # Merge with date to get phase info
    perf_with_date = perf_with_pop.merge(date[["date_id", "year", "quarter", "pandemic_phase"]], on="date_id")

    # Compute weighted means per country per quarter
    keys = ["country_id", "date_id", "year", "quarter", "pandemic_phase"]
    country_quarter = wmean(perf_with_date, keys, PERFORMANCE_METRICS)

    return country_quarter


def compute_country_year_workforce(
    workforce: pd.DataFrame,
    health_system: pd.DataFrame,
    date: pd.DataFrame,
) -> pd.DataFrame:
    """
    Step 1 for workforce: Country-year values.
    Population-weighted mean over regions for each country and survey year.
    """
    wf_with_pop = workforce.merge(
        health_system[["system_id", "population_thousands", "country_id"]],
        on="system_id",
        suffixes=("", "_hs"),
    )

    # Merge with date to get survey_year (already in workforce, but ensure)
    wf_with_date = wf_with_pop.merge(date[["date_id", "year"]], on="date_id")

    keys = ["country_id", "survey_year"]
    country_year = wmean(wf_with_date, keys, WORKFORCE_METRICS)

    return country_year


def compute_country_phase(
    country_quarter: pd.DataFrame,
) -> pd.DataFrame:
    """
    Step 2: Country-phase values.
    Simple mean of country-quarter values within each pandemic phase.
    """
    keys = ["country_id", "pandemic_phase"]
    country_phase = country_quarter.groupby(keys)[PERFORMANCE_METRICS].mean().reset_index()
    return country_phase


def compute_country_year_workforce_phase(
    country_year: pd.DataFrame,
    date: pd.DataFrame,
) -> pd.DataFrame:
    """
    Country-year workforce values with phase assignment.
    Workforce surveys are in Q4, so map survey_year to phase.
    """
    # Map each survey year to its phase (Q4 of that year)
    # Need to find which phase each year's Q4 falls into
    date_q4 = date[date["quarter"] == 4][["year", "pandemic_phase"]].drop_duplicates()
    country_year_phase = country_year.merge(date_q4, left_on="survey_year", right_on="year", how="left")
    return country_year_phase


def compute_country_average(
    country_phase: pd.DataFrame,
) -> pd.DataFrame:
    """
    Step 3: Country-average (global) values.
    Simple mean across countries (each country counts equally).
    """
    # For each phase, compute mean across countries
    global_phase = country_phase.groupby("pandemic_phase")[PERFORMANCE_METRICS].mean().reset_index()
    return global_phase


def compute_group_averages(
    country_phase: pd.DataFrame,
    country: pd.DataFrame,
    group_col: str,
) -> pd.DataFrame:
    """
    Group averages (EU, WHO region, income group) - simple means of country values in that group.
    """
    # Merge country_phase with country to get group membership
    merged = country_phase.merge(
        country[["country_id", group_col]],
        on="country_id"
    )
    group_phase = merged.groupby([group_col, "pandemic_phase"])[PERFORMANCE_METRICS].mean().reset_index()
    return group_phase


def compute_all_aggregations(
    country: pd.DataFrame,
    date: pd.DataFrame,
    health_system: pd.DataFrame,
    performance: pd.DataFrame,
    workforce: pd.DataFrame,
) -> Dict[str, pd.DataFrame]:
    """
    Compute all aggregation tables at startup.
    Returns a dictionary of DataFrames.
    """
    # Step 1: Country-quarter performance
    country_quarter = compute_country_quarter(performance, health_system, date)

    # Step 1: Country-year workforce
    country_year_wf = compute_country_year_workforce(workforce, health_system, date)

    # Step 2: Country-phase performance
    country_phase = compute_country_phase(country_quarter)

    # Step 2: Country-year workforce with phase
    country_year_wf_phase = compute_country_year_workforce_phase(country_year_wf, date)

    # Step 3: Global (country-average) phase means
    global_phase = compute_country_average(country_phase)

    # Group averages
    eu_phase = compute_group_averages(country_phase, country, "is_eu_member")
    who_phase = compute_group_averages(country_phase, country, "who_region")
    income_phase = compute_group_averages(country_phase, country, "income_group")

    return {
        "country_quarter": country_quarter,
        "country_year_workforce": country_year_wf,
        "country_phase": country_phase,
        "country_year_workforce_phase": country_year_wf_phase,
        "global_phase": global_phase,
        "eu_phase": eu_phase,
        "who_phase": who_phase,
        "income_phase": income_phase,
    }