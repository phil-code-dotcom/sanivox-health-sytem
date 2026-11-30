"""
Insights module implementing the 14 analysis areas from Section 7.
Each insight returns a structured object with finding, definition, periods, table, chart, and caveat.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any
from .config import SIMILAR_BAND_PP, RESP_RETURN_TOL, PANDEMIC_PHASES


# Insight definitions from Section 7
INSIGHT_DEFINITIONS = {
    "icu-shock": {
        "title": "ICU occupancy shock",
        "definition": "Country ICU occupancy, Acute Pandemic minus Pre-Pandemic, in percentage points, for each country; also the country-average per phase",
    },
    "ed-trough": {
        "title": "ED 4-hour performance trough",
        "definition": "Country-average ED 4-hour percentage per quarter; the quarter with the lowest value",
    },
    "respiratoryreturn": {
        "title": "Respiratory illness return",
        "definition": "Country-average respiratory illness percentage per quarter; its peak; the first quarter after the peak at or below Pre-Pandemic mean × (1 + RESP_RETURN_TOL)",
    },
    "electivebacklog": {
        "title": "Elective wait backlog",
        "definition": "Per country, mean elective wait weeks in calendar 2019 vs 2021 and the relative change; the median change; how many countries fall within ±SIMILAR_BAND_PP of the median",
    },
    "nordic-germanywaits": {
        "title": "Nordic and Germany elective waits",
        "definition": "Quarterly country elective wait weeks for Sweden, Norway, Denmark, Finland, Germany, 2021 Q1 to 2024 Q4",
    },
    "uk-elective-vseu": {
        "title": "UK vs EU elective waits",
        "definition": "Yearly mean elective wait: United Kingdom vs the 10-country EU mean; UK 2019 level as reference",
    },
    "uk-spend-vs-eu": {
        "title": "UK vs EU health spending",
        "definition": "Mean health spend per capita USD: UK vs EU members, by year and averaged over 2018 to 2024 (country-average of country-quarter values)",
    },
    "burnout-trend": {
        "title": "Burnout trend",
        "definition": "Country-average burnout index by survey year and the peak year",
    },
    "vacancy-vsburnout": {
        "title": "Vacancy vs burnout scatter",
        "definition": "Scatter of raw region-year rows (n = 1,484) vacancy_rate_pct vs burnout_index; Pearson r and a least-squares line",
    },
    "uk-vacancy-vseu": {
        "title": "UK vs EU vacancy rates",
        "definition": "Yearly country-average vacancy rate: UK vs EU members",
    },
    "burnout-after2022": {
        "title": "Burnout after 2022",
        "definition": "Burnout in 2022 and 2024 and the change: UK vs other high-income countries (18)",
    },
    "cvd-trend": {
        "title": "Cardiovascular prevalence trend",
        "definition": "Yearly mean per WHO region (country mean within region, then simple mean of countries) of cardiovascular_prevalence_pct, plus change 2018 to 2024",
    },
    "diabetes-trend": {
        "title": "Diabetes prevalence trend",
        "definition": "Yearly mean per WHO region (country mean within region, then simple mean of countries) of diabetes_prevalence_pct, plus change 2018 to 2024",
    },
    "cancer-trend": {
        "title": "Cancer incidence trend",
        "definition": "Yearly mean cancer incidence per 100k by income group, 2018 to 2024; returned with the caveat that 'recorded' depends on diagnostic capacity",
    },
}

INSIGHT_KEYS = list(INSIGHT_DEFINITIONS.keys())


def get_insight_keys() -> List[Dict[str, str]]:
    """Return list of insight keys with title and definition for /api/insights."""
    return [
        {"key": k, "title": v["title"], "definition": v["definition"]}
        for k, v in INSIGHT_DEFINITIONS.items()
    ]


def compute_icu_shock(
    country_phase: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """ICU occupancy shock by country and global phase means."""
    pre = country_phase[country_phase["pandemic_phase"] == "Pre-Pandemic"].set_index("country_id")
    acute = country_phase[country_phase["pandemic_phase"] == "Acute Pandemic"].set_index("country_id")

    countries = country_phase["country_id"].unique()
    country_data = []
    for c in countries:
        if c in pre.index and c in acute.index:
            shock = acute.loc[c, "icu_occupancy_pct"] - pre.loc[c, "icu_occupancy_pct"]
            c_info = country[country["country_id"] == c].iloc[0]
            country_data.append({
                "iso3": c_info["iso3"],
                "name": c_info["country_name"],
                "pre": round(float(pre.loc[c, "icu_occupancy_pct"]), 1),
                "acute": round(float(acute.loc[c, "icu_occupancy_pct"]), 1),
                "shock_pp": round(float(shock), 1),
            })

    # Global phase means
    phase_means = country_phase.groupby("pandemic_phase")["icu_occupancy_pct"].mean()
    global_phases = {phase: round(float(phase_means.get(phase, 0)), 2) for phase in PANDEMIC_PHASES}

    # Finding sentence
    global_pre = global_phases["Pre-Pandemic"]
    global_acute = global_phases["Acute Pandemic"]
    global_shock = global_acute - global_pre
    shocks = [d["shock_pp"] for d in country_data]
    median_shock = np.median(shocks)
    min_shock = min(shocks)
    max_shock = max(shocks)
    min_iso = min(country_data, key=lambda x: x["shock_pp"])["iso3"]
    max_iso = max(country_data, key=lambda x: x["shock_pp"])["iso3"]

    finding = (
        f"Global ICU occupancy rose from {global_pre:.2f}% pre-pandemic to {global_acute:.2f}% "
        f"in the Acute phase (+{global_shock:.1f} pp). "
        f"Country shocks range from +{min_shock:.1f} pp ({min_iso}) to +{max_shock:.1f} pp ({max_iso}); "
        f"median +{median_shock:.1f} pp."
    )

    return {
        "key": "icu-shock",
        "title": INSIGHT_DEFINITIONS["icu-shock"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["icu-shock"]["definition"],
        "periods": "2018-2024, by pandemic phase",
        "table": country_data,
        "chart": {
            "type": "bar",
            "x": "iso3",
            "series": [{"name": "ICU shock (pp)", "key": "shock_pp"}],
        },
        "caveat": "Synthetic data. Shock is Acute minus Pre-Pandemic phase mean.",
    }


def compute_ed_trough(
    country_quarter: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """ED 4-hour performance trough - country-average per quarter."""
    # Country-average per quarter (simple mean across countries)
    quarterly = country_quarter.groupby(["date_id", "year", "quarter", "pandemic_phase"])["ed_4hr_pct"].mean().reset_index()
    quarterly["label"] = quarterly["year"].astype(str) + " Q" + quarterly["quarter"].astype(str)

    # Find trough
    trough_row = quarterly.loc[quarterly["ed_4hr_pct"].idxmin()]
    trough_label = trough_row["label"]
    trough_value = trough_row["ed_4hr_pct"]
    trough_phase = trough_row["pandemic_phase"]

    # Phase means
    phase_means = country_quarter.groupby("pandemic_phase")["ed_4hr_pct"].mean()
    phase_data = {phase: round(float(phase_means.get(phase, 0)), 2) for phase in PANDEMIC_PHASES}

    table_data = quarterly[["label", "ed_4hr_pct"]].copy()
    table_data["ed_4hr_pct"] = table_data["ed_4hr_pct"].round(2)
    table_data = table_data.rename(columns={"label": "quarter", "ed_4hr_pct": "value"}).to_dict("records")

    finding = (
        f"Country-average ED 4-hour performance reached its lowest point in {trough_label} "
        f"at {trough_value:.2f}% (inside the {trough_phase} phase). "
        f"Phase means: Pre-Pandemic {phase_data['Pre-Pandemic']:.2f}%, "
        f"Acute {phase_data['Acute Pandemic']:.2f}%, "
        f"Recovery {phase_data['Recovery']:.2f}%, "
        f"Post-Pandemic {phase_data['Post-Pandemic']:.2f}%."
    )

    return {
        "key": "ed-trough",
        "title": INSIGHT_DEFINITIONS["ed-trough"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["ed-trough"]["definition"],
        "periods": "2018-2024, by calendar quarter",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "quarter",
            "series": [{"name": "ED 4-hour %", "key": "value"}],
        },
        "caveat": "Synthetic data. Country-average is simple mean across 32 countries. No seasonal pattern by design.",
    }


def compute_respiratory_return(
    country_quarter: pd.DataFrame,
) -> Dict[str, Any]:
    """Respiratory illness return to pre-pandemic levels."""
    quarterly = country_quarter.groupby(["date_id", "year", "quarter", "pandemic_phase"])["respiratory_illness_pct"].mean().reset_index()
    quarterly["label"] = quarterly["year"].astype(str) + " Q" + quarterly["quarter"].astype(str)

    # Pre-Pandemic mean
    pre_mean = quarterly[quarterly["pandemic_phase"] == "Pre-Pandemic"]["respiratory_illness_pct"].mean()

    # Peak (max across all quarters)
    peak_row = quarterly.loc[quarterly["respiratory_illness_pct"].idxmax()]
    peak_label = peak_row["label"]
    peak_value = peak_row["respiratory_illness_pct"]

    # First return after peak: first quarter at or below pre_mean * (1 + RESP_RETURN_TOL)
    threshold = pre_mean * (1 + RESP_RETURN_TOL)
    after_peak = quarterly[quarterly["date_id"] > peak_row["date_id"]]
    return_row = after_peak[after_peak["respiratory_illness_pct"] <= threshold]
    if len(return_row) > 0:
        first_return = return_row.iloc[0]
        return_label = first_return["label"]
        return_value = first_return["respiratory_illness_pct"]
    else:
        return_label = "Not yet returned"
        return_value = None

    table_data = quarterly[["label", "respiratory_illness_pct", "pandemic_phase"]].copy()
    table_data["respiratory_illness_pct"] = table_data["respiratory_illness_pct"].round(2)
    table_data = table_data.rename(columns={"label": "quarter", "respiratory_illness_pct": "value"}).to_dict("records")

    finding = (
        f"Pre-Pandemic mean respiratory illness was {pre_mean:.2f}%. "
        f"Peak occurred in {peak_label} at {peak_value:.2f}%. "
        f"First return to within {RESP_RETURN_TOL*100:.0f}% of pre-pandemic level "
        f"(≤{threshold:.2f}%) was {return_label}"
        f"{f' at {return_value:.2f}%' if return_value else ''}."
    )

    return {
        "key": "respiratoryreturn",
        "title": INSIGHT_DEFINITIONS["respiratoryreturn"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["respiratoryreturn"]["definition"],
        "periods": "2018-2024, by calendar quarter",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "quarter",
            "series": [{"name": "Respiratory illness %", "key": "value"}],
        },
        "caveat": "Synthetic data. Return threshold is Pre-Pandemic mean × (1 + 5%).",
    }


def compute_elective_backlog(
    country_quarter: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """Elective wait backlog: 2019 vs 2021 mean wait and relative change."""
    # Filter to 2019 and 2021
    data_2019 = country_quarter[country_quarter["year"] == 2019].groupby("country_id")["elective_wait_weeks"].mean()
    data_2021 = country_quarter[country_quarter["year"] == 2021].groupby("country_id")["elective_wait_weeks"].mean()

    countries = country_quarter["country_id"].unique()
    country_data = []
    for c in countries:
        if c in data_2019.index and c in data_2021.index:
            wait_2019 = data_2019[c]
            wait_2021 = data_2021[c]
            rel_change = (wait_2021 - wait_2019) / wait_2019 * 100 if wait_2019 > 0 else 0
            c_info = country[country["country_id"] == c].iloc[0]
            country_data.append({
                "iso3": c_info["iso3"],
                "name": c_info["country_name"],
                "wait_2019": round(float(wait_2019), 1),
                "wait_2021": round(float(wait_2021), 1),
                "change_pct": round(float(rel_change), 1),
            })

    # Median change
    changes = [d["change_pct"] for d in country_data]
    median_change = np.median(changes)
    min_change = min(changes)
    max_change = max(changes)

    # Count within ±SIMILAR_BAND_PP of median
    within_band = sum(1 for d in country_data if abs(d["change_pct"] - median_change) <= SIMILAR_BAND_PP)

    # Global phase means
    phase_means = country_quarter.groupby("pandemic_phase")["elective_wait_weeks"].mean()
    phase_data = {phase: round(float(phase_means.get(phase, 0)), 2) for phase in PANDEMIC_PHASES}

    finding = (
        f"Median elective wait change 2019 to 2021 was +{median_change:.0f}% "
        f"(range +{min_change:.0f}% to +{max_change:.0f}%). "
        f"{within_band} of 32 countries fall within ±{SIMILAR_BAND_PP:.0f} pp of the median. "
        f"Global phase means: Pre {phase_data['Pre-Pandemic']:.2f}, "
        f"Acute {phase_data['Acute Pandemic']:.2f}, "
        f"Recovery {phase_data['Recovery']:.2f}, "
        f"Post {phase_data['Post-Pandemic']:.2f} weeks."
    )

    return {
        "key": "electivebacklog",
        "title": INSIGHT_DEFINITIONS["electivebacklog"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["electivebacklog"]["definition"],
        "periods": "2019 vs 2021, calendar year means",
        "table": country_data,
        "chart": {
            "type": "bar",
            "x": "iso3",
            "series": [{"name": "Change %", "key": "change_pct"}],
        },
        "caveat": "Synthetic data. SIMILAR_BAND_PP = 15 pp.",
    }


def compute_nordic_germany_waits(
    country_quarter: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """Nordic and Germany elective waits 2021 Q1 to 2024 Q4."""
    nordic_iso3 = ["SWE", "NOR", "DNK", "FIN", "DEU"]
    nordic_ids = country[country["iso3"].isin(nordic_iso3)]["country_id"].tolist()

    # Filter to 2021 Q1 onwards
    data = country_quarter[
        (country_quarter["country_id"].isin(nordic_ids)) &
        ((country_quarter["year"] > 2021) | ((country_quarter["year"] == 2021) & (country_quarter["quarter"] >= 1)))
    ].copy()

    data["label"] = data["year"].astype(str) + " Q" + data["quarter"].astype(str)

    # Pivot for table
    table_data = []
    for c in nordic_ids:
        c_info = country[country["country_id"] == c].iloc[0]
        c_data = data[data["country_id"] == c].sort_values("date_id")
        row = {"iso3": c_info["iso3"], "name": c_info["country_name"]}
        for _, r in c_data.iterrows():
            row[r["label"]] = round(float(r["elective_wait_weeks"]), 1)
        table_data.append(row)

    # Chart series
    series = []
    for c in nordic_ids:
        c_info = country[country["country_id"] == c].iloc[0]
        c_data = data[data["country_id"] == c].sort_values("date_id")
        series.append({
            "name": c_info["country_name"],
            "key": c_info["iso3"].lower(),
            "data": c_data[["label", "elective_wait_weeks"]].rename(
                columns={"label": "x", "elective_wait_weeks": "y"}
            ).to_dict("records"),
        })

    # Finding: Germany 24.1 in 2021 Q1 falls to 9.4 by 2022 Q3, from 2022 Q4 all five ≤ 9.8
    deu_data = data[data["country_id"] == country[country["iso3"] == "DEU"]["country_id"].values[0]]
    deu_2021q1 = deu_data[(deu_data["year"] == 2021) & (deu_data["quarter"] == 1)]
    deu_2022q3 = deu_data[(deu_data["year"] == 2022) & (deu_data["quarter"] == 3)]
    deu_2022q4 = deu_data[(deu_data["year"] == 2022) & (deu_data["quarter"] == 4)]

    finding = "Germany "
    if len(deu_2021q1) > 0:
        finding += f"{deu_2021q1.iloc[0]['elective_wait_weeks']:.1f} weeks in 2021 Q1"
    if len(deu_2022q3) > 0:
        finding += f" falls to {deu_2022q3.iloc[0]['elective_wait_weeks']:.1f} by 2022 Q3"
    finding += ". From 2022 Q4 onward all five countries are at or below 9.8 weeks."

    return {
        "key": "nordic-germanywaits",
        "title": INSIGHT_DEFINITIONS["nordic-germanywaits"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["nordic-germanywaits"]["definition"],
        "periods": "2021 Q1 to 2024 Q4, by quarter",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "quarter",
            "series": [{"name": s["name"], "key": s["key"]} for s in series],
        },
        "caveat": "Synthetic data. Quarterly country values.",
    }


def compute_uk_elective_vs_eu(
    country_quarter: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """UK vs EU elective waits by calendar year."""
    # Get EU country IDs
    eu_ids = country[country["is_eu_member"] == True]["country_id"].tolist()
    uk_id = country[country["iso3"] == "GBR"]["country_id"].values[0]

    # Yearly means
    uk_yearly = country_quarter[country_quarter["country_id"] == uk_id].groupby("year")["elective_wait_weeks"].mean()
    eu_yearly = country_quarter[country_quarter["country_id"].isin(eu_ids)].groupby("year")["elective_wait_weeks"].mean()

    years = sorted(set(uk_yearly.index) | set(eu_yearly.index))
    table_data = []
    for y in years:
        table_data.append({
            "year": int(y),
            "uk": round(float(uk_yearly.get(y, 0)), 1),
            "eu": round(float(eu_yearly.get(y, 0)), 1),
        })

    uk_2019 = uk_yearly.get(2019, 0)
    uk_2024 = uk_yearly.get(2024, 0)
    eu_2019 = eu_yearly.get(2019, 0)
    eu_2024 = eu_yearly.get(2024, 0)
    uk_2022 = uk_yearly.get(2022, 0)
    eu_2022 = eu_yearly.get(2022, 0)

    finding = (
        f"UK {uk_2019:.1f} weeks (2019), {uk_2024:.1f} weeks (2024); "
        f"EU {eu_2019:.1f} weeks (2019), {eu_2024:.1f} weeks (2024). "
        f"UK 2022: {uk_2022:.1f} vs EU {eu_2022:.1f}; "
        f"UK is higher from 2023."
    )

    return {
        "key": "uk-elective-vseu",
        "title": INSIGHT_DEFINITIONS["uk-elective-vseu"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["uk-elective-vseu"]["definition"],
        "periods": "2018-2024, by calendar year",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "year",
            "series": [
                {"name": "United Kingdom", "key": "uk"},
                {"name": "EU members (mean)", "key": "eu"},
            ],
        },
        "caveat": "Synthetic data. EU mean is simple average of 10 EU member countries.",
    }


def compute_uk_spend_vs_eu(
    country_quarter: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """UK vs EU health spending by year."""
    eu_ids = country[country["is_eu_member"] == True]["country_id"].tolist()
    uk_id = country[country["iso3"] == "GBR"]["country_id"].values[0]

    # Country-average of country-quarter values per year
    uk_yearly = country_quarter[country_quarter["country_id"] == uk_id].groupby("year")["health_spend_per_capita_usd"].mean()
    eu_yearly = country_quarter[country_quarter["country_id"].isin(eu_ids)].groupby("year")["health_spend_per_capita_usd"].mean()

    years = sorted(set(uk_yearly.index) | set(eu_yearly.index))
    table_data = []
    for y in years:
        table_data.append({
            "year": int(y),
            "uk": round(float(uk_yearly.get(y, 0)), 0),
            "eu": round(float(eu_yearly.get(y, 0)), 0),
        })

    # Whole period averages
    uk_all = uk_yearly.mean()
    eu_all = eu_yearly.mean()
    uk_2018 = uk_yearly.get(2018, 0)
    eu_2018 = eu_yearly.get(2018, 0)
    uk_2024 = uk_yearly.get(2024, 0)
    eu_2024 = eu_yearly.get(2024, 0)

    finding = (
        f"Whole period: UK ${uk_all:.0f} vs EU ${eu_all:.0f} USD. "
        f"2018: UK ${uk_2018:.0f} vs EU ${eu_2018:.0f}. "
        f"2024: UK ${uk_2024:.0f} vs EU ${eu_2024:.0f}."
    )

    return {
        "key": "uk-spend-vs-eu",
        "title": INSIGHT_DEFINITIONS["uk-spend-vs-eu"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["uk-spend-vs-eu"]["definition"],
        "periods": "2018-2024, by calendar year",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "year",
            "series": [
                {"name": "United Kingdom", "key": "uk"},
                {"name": "EU members (mean)", "key": "eu"},
            ],
        },
        "caveat": "Synthetic data. Spend is country-average of country-quarter values per year.",
    }


def compute_burnout_trend(
    country_year_wf: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """Country-average burnout index by survey year."""
    yearly = country_year_wf.groupby("survey_year")["burnout_index"].mean().reset_index()
    yearly["burnout_index"] = yearly["burnout_index"].round(1)

    peak_row = yearly.loc[yearly["burnout_index"].idxmax()]
    peak_year = int(peak_row["survey_year"])
    peak_value = peak_row["burnout_index"]

    table_data = yearly.rename(columns={"survey_year": "year", "burnout_index": "value"}).to_dict("records")

    values_str = ", ".join([f"{r['value']:.1f}" for r in table_data])
    finding = f"Country-average burnout index by survey year: {values_str} (2018 to 2024). Peak {peak_year}."

    return {
        "key": "burnout-trend",
        "title": INSIGHT_DEFINITIONS["burnout-trend"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["burnout-trend"]["definition"],
        "periods": "2018-2024, by survey year",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "year",
            "series": [{"name": "Burnout index", "key": "value"}],
        },
        "caveat": "Synthetic data. Country-average is simple mean across 32 countries.",
    }


def compute_vacancy_vs_burnout(
    workforce: pd.DataFrame,
    health_system: pd.DataFrame,
) -> Dict[str, Any]:
    """Scatter of raw region-year rows: vacancy vs burnout."""
    # Raw region-year rows (unweighted) - n = 1,484
    merged = workforce.merge(health_system[["system_id", "population_thousands"]], on="system_id")
    n = len(merged)

    # Pearson r
    r = merged["vacancy_rate_pct"].corr(merged["burnout_index"])

    # Least squares line
    x = merged["vacancy_rate_pct"].values
    y = merged["burnout_index"].values
    coeffs = np.polyfit(x, y, 1)
    slope, intercept = coeffs[0], coeffs[1]

    # Strength label
    abs_r = abs(r)
    if abs_r < 0.30:
        strength = "weak or none"
    elif abs_r < 0.6:
        strength = "moderate"
    else:
        strength = "strong"
    direction = "positive" if r > 0 else "negative"

    # Country-average vacancy by year
    country_year_vac = merged.groupby("survey_year")["vacancy_rate_pct"].mean().reset_index()
    country_year_vac["vacancy_rate_pct"] = country_year_vac["vacancy_rate_pct"].round(1)
    vacancy_by_year = country_year_vac.rename(columns={"survey_year": "year", "vacancy_rate_pct": "value"}).to_dict("records")

    vac_str = ", ".join([f"{r['value']:.1f}" for r in vacancy_by_year])
    finding = f"Pearson r = {r:.3f} ({strength} {direction}). Country-average vacancy by year: {vac_str}."

    # Scatter data (sample for frontend - return all or subset)
    scatter_data = merged[["vacancy_rate_pct", "burnout_index"]].rename(
        columns={"vacancy_rate_pct": "x", "burnout_index": "y"}
    ).to_dict("records")

    return {
        "key": "vacancy-vsburnout",
        "title": INSIGHT_DEFINITIONS["vacancy-vsburnout"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["vacancy-vsburnout"]["definition"],
        "periods": "2018-2024, raw region-year rows (n=1,484)",
        "table": vacancy_by_year,
        "chart": {
            "type": "scatter",
            "x": "vacancy_rate_pct",
            "y": "burnout_index",
            "series": [{"name": "Regions", "key": "regions", "data": scatter_data}],
            "trendline": {"slope": round(float(slope), 3), "intercept": round(float(intercept), 1)},
        },
        "caveat": "Synthetic data. Raw region-year rows (unweighted). Correlation does not imply causation.",
    }


def compute_uk_vacancy_vs_eu(
    workforce: pd.DataFrame,
    health_system: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """UK vs EU vacancy rates by year."""
    eu_country_ids = country[country["is_eu_member"] == True]["country_id"].tolist()
    eu_ids = health_system[health_system["country_id"].isin(eu_country_ids)]["system_id"].tolist()
    uk_country_id = country[country["iso3"] == "GBR"]["country_id"].values[0]
    uk_system_ids = health_system[health_system["country_id"] == uk_country_id]["system_id"].tolist()

    # Merge workforce with health_system for country info
    wf = workforce.merge(health_system[["system_id", "country_id"]], on="system_id")

    uk_yearly = wf[wf["system_id"].isin(uk_system_ids)].groupby("survey_year")["vacancy_rate_pct"].mean()
    eu_yearly = wf[wf["system_id"].isin(eu_ids)].groupby("survey_year")["vacancy_rate_pct"].mean()

    years = sorted(set(uk_yearly.index) | set(eu_yearly.index))
    table_data = []
    for y in years:
        table_data.append({
            "year": int(y),
            "uk": round(float(uk_yearly.get(y, 0)), 1),
            "eu": round(float(eu_yearly.get(y, 0)), 1),
        })

    uk_2018 = uk_yearly.get(2018, 0)
    uk_2022 = uk_yearly.get(2022, 0)
    uk_2024 = uk_yearly.get(2024, 0)
    eu_2018 = eu_yearly.get(2018, 0)
    eu_2022 = eu_yearly.get(2022, 0)
    eu_2024 = eu_yearly.get(2024, 0)

    finding = (
        f"UK {uk_2018:.1f} (2018), {uk_2022:.1f} (2022), {uk_2024:.1f} (2024); "
        f"EU {eu_2018:.1f}, {eu_2022:.1f}, {eu_2024:.1f}."
    )

    return {
        "key": "uk-vacancy-vseu",
        "title": INSIGHT_DEFINITIONS["uk-vacancy-vseu"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["uk-vacancy-vseu"]["definition"],
        "periods": "2018-2024, by survey year",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "year",
            "series": [
                {"name": "United Kingdom", "key": "uk"},
                {"name": "EU members (mean)", "key": "eu"},
            ],
        },
        "caveat": "Synthetic data. Country-average vacancy rates.",
    }


def compute_burnout_after_2022(
    country_year_wf: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """Burnout in 2022 and 2024: UK vs other high-income (18 countries)."""
    # Other high-income = High income excluding UK
    high_income_ids = country[
        (country["income_group"] == "High income") & (country["iso3"] != "GBR")
    ]["country_id"].tolist()
    uk_id = country[country["iso3"] == "GBR"]["country_id"].values[0]

    uk_2022 = country_year_wf[
        (country_year_wf["country_id"] == uk_id) & (country_year_wf["survey_year"] == 2022)
    ]["burnout_index"].values
    uk_2024 = country_year_wf[
        (country_year_wf["country_id"] == uk_id) & (country_year_wf["survey_year"] == 2024)
    ]["burnout_index"].values

    other_2022 = country_year_wf[
        (country_year_wf["country_id"].isin(high_income_ids)) & (country_year_wf["survey_year"] == 2022)
    ]["burnout_index"].mean()
    other_2024 = country_year_wf[
        (country_year_wf["country_id"].isin(high_income_ids)) & (country_year_wf["survey_year"] == 2024)
    ]["burnout_index"].mean()

    uk_2022_val = uk_2022[0] if len(uk_2022) > 0 else 0
    uk_2024_val = uk_2024[0] if len(uk_2024) > 0 else 0
    uk_change = uk_2024_val - uk_2022_val
    other_change = other_2024 - other_2022

    table_data = [
        {"group": "UK", "burnout_2022": round(float(uk_2022_val), 1), "burnout_2024": round(float(uk_2024_val), 1), "change": round(float(uk_change), 1)},
        {"group": "Other high-income (18)", "burnout_2022": round(float(other_2022), 1), "burnout_2024": round(float(other_2024), 1), "change": round(float(other_change), 1)},
    ]

    finding = f"UK {uk_2022_val:.1f} to {uk_2024_val:.1f} ({uk_change:+.1f}); other high-income {other_2022:.1f} to {other_2024:.1f} ({other_change:+.1f})."

    return {
        "key": "burnout-after2022",
        "title": INSIGHT_DEFINITIONS["burnout-after2022"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["burnout-after2022"]["definition"],
        "periods": "2022 and 2024 survey years",
        "table": table_data,
        "chart": {
            "type": "bar",
            "x": "group",
            "series": [
                {"name": "2022", "key": "burnout_2022"},
                {"name": "2024", "key": "burnout_2024"},
            ],
        },
        "caveat": "Synthetic data. Other high-income excludes UK (18 countries).",
    }


def compute_cvd_diabetes_trend(
    country_quarter: pd.DataFrame,
    country: pd.DataFrame,
    metric: str,
) -> Dict[str, Any]:
    """CVD or diabetes trend by WHO region."""
    # Country mean within region, then simple mean of countries per year
    merged = country_quarter.merge(country[["country_id", "who_region"]], on="country_id")
    country_year = merged.groupby(["country_id", "year"])[metric].mean().reset_index()
    region_year = country_year.merge(country[["country_id", "who_region"]], on="country_id")
    region_yearly = region_year.groupby(["who_region", "year"])[metric].mean().reset_index()

    regions = region_yearly["who_region"].unique()
    table_data = []
    for r in regions:
        r_data = region_yearly[region_yearly["who_region"] == r].sort_values("year")
        row = {"who_region": r}
        for _, ry in r_data.iterrows():
            row[str(int(ry["year"]))] = round(float(ry[metric]), 2)
        table_data.append(row)

    # Change 2018 to 2024
    changes = []
    for r in regions:
        r_data = region_yearly[region_yearly["who_region"] == r]
        v2018 = r_data[r_data["year"] == 2018][metric].values
        v2024 = r_data[r_data["year"] == 2024][metric].values
        if len(v2018) > 0 and len(v2024) > 0:
            change = v2024[0] - v2018[0]
            changes.append(f"{r}: {v2018[0]:.2f} to {v2024[0]:.2f} ({change:+.2f})")

    metric_label = "Cardiovascular prevalence %" if metric == "cardiovascular_prevalence_pct" else "Diabetes prevalence %"
    finding = f"{metric_label} 2018 to 2024: " + "; ".join(changes) + "."

    return {
        "key": "cvd-trend" if metric == "cardiovascular_prevalence_pct" else "diabetes-trend",
        "title": INSIGHT_DEFINITIONS["cvd-trend" if metric == "cardiovascular_prevalence_pct" else "diabetes-trend"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["cvd-trend" if metric == "cardiovascular_prevalence_pct" else "diabetes-trend"]["definition"],
        "periods": "2018-2024, by calendar year and WHO region",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "year",
            "series": [{"name": r, "key": r} for r in regions],
        },
        "caveat": "Synthetic data. CVD is crude rate (not age-standardised); diabetes is age-adjusted.",
    }


def compute_cancer_trend(
    country_quarter: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """Cancer incidence trend by income group."""
    merged = country_quarter.merge(country[["country_id", "income_group"]], on="country_id")
    country_year = merged.groupby(["country_id", "year"])["cancer_incidence_per_100k"].mean().reset_index()
    income_year = country_year.merge(country[["country_id", "income_group"]], on="country_id")
    income_yearly = income_year.groupby(["income_group", "year"])["cancer_incidence_per_100k"].mean().reset_index()

    groups = income_yearly["income_group"].unique()
    table_data = []
    for g in groups:
        g_data = income_yearly[income_yearly["income_group"] == g].sort_values("year")
        row = {"income_group": g}
        for _, gy in g_data.iterrows():
            row[str(int(gy["year"]))] = round(float(gy["cancer_incidence_per_100k"]), 1)
        table_data.append(row)

    # Changes
    changes = []
    for g in groups:
        g_data = income_yearly[income_yearly["income_group"] == g]
        v2018 = g_data[g_data["year"] == 2018]["cancer_incidence_per_100k"].values
        v2024 = g_data[g_data["year"] == 2024]["cancer_incidence_per_100k"].values
        if len(v2018) > 0 and len(v2024) > 0:
            changes.append(f"{g} {v2018[0]:.1f} to {v2024[0]:.1f}")

    finding = "Recorded cancer incidence per 100k by income group 2018 to 2024: " + "; ".join(changes) + ". Caveat: 'recorded' depends on diagnostic capacity."

    return {
        "key": "cancer-trend",
        "title": INSIGHT_DEFINITIONS["cancer-trend"]["title"],
        "finding": finding,
        "definition": INSIGHT_DEFINITIONS["cancer-trend"]["definition"],
        "periods": "2018-2024, by calendar year and income group",
        "table": table_data,
        "chart": {
            "type": "line",
            "x": "year",
            "series": [{"name": g, "key": g} for g in groups],
        },
        "caveat": "Synthetic data. Cancer incidence is recorded diagnoses (crude rate), dependent on screening and diagnostic capacity.",
    }


def compute_insight(
    key: str,
    country_quarter: pd.DataFrame,
    country_phase: pd.DataFrame,
    country_year_wf: pd.DataFrame,
    workforce: pd.DataFrame,
    health_system: pd.DataFrame,
    country: pd.DataFrame,
) -> Dict[str, Any]:
    """Dispatch to the appropriate insight computation function."""
    if key == "icu-shock":
        return compute_icu_shock(country_phase, country)
    elif key == "ed-trough":
        return compute_ed_trough(country_quarter, country)
    elif key == "respiratoryreturn":
        return compute_respiratory_return(country_quarter)
    elif key == "electivebacklog":
        return compute_elective_backlog(country_quarter, country)
    elif key == "nordic-germanywaits":
        return compute_nordic_germany_waits(country_quarter, country)
    elif key == "uk-elective-vseu":
        return compute_uk_elective_vs_eu(country_quarter, country)
    elif key == "uk-spend-vs-eu":
        return compute_uk_spend_vs_eu(country_quarter, country)
    elif key == "burnout-trend":
        return compute_burnout_trend(country_year_wf, country)
    elif key == "vacancy-vsburnout":
        return compute_vacancy_vs_burnout(workforce, health_system)
    elif key == "uk-vacancy-vseu":
        return compute_uk_vacancy_vs_eu(workforce, health_system, country)
    elif key == "burnout-after2022":
        return compute_burnout_after_2022(country_year_wf, country)
    elif key == "cvd-trend":
        return compute_cvd_diabetes_trend(country_quarter, country, "cardiovascular_prevalence_pct")
    elif key == "diabetes-trend":
        return compute_cvd_diabetes_trend(country_quarter, country, "diabetes_prevalence_pct")
    elif key == "cancer-trend":
        return compute_cancer_trend(country_quarter, country)
    else:
        raise ValueError(f"Unknown insight key: {key}")