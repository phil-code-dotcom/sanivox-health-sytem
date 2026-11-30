"""
Main FastAPI application for Health System Resilience Navigator.
"""
import json
import logging
import os
import pandas as pd
import re
from contextlib import asynccontextmanager
from datetime import datetime
from time import monotonic
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import settings, SYNTHETIC_FOOTER, PANDEMIC_PHASES, ICU_PRESSURE_THRESHOLD, WEAK_CORR_ABS
from .data import create_store, DataStore
from .aggregate import (
    compute_all_aggregations,
    PERFORMANCE_METRICS,
    WORKFORCE_METRICS,
    HIGHER_IS_WORSE,
)
from .scoring import compute_all_scores
from .insights import compute_insight, get_insight_keys, INSIGHT_KEYS
from .briefing import generate_country_briefing, clear_briefing_cache
from .briefing import llm
from .briefing.facts import build_facts
from .briefing.chat_prompts import CHAT_SYSTEM_PROMPT
from .schemas import (
    Envelope, Meta, HealthResponse, MetaResponse, CountriesResponse,
    ScorecardResponse, TimeseriesResponse, RegionsResponse, DriversResponse,
    InsightsListResponse, InsightResponse, BriefingResponse,
    PhaseInfo, MetricCatalogue, ConstantsInfo, MethodText,
    PhaseTableRow, WorkforceData, PeerMetric, PeersData,
    WasteProxies, EfficiencyData, MethodTextScorecard,
    DriverPair, DriverCountry, InsightListItem, InsightChart,
    CountryListItem, ScorecardCountry, TimeseriesSeries, RegionData,
    CountryComparisonResponse, CountryComparisonItem,
    VersionResponse, ChatRequest, ChatResponse, ChatViewContext,
)
from .upload_analysis import (
    CSV_TEMPLATE,
    MAX_UPLOAD_BYTES,
    UploadValidationError,
    analyze_upload as analyze_uploaded_csv,
    preview_upload as preview_uploaded_csv,
)

logger = logging.getLogger(__name__)

# Global store
store: Optional[DataStore] = None
aggregations: dict = {}
scores: dict = {}
_chat_context_cache: Optional[str] = None
_chat_requests_by_client: dict[str, list[float]] = {}
_CHAT_SCOPE_REPLY = (
    "I can help with the Sanivox dashboard, its synthetic health-system data, "
    "country scores, metrics, comparisons, insights, and how to use the site. "
    "What would you like to explore?"
)
_CHAT_SITE_TERMS = {
    "sanivox", "dashboard", "site", "app", "data", "dataset", "synthetic",
    "score", "scores", "strain", "recovery", "efficiency", "quadrant",
    "icu", "occupancy", "ed", "emergency", "elective", "wait", "spend",
    "workforce", "doctor", "doctors", "nurse", "nurses", "vacancy",
    "burnout", "readmission", "mortality", "hospital", "region", "regions",
    "country", "countries", "compare", "comparison", "insight", "insights",
    "driver", "drivers", "metric", "metrics", "chart", "graph", "trend",
    "correlation", "correlations", "pandemic", "phase", "waste", "proxy",
    "proxies", "performance", "population", "beds", "healthcare",
    "health", "system", "systems", "indicator", "indicators", "associated",
    "association", "patterns", "pattern", "findings", "summarize", "summarise",
    "administrator", "administrators", "investigate", "investigation",
    "differences", "difference", "weaker", "weakest", "stronger", "strongest",
}
_CHAT_FOLLOW_UPS = {
    "why", "why is that", "how", "how so", "what does that mean",
    "what do you mean", "can you explain", "can you explain that",
    "explain that", "explain more", "tell me more", "tell me more about it",
    "go on", "is that all", "anything else", "what about that", "what about it",
    "what about this", "what about these", "which one", "can you elaborate", "elaborate",
}
_CHAT_INSIGHT_TERMS = {
    "icu-shock": ("icu", "occupancy"),
    "ed-trough": ("ed", "emergency", "4-hour", "four-hour"),
    "respiratoryreturn": ("respiratory",),
    "electivebacklog": ("elective", "backlog", "wait"),
    "nordic-germanywaits": ("nordic", "sweden", "norway", "denmark", "finland", "germany"),
    "uk-elective-vseu": ("uk", "united kingdom", "eu", "european union", "elective", "wait"),
    "uk-spend-vs-eu": ("uk", "united kingdom", "eu", "european union", "spend", "spending"),
    "burnout-trend": ("burnout",),
    "vacancy-vsburnout": ("vacancy", "burnout"),
    "uk-vacancy-vseu": ("uk", "united kingdom", "eu", "european union", "vacancy"),
    "burnout-after2022": ("burnout", "2022"),
    "cvd-trend": ("cardiovascular", "cvd"),
    "diabetes-trend": ("diabetes",),
    "cancer-trend": ("cancer",),
}
_CHAT_METRIC_TERMS = {
    "beds_per_1000": ("hospital beds", "beds per 1000", "beds"),
    "workforce_density": ("workforce density", "staff density"),
    "icu_occupancy_pct": ("icu occupancy", "icu", "occupancy"),
    "ed_4hr_pct": ("ed 4 hour", "4 hour", "four hour", "ed", "emergency"),
    "elective_wait_weeks": ("elective", "wait", "waiting", "backlog"),
    "excess_mortality_per_100k": ("excess mortality",),
    "mortality_per_1000": ("mortality rate", "mortality"),
    "readmission_30d_pct": ("readmission", "readmissions"),
    "avg_length_of_stay_days": ("average length of stay", "length of stay", "los"),
    "cardiovascular_prevalence_pct": ("cardiovascular", "cvd"),
    "diabetes_prevalence_pct": ("diabetes",),
    "cancer_incidence_per_100k": ("cancer incidence", "cancer"),
    "respiratory_illness_pct": ("respiratory illness", "respiratory"),
    "health_spend_per_capita_usd": ("health spend", "spend", "spending", "expenditure", "cost"),
    "doctors_per_1000": ("doctor density", "doctors", "doctor"),
    "nurses_per_1000": ("nurse density", "nurses", "nurse"),
    "vacancy_rate_pct": ("vacancy", "vacancies"),
    "burnout_index": ("burnout",),
    "international_recruit_pct": ("international recruitment", "international recruits"),
}
_CHAT_METRIC_DETAILS = {
    "beds_per_1000": ("Hospital beds per 1,000 people", "per 1,000"),
    "workforce_density": ("Doctors and nurses per 1,000 people", "per 1,000"),
    "icu_occupancy_pct": ("ICU occupancy", "%"),
    "ed_4hr_pct": ("ED 4-hour performance", "%"),
    "elective_wait_weeks": ("Elective wait", "weeks"),
    "excess_mortality_per_100k": ("Excess mortality", "per 100k"),
    "mortality_per_1000": ("Mortality rate", "per 1,000"),
    "readmission_30d_pct": ("30-day readmission", "%"),
    "avg_length_of_stay_days": ("Average length of stay", "days"),
    "cardiovascular_prevalence_pct": ("Cardiovascular prevalence", "%"),
    "diabetes_prevalence_pct": ("Diabetes prevalence", "%"),
    "cancer_incidence_per_100k": ("Cancer incidence", "per 100k"),
    "respiratory_illness_pct": ("Respiratory illness", "%"),
    "health_spend_per_capita_usd": ("Health spend per capita", "USD"),
    "doctors_per_1000": ("Doctors per 1,000 people", "per 1,000"),
    "nurses_per_1000": ("Nurses per 1,000 people", "per 1,000"),
    "vacancy_rate_pct": ("Vacancy rate", "%"),
    "burnout_index": ("Burnout index", "index"),
    "international_recruit_pct": ("International recruitment", "%"),
}
_CHAT_METRIC_MEANINGS = {
    "beds_per_1000": "Hospital bed supply relative to population.",
    "workforce_density": "Doctors and nurses per 1,000 people, calculated by adding their two density measures.",
    "icu_occupancy_pct": "The percentage of intensive-care capacity in use.",
    "ed_4hr_pct": "The emergency-department four-hour performance measure; higher values indicate better performance.",
    "elective_wait_weeks": "Average wait for elective care, measured in weeks.",
    "excess_mortality_per_100k": "Excess mortality per 100,000 people.",
    "mortality_per_1000": "Mortality per 1,000 people.",
    "readmission_30d_pct": "The percentage of patients readmitted within 30 days.",
    "avg_length_of_stay_days": "Average inpatient length of stay, measured in days.",
    "cardiovascular_prevalence_pct": "Recorded cardiovascular prevalence as a percentage.",
    "diabetes_prevalence_pct": "Recorded diabetes prevalence as a percentage.",
    "cancer_incidence_per_100k": "Recorded cancer incidence per 100,000 people.",
    "respiratory_illness_pct": "Recorded respiratory illness as a percentage.",
    "health_spend_per_capita_usd": "Health spending per person, measured in US dollars.",
    "doctors_per_1000": "Doctors per 1,000 people.",
    "nurses_per_1000": "Nurses per 1,000 people.",
    "vacancy_rate_pct": "The percentage of workforce posts recorded as vacant.",
    "burnout_index": "The dataset's workforce burnout index; it is not a clinical measure.",
    "international_recruit_pct": "The percentage associated with international workforce recruitment.",
}
_CHAT_CONTEXT_ONLY_METRICS = {
    "beds_per_1000",
    "health_spend_per_capita_usd",
    "workforce_density",
    "doctors_per_1000",
    "nurses_per_1000",
    "international_recruit_pct",
}
_CHAT_DRIVER_METRIC_KEYS = {
    "health_spend_per_capita_usd": "spend",
    "workforce_density": "workforce_density",
    "doctors_per_1000": "workforce_density",
    "nurses_per_1000": "workforce_density",
    "vacancy_rate_pct": "vacancy",
    "burnout_index": "burnout",
    "elective_wait_weeks": "elective_wait",
    "avg_length_of_stay_days": "length_of_stay",
    "readmission_30d_pct": "readmission",
    "ed_4hr_pct": "ed_4hr",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: load data on startup."""
    global store, aggregations, scores

    # Load and validate data
    store = create_store()

    # Compute aggregations
    aggregations = compute_all_aggregations(
        store.country, store.date, store.health_system,
        store.performance, store.workforce,
    )

    # Compute scores
    scores = compute_all_scores(
        store.country,
        aggregations["country_quarter"],
        aggregations["country_phase"],
        aggregations["country_year_workforce"],
    )

    yield

    # Cleanup (if needed)
    pass


app = FastAPI(
    title="Health System Resilience Navigator",
    version="1.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def envelope(data: dict) -> Envelope:
    """Wrap response in standard envelope."""
    return Envelope(data=data, meta=Meta())


async def read_csv_upload(request: Request) -> bytes:
    content_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    if content_type != "text/csv":
        raise HTTPException(status_code=415, detail="Upload a CSV file with Content-Type text/csv.")

    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="The file exceeds the 5 MB upload limit.")

    content = bytearray()
    async for chunk in request.stream():
        content.extend(chunk)
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="The file exceeds the 5 MB upload limit.")
    return bytes(content)


# --- Helper functions ---

def get_country_id(iso3: str) -> int:
    """Get country_id from iso3, raise 404 if not found."""
    row = store.country[store.country["iso3"] == iso3]
    if row.empty:
        raise HTTPException(status_code=404, detail=f"Country {iso3} not found")
    return int(row.iloc[0]["country_id"])


def get_country_info(iso3: str) -> dict:
    """Get country info dict."""
    row = store.country[store.country["iso3"] == iso3].iloc[0]
    return {
        "iso3": row["iso3"],
        "name": row["country_name"],
        "who_region": row["who_region"],
        "income_group": row["income_group"],
        "population_millions": float(row["population_millions"]),
        "healthcare_model": row["healthcare_model"],
        "is_eu_member": bool(row["is_eu_member"]),
        "is_oecd_member": bool(row["is_oecd_member"]),
    }


def round1(x: float) -> float:
    """Round to 1 decimal."""
    return round(float(x), 1)


def round0(x: float) -> float:
    """Round to 0 decimals."""
    return round(float(x), 0)


def _build_chat_indicator_context(
    metric_keys: list[str],
    country_codes: set[str],
    normalized_query: str,
) -> list[dict]:
    """Build labelled indicator values and correctly oriented rankings for relevant questions."""
    if not metric_keys:
        return []

    query_words = set(normalized_query.split())
    query_text = f" {normalized_query} "
    year_match = re.search(r"\b(20\d{2})\b", normalized_query)
    year = int(year_match.group(1)) if year_match else None
    trend_query = bool(query_words & {"trend", "trends", "change", "changed", "over", "after", "since"})
    if "over time" in normalized_query or "between" in query_words:
        trend_query = True

    phase = "Post-Pandemic"
    for candidate, aliases in (
        ("Pre-Pandemic", ("pre pandemic",)),
        ("Acute Pandemic", ("acute pandemic", "during pandemic", "during the pandemic")),
        ("Recovery", ("recovery phase", "during recovery", "in recovery")),
        ("Post-Pandemic", ("post pandemic",)),
    ):
        if any(f" {alias} " in query_text for alias in aliases):
            phase = candidate
            break

    countries = {
        str(row["iso3"]): {
            "country_id": int(row["country_id"]),
            "name": str(row["country_name"]),
        }
        for _, row in store.country.iterrows()
    }
    countries_by_id = {
        info["country_id"]: (iso3, info)
        for iso3, info in countries.items()
    }
    scoped_countries = country_codes.intersection(countries) if country_codes else set(countries)
    country_ids = {countries[code]["country_id"] for code in scoped_countries}
    results = []

    for metric in metric_keys:
        label, unit = _CHAT_METRIC_DETAILS[metric]
        is_performance_metric = metric in PERFORMANCE_METRICS
        higher_is_worse = HIGHER_IS_WORSE.get(metric)
        if metric in _CHAT_CONTEXT_ONLY_METRICS:
            interpretation = "Context measure; no better-or-worse direction is defined."
        elif higher_is_worse:
            interpretation = "Higher values indicate worse performance."
        else:
            interpretation = "Lower values indicate worse performance."

        rows = []
        if is_performance_metric and trend_query:
            quarterly = aggregations["country_quarter"]
            annual = quarterly.groupby(["country_id", "year"])[metric].mean().reset_index()
            period = "annual mean"
            if country_codes:
                annual = annual[annual["country_id"].isin(country_ids)]
                for _, value_row in annual.iterrows():
                    country_entry = countries_by_id.get(int(value_row["country_id"]))
                    if country_entry is not None:
                        iso3, country = country_entry
                        rows.append({
                            "country": country["name"],
                            "iso3": iso3,
                            "period": str(int(value_row["year"])),
                            "value": round1(value_row[metric]),
                        })
            else:
                global_annual = quarterly.groupby("year")[metric].mean().reset_index()
                rows = [
                    {
                        "country": "All countries",
                        "iso3": None,
                        "period": str(int(value_row["year"])),
                        "value": round1(value_row[metric]),
                    }
                    for _, value_row in global_annual.iterrows()
                ]
        elif is_performance_metric:
            if year is not None:
                quarterly = aggregations["country_quarter"]
                annual = quarterly[quarterly["year"] == year].groupby("country_id")[metric].mean()
                period = f"{year} annual mean"
                values = annual
            else:
                phase_data = aggregations["country_phase"]
                selected_phase = phase_data[phase_data["pandemic_phase"] == phase]
                values = selected_phase.set_index("country_id")[metric]
                period = f"{phase} phase mean"
            for iso3 in sorted(scoped_countries):
                country_id = countries[iso3]["country_id"]
                value = values.get(country_id)
                if value is not None and pd.notna(value):
                    rows.append({
                        "country": countries[iso3]["name"],
                        "iso3": iso3,
                        "value": round1(value),
                    })
        else:
            workforce = aggregations["country_year_workforce"]
            if metric == "workforce_density":
                workforce = workforce.assign(
                    workforce_density=(
                        workforce["doctors_per_1000"] + workforce["nurses_per_1000"]
                    )
                )
            available_years = sorted(int(value) for value in workforce["survey_year"].unique())
            if trend_query:
                selected_workforce = workforce[workforce["country_id"].isin(country_ids)]
                annual = selected_workforce.groupby(["country_id", "survey_year"])[metric].mean().reset_index()
                period = "survey year"
                if country_codes:
                    for _, value_row in annual.iterrows():
                        country_id = int(value_row["country_id"])
                        country_entry = countries_by_id.get(country_id)
                        if country_entry is None:
                            continue
                        iso3, country = country_entry
                        rows.append({
                            "country": country["name"],
                            "iso3": iso3,
                            "period": str(int(value_row["survey_year"])),
                            "value": round1(value_row[metric]),
                        })
                else:
                    annual = workforce.groupby("survey_year")[metric].mean().reset_index()
                    rows = [
                        {
                            "country": "All countries",
                            "iso3": None,
                            "period": str(int(value_row["survey_year"])),
                            "value": round1(value_row[metric]),
                        }
                        for _, value_row in annual.iterrows()
                    ]
            else:
                selected_year = year if year is not None else (available_years[-1] if available_years else None)
                period = f"{selected_year} survey year" if selected_year is not None else "survey year unavailable"
                selected_workforce = workforce[workforce["survey_year"] == selected_year]
                values = selected_workforce.set_index("country_id")[metric]
                for iso3 in sorted(scoped_countries):
                    country_id = countries[iso3]["country_id"]
                    value = values.get(country_id)
                    if value is not None and pd.notna(value):
                        rows.append({
                            "country": countries[iso3]["name"],
                            "iso3": iso3,
                            "value": round1(value),
                        })

        ranking_order = None
        if not trend_query and rows:
            if query_words & {"weakest", "worst", "poorest"}:
                if metric in _CHAT_CONTEXT_ONLY_METRICS:
                    ranking_order = "not defined for this context measure"
                else:
                    ranking_order = "weakest to strongest"
                    rows.sort(key=lambda row: row["value"], reverse=bool(higher_is_worse))
            elif query_words & {"strongest", "best"}:
                if metric in _CHAT_CONTEXT_ONLY_METRICS:
                    ranking_order = "not defined for this context measure"
                else:
                    ranking_order = "strongest to weakest"
                    rows.sort(key=lambda row: row["value"], reverse=not bool(higher_is_worse))
            elif "highest" in query_words or "top" in query_words:
                ranking_order = "highest raw value first"
                rows.sort(key=lambda row: row["value"], reverse=True)
            elif "lowest" in query_words or "bottom" in query_words:
                ranking_order = "lowest raw value first"
                rows.sort(key=lambda row: row["value"])

        result = {
            "metric": metric,
            "label": label,
            "unit": unit,
            "period": period,
            "higher_is_worse": higher_is_worse,
            "interpretation": interpretation,
        }
        if ranking_order:
            result["ordering"] = ranking_order
        country_level_question = bool(
            query_words & {"country", "countries", "compare", "comparison", "rank", "ranking"}
        )
        if rows and (country_codes or ranking_order or trend_query or country_level_question):
            result["values"] = rows
        elif not rows:
            result["availability"] = "No values are available for the requested period."
        results.append(result)

    return results


def _build_chat_score_associations(metric_keys: list[str]) -> dict:
    """Calculate exploratory country-level associations against existing dashboard scores."""
    post_phase = aggregations["country_phase"]
    post_phase = post_phase[post_phase["pandemic_phase"] == "Post-Pandemic"].set_index("country_id")
    workforce = aggregations["country_year_workforce"]
    workforce = workforce[workforce["survey_year"] == workforce["survey_year"].max()].set_index("country_id")
    outcomes = {
        "strain_score (higher means more strain)": scores["strain"].set_index("country_id")["strain_score"],
        "recovery_score (higher means more recovered)": scores["recovery"].set_index("country_id")["recovery_score"],
        "efficiency_score (higher means more efficient)": scores["efficiency"].set_index("country_id")["efficiency_score"],
    }
    requested = metric_keys or list(_CHAT_METRIC_DETAILS)
    rows = []

    for metric in requested:
        if metric == "workforce_density":
            indicator_values = (
                workforce["doctors_per_1000"] + workforce["nurses_per_1000"]
            )
            source = indicator_values.to_frame(metric)
        else:
            source = post_phase if metric in PERFORMANCE_METRICS else workforce
        if metric not in source.columns:
            continue
        for outcome, outcome_values in outcomes.items():
            joined = pd.concat(
                [source[metric].rename("indicator"), outcome_values.rename("score")],
                axis=1,
            ).dropna()
            if len(joined) < 3 or joined["indicator"].nunique() < 2:
                continue
            correlation = joined["indicator"].corr(joined["score"])
            if pd.notna(correlation):
                rows.append({
                    "indicator": metric,
                    "score": outcome,
                    "pearson_r": round(float(correlation), 3),
                    "n": int(len(joined)),
                })

    rows.sort(key=lambda row: abs(row["pearson_r"]), reverse=True)
    return {
        "columns": ["indicator", "score", "pearson_r", "n"],
        "values": rows,
        "caveat": (
            "Exploratory cross-country Pearson correlations in synthetic data; not causal. "
            "Strain and efficiency scores reuse some of these indicators, so those associations "
            "may be mathematically coupled."
        ),
    }


def _build_chat_country_comparisons(
    country_facts: list[dict],
    indicator_results: Optional[list[dict]] = None,
) -> list[dict]:
    """Precalculate selected-country differences from supplied scorecard values."""
    if len(country_facts) < 2:
        return []

    measures = [
        ("strain_score", "Capacity strain score", "score (0-100)"),
        ("recovery_score", "Recovery score", "score (0-100)"),
        ("efficiency_score", "Efficiency score", "score (0-100)"),
    ]
    for metric, label, unit in (
        ("icu_occupancy_pct", "ICU occupancy", "%"),
        ("ed_4hr_pct", "ED 4-hour performance", "%"),
        ("elective_wait_weeks", "Elective wait", "weeks"),
    ):
        measures.append((f"{metric}:post", f"{label} (Post-Pandemic)", unit))
    measures.extend([
        ("workforce:burnout_2024", "Burnout index (2024)", "index"),
        ("workforce:vacancy_2024", "Vacancy rate (2024)", "%"),
    ])

    comparisons = []
    for measure, label, unit in measures:
        values = []
        for facts in country_facts:
            if measure.startswith("workforce:"):
                value = facts["workforce"].get(measure.split(":", 1)[1])
            elif ":post" in measure:
                metric = measure.split(":", 1)[0]
                phase_row = next(
                    (row for row in facts["phase_table"] if row["metric"] == metric),
                    None,
                )
                value = phase_row.get("post") if phase_row else None
            else:
                value = facts.get(measure)
            if value is None:
                values = []
                break
            values.append({
                "iso3": facts["iso3"],
                "country": facts["country_name"],
                "value": round1(value),
            })

        if len(values) != len(country_facts):
            continue
        for left_index, left in enumerate(values):
            for right in values[left_index + 1:]:
                comparisons.append({
                    "measure": label,
                    "unit": unit,
                    "countries": [left["iso3"], right["iso3"]],
                    "values": [left["value"], right["value"]],
                    "absolute_difference": round1(abs(left["value"] - right["value"])),
                })

    for result in indicator_results or []:
        values_by_period = {}
        for value in result.get("values", []):
            period = value.get("period", result["period"])
            values_by_period.setdefault(period, []).append(value)
        for period, values in values_by_period.items():
            for left_index, left in enumerate(values):
                for right in values[left_index + 1:]:
                    comparisons.append({
                        "measure": result["label"],
                        "period": period,
                        "unit": result["unit"],
                        "countries": [left["iso3"], right["iso3"]],
                        "values": [left["value"], right["value"]],
                        "absolute_difference": round1(
                            abs(left["value"] - right["value"])
                        ),
                    })
    return comparisons


def _build_chat_context(
    question: str,
    history: Optional[List] = None,
    view_context: Optional[ChatViewContext] = None,
) -> str:
    """Serialize compact, question-relevant synthetic data for the chat assistant."""
    global _chat_context_cache
    if _chat_context_cache is None:
        strain = scores["strain"].set_index("country_id")["strain_score"]
        recovery = scores["recovery"].set_index("country_id")["recovery_score"]
        efficiency = scores["efficiency"].set_index("country_id")["efficiency_score"]
        quadrants = scores["quadrant"].set_index("country_id")["quadrant"]

        def number_or_none(value):
            return None if pd.isna(value) else round(float(value), 1)

        country_scores = []
        for _, row in store.country.sort_values("country_name").iterrows():
            country_id = int(row["country_id"])
            iso3 = str(row["iso3"])
            country_scores.append([
                iso3,
                str(row["country_name"]),
                str(row["who_region"]),
                str(row["income_group"]),
                number_or_none(strain.get(country_id)),
                number_or_none(recovery.get(country_id)),
                number_or_none(efficiency.get(country_id)),
                quadrants.get(country_id),
            ])

        insights = []
        for item in get_insight_keys():
            insight = compute_insight(
                item["key"],
                aggregations["country_quarter"],
                aggregations["country_phase"],
                aggregations["country_year_workforce"],
                store.workforce,
                store.health_system,
                store.country,
            )
            insights.append([
                insight["key"],
                insight["title"],
                insight["finding"],
                insight["periods"],
                insight["caveat"],
            ])

        context = {
            "notice": SYNTHETIC_FOOTER,
            "coverage": "32 synthetic countries; data through 2024 Q4.",
            "score_methods": {
                "strain": METHOD_STRAIN,
                "recovery": METHOD_RECOVERY,
                "efficiency": METHOD_EFFICIENCY,
                "proxies": METHOD_PROXIES,
            },
            "country_score_columns": [
                "ISO3", "country", "WHO region", "income group",
                "strain 0-100", "recovery 0-100", "efficiency 0-100", "quadrant",
            ],
            "country_scores": country_scores,
            "insight_columns": ["key", "title", "finding", "periods", "caveat"],
            "insights": insights,
            "driver_correlation_columns": ["x", "y", "r", "n", "strength", "direction"],
            "driver_correlations": [
                [pair["x"], pair["y"], pair["r"], pair["n"], pair["strength"], pair["direction"]]
                for pair in scores["driver_pairs"]
            ],
            "driver_caveat": scores["driver_caveat"],
        }
        _chat_context_cache = json.dumps(
            context,
            ensure_ascii=False,
            default=lambda value: value.item() if hasattr(value, "item") else str(value),
            separators=(",", ":"),
        )

    recent_questions = [
        message.content for message in (history or []) if message.role == "user"
    ][-2:]
    query = " ".join([question, *recent_questions])
    normalized_question = re.sub(r"[^a-z0-9]+", " ", question.lower()).strip()
    current_question_words = set(normalized_question.split())
    is_follow_up_question = (
        normalized_question in _CHAT_FOLLOW_UPS
        or bool(current_question_words & {"this", "these", "that", "it", "they", "same", "one"})
        or "selected indicator" in normalized_question
    )
    normalized_query = re.sub(r"[^a-z0-9]+", " ", query.lower()).strip()
    padded_query = f" {normalized_query} "
    query_words = set(normalized_query.split())
    intent_words = query_words if is_follow_up_question else current_question_words
    normalized_history = re.sub(
        r"[^a-z0-9]+",
        " ",
        " ".join(recent_questions).lower(),
    ).strip()
    padded_history = f" {normalized_history} "

    def contains_term(term: str, padded_text: str) -> bool:
        normalized_term = re.sub(r"[^a-z0-9]+", " ", term.lower()).strip()
        return f" {normalized_term} " in padded_text

    def mentions(term: str) -> bool:
        return contains_term(term, padded_query)

    def mentions_current(term: str) -> bool:
        return contains_term(term, f" {normalized_question} ")

    cached = json.loads(_chat_context_cache)
    context = {
        "notice": cached["notice"],
        "coverage": cached["coverage"],
        "site_topics": "Dashboard scores, country comparisons, metric trends, insights, and workforce drivers.",
    }

    method_terms = {
        "strain": {"strain"},
        "recovery": {"recovery"},
        "efficiency": {"efficiency"},
        "proxies": {"proxy", "proxies", "waste", "environment"},
    }
    selected_methods = {
        key: value for key, value in cached["score_methods"].items()
        if intent_words & method_terms[key]
    }
    if "score" in intent_words and not selected_methods:
        selected_methods = {
            key: value for key, value in cached["score_methods"].items()
            if key != "proxies"
        }
    if selected_methods:
        context["score_methods"] = selected_methods

    selected_metrics = [
        key for key in _CHAT_METRIC_TERMS
        if any(mentions_current(term) for term in _CHAT_METRIC_TERMS[key])
    ]
    if not selected_metrics and is_follow_up_question:
        selected_metrics = [
            key for key in _CHAT_METRIC_TERMS
            if any(mentions(term) for term in _CHAT_METRIC_TERMS[key])
        ]
    if "excess_mortality_per_100k" in selected_metrics and (
        mentions_current("excess mortality")
        or (is_follow_up_question and mentions("excess mortality"))
    ) and not (
        mentions_current("mortality rate")
        or (is_follow_up_question and mentions("mortality rate"))
    ):
        selected_metrics = [
            key for key in selected_metrics if key != "mortality_per_1000"
        ]
    if intent_words & {"workforce", "staff"}:
        selected_metrics.extend(
            key for key in ("workforce_density", *WORKFORCE_METRICS)
            if key not in selected_metrics
        )
    selected_metrics = list(dict.fromkeys(selected_metrics))

    ranking_terms = {
        "country", "countries", "compare", "comparison", "rank", "ranking",
        "highest", "lowest", "strongest", "weakest", "best", "worst", "top", "bottom",
    }
    current_country_mentions = set()
    history_country_mentions = set()
    for _, row in store.country.iterrows():
        iso3 = str(row["iso3"])
        name = str(row["country_name"])
        if contains_term(iso3, f" {normalized_question} ") or contains_term(
            name, f" {normalized_question} "
        ):
            current_country_mentions.add(iso3)
        if contains_term(iso3, padded_history) or contains_term(name, padded_history):
            history_country_mentions.add(iso3)
    if {"uk", "britain"} & current_question_words:
        current_country_mentions.add("GBR")
    if {"usa", "america"} & current_question_words:
        current_country_mentions.add("USA")
    if {"uk", "britain"} & set(normalized_history.split()):
        history_country_mentions.add("GBR")
    if {"usa", "america"} & set(normalized_history.split()):
        history_country_mentions.add("USA")

    country_mentions = current_country_mentions
    if not country_mentions and not (current_question_words & ranking_terms):
        country_mentions = history_country_mentions

    score_terms = {
        "strain": {"strain"},
        "recovery": {"recovery"},
        "efficiency": {"efficiency"},
        "quadrant": {"quadrant"},
    }
    current_selected_scores = [
        key for key, terms in score_terms.items()
        if current_question_words & terms
    ]
    selected_scores = current_selected_scores
    if not selected_scores and is_follow_up_question:
        selected_scores = [
            key for key, terms in score_terms.items()
            if intent_words & terms
        ]
    explicit_all_countries = any(
        phrase in normalized_question
        for phrase in (
            "all countries", "every country", "across all countries",
            "overall dataset", "dataset wide", "globally",
        )
    )
    broad_country_ranking = bool(
        current_question_words
        & {"rank", "ranking", "highest", "lowest", "strongest", "weakest", "best", "worst", "top", "bottom"}
    ) and bool(current_question_words & {"country", "countries"}) and not current_country_mentions
    uses_active_view_reference = (
        view_context is not None
        and not explicit_all_countries
        and not broad_country_ranking
    )
    scoped_countries = (
        current_country_mentions
        or (set(view_context.countries) if uses_active_view_reference else set())
        or country_mentions
    )
    uses_selected_comparison = (
        view_context is not None
        and view_context.view == "comparison"
        and uses_active_view_reference
        and not current_country_mentions
    )
    has_score_ranking = bool(
        selected_scores
        and (
            (
                current_selected_scores
                and (current_question_words & ranking_terms or current_country_mentions or view_context is not None)
            )
            or (not selected_metrics and is_follow_up_question and intent_words & ranking_terms)
        )
    )
    has_country_score_request = (
        not selected_metrics
        and not (intent_words & {"indicator", "indicators", "metric", "metrics"})
        and bool(intent_words & ranking_terms or country_mentions)
    )
    if (has_score_ranking or has_country_score_request) and not uses_selected_comparison:
        if not selected_scores:
            selected_scores = ["strain", "recovery", "efficiency", "quadrant"]
        score_indexes = {
            "strain": 4,
            "recovery": 5,
            "efficiency": 6,
            "quadrant": 7,
        }
        selected_columns = [0, 1]
        if intent_words & {"region", "regions", "income"}:
            selected_columns.extend([2, 3])
        selected_columns.extend(score_indexes[key] for key in selected_scores)
        context["country_score_columns"] = [
            cached["country_score_columns"][index] for index in selected_columns
        ]
        country_score_rows = [
            [row[index] for index in selected_columns]
            for row in cached["country_scores"]
            if not country_mentions or row[0] in country_mentions
        ]
        score_ranked_key = next(
            (key for key in ("strain", "recovery", "efficiency") if key in selected_scores),
            None,
        )
        if score_ranked_key and intent_words & {
            "weakest", "worst", "poorest", "strongest", "best",
            "highest", "top", "lowest", "bottom",
        }:
            score_column_index = selected_columns.index(score_indexes[score_ranked_key])
            if intent_words & {"weakest", "worst", "poorest"}:
                reverse = score_ranked_key == "strain"
                ordering = "weakest to strongest"
            elif intent_words & {"strongest", "best"}:
                reverse = score_ranked_key != "strain"
                ordering = "strongest to weakest"
            elif intent_words & {"highest", "top"}:
                reverse = True
                ordering = "highest raw score first"
            else:
                reverse = False
                ordering = "lowest raw score first"
            available_rows = [
                row for row in country_score_rows
                if row[score_column_index] is not None
            ]
            missing_rows = [
                row for row in country_score_rows
                if row[score_column_index] is None
            ]
            available_rows.sort(
                key=lambda row: row[score_column_index],
                reverse=reverse,
            )
            country_score_rows = available_rows + missing_rows
            context["country_score_ordering"] = ordering
        context["country_scores"] = country_score_rows

    if selected_metrics:
        context["metric_definitions"] = [
            {
                "key": key,
                "label": _CHAT_METRIC_DETAILS[key][0],
                "unit": _CHAT_METRIC_DETAILS[key][1],
                "meaning": _CHAT_METRIC_MEANINGS[key],
                "higher_is_worse": HIGHER_IS_WORSE.get(key),
                "interpretation": (
                    "Context measure; no better-or-worse direction is defined."
                    if key in _CHAT_CONTEXT_ONLY_METRICS
                    else (
                        "Higher values indicate worse performance."
                        if HIGHER_IS_WORSE.get(key)
                        else "Lower values indicate worse performance."
                    )
                ),
            }
            for key in selected_metrics
        ]
        context["indicator_results"] = _build_chat_indicator_context(
            selected_metrics,
            scoped_countries,
            normalized_query if is_follow_up_question else normalized_question,
        )

    driver_terms = {
        "correlation", "correlations", "correlate", "driver", "drivers",
        "relationship", "relate", "associated", "association",
    }
    if intent_words & driver_terms:
        correlation_rows = cached["driver_correlations"]
        if selected_metrics:
            selected_driver_metrics = {
                _CHAT_DRIVER_METRIC_KEYS[key]
                for key in selected_metrics
                if key in _CHAT_DRIVER_METRIC_KEYS
            }
            correlation_rows = [
                row for row in correlation_rows
                if row[0] in selected_driver_metrics or row[1] in selected_driver_metrics
            ]
        context["driver_correlation_columns"] = cached["driver_correlation_columns"]
        context["driver_correlations"] = correlation_rows
        context["driver_caveat"] = cached["driver_caveat"]

    if (
        intent_words & {"associated", "association"}
        or intent_words & {"investigate", "investigation"}
    ):
        context["score_associations"] = _build_chat_score_associations(selected_metrics)

    if not selected_metrics and intent_words & {"explain", "explanation", "indicator", "indicators", "metric", "metrics"}:
        context["metric_definitions"] = [
            {
                "key": key,
                "label": details[0],
                "unit": details[1],
                "meaning": _CHAT_METRIC_MEANINGS[key],
                "higher_is_worse": HIGHER_IS_WORSE.get(key),
                "interpretation": (
                    "Context measure; no better-or-worse direction is defined."
                    if key in _CHAT_CONTEXT_ONLY_METRICS
                    else (
                        "Higher values indicate worse performance."
                        if HIGHER_IS_WORSE.get(key)
                        else "Lower values indicate worse performance."
                    )
                ),
            }
            for key, details in _CHAT_METRIC_DETAILS.items()
        ]

    selected_insights = [
        row for row in cached["insights"]
        if any(
            (mentions_current(term) if not is_follow_up_question else mentions(term))
            for term in _CHAT_INSIGHT_TERMS.get(row[0], ())
        )
    ]
    if selected_insights:
        context["insight_columns"] = cached["insight_columns"]
        context["insights"] = selected_insights
    elif (
        intent_words & {"insight", "insights", "pattern", "patterns"}
        or (intent_words & {"summarize", "summarise", "summary"} and "findings" in intent_words)
    ) and not uses_active_view_reference:
        context["insight_columns"] = cached["insight_columns"]
        context["insights"] = cached["insights"]

    if current_country_mentions:
        fact_country_codes = sorted(current_country_mentions)
    elif view_context is not None and not (broad_country_ranking and selected_metrics):
        fact_country_codes = list(view_context.countries)
    else:
        fact_country_codes = []
    if fact_country_codes:
        country_facts = []
        for iso3 in fact_country_codes:
            facts = build_facts(
                iso3,
                store.country,
                aggregations["country_phase"],
                aggregations["country_quarter"],
                aggregations["country_year_workforce"],
                scores["strain"],
                scores["recovery"],
                scores["quadrant"],
                scores["efficiency"],
                scores["efficiency_model"],
                scores["waste"],
                scores["driver_pairs"],
                scores["driver_caveat"],
            )
            country_facts.append({
                "iso3": facts["iso3"],
                "country_name": facts["country_name"],
                "who_region": facts["who_region"],
                "income_group": facts["income_group"],
                "strain_score": facts["strain_score"],
                "recovery_score": facts["recovery_score"],
                "efficiency_score": facts["efficiency_score"],
                "quadrant": facts["quadrant"],
                "phase_table": facts["phase_table"],
                "workforce": facts["workforce"],
                "caveats": facts["caveats"],
            })
            if "health_spend_per_capita_usd" in selected_metrics:
                country_facts[-1]["spend_vs_peer"] = facts["spend_vs_peer"]
            if intent_words & {"waste", "proxy", "proxies", "environment"}:
                country_facts[-1]["waste_proxies"] = facts["waste_proxies"]
            if "efficiency" in intent_words:
                country_facts[-1]["efficiency"] = {
                    "score": facts["efficiency"]["score"],
                    "r2": facts["efficiency"]["r2"],
                    "n": facts["efficiency"]["n"],
                }
        context["active_view"] = {
            "view": view_context.view if view_context is not None else "country_selection",
            "selected_countries": country_facts,
        }
        if len(country_facts) > 1 and not (broad_country_ranking or explicit_all_countries):
            context["country_comparisons"] = _build_chat_country_comparisons(
                country_facts,
                context.get("indicator_results"),
            )

    return json.dumps(context, ensure_ascii=False, separators=(",", ":"))


def _enforce_chat_rate_limit(client_id: str) -> None:
    now = monotonic()
    recent = [
        timestamp for timestamp in _chat_requests_by_client.get(client_id, [])
        if now - timestamp < 60
    ]
    if len(recent) >= 8:
        retry_after = max(1, int(60 - (now - recent[0])))
        raise HTTPException(
            status_code=429,
            detail="Too many questions. Please wait before sending another.",
            headers={"Retry-After": str(retry_after)},
        )
    recent.append(now)
    _chat_requests_by_client[client_id] = recent


def _is_site_related_question(
    question: str,
    history: list,
    has_view_context: bool = False,
) -> bool:
    normalized = re.sub(r"[^a-z0-9]+", " ", question.lower()).strip()
    if set(normalized.split()) & _CHAT_SITE_TERMS:
        return True

    country_names = store.country["country_name"].astype(str).str.lower().tolist()
    if any(name in normalized for name in country_names):
        return True

    if normalized not in _CHAT_FOLLOW_UPS:
        return False
    if has_view_context:
        return True
    return any(
        message.role == "user" and _is_site_related_question(message.content, [])
        for message in history
    )


# --- Method texts ---
METHOD_STRAIN = (
    "Capacity strain score (0-100, higher = more strain) combines three metrics: "
    "ICU occupancy (higher worse), ED 4-hour performance (lower worse), elective wait (higher worse). "
    "For each country: baseline = Pre-Pandemic phase mean; peak = worse of Acute Pandemic and Recovery phase means. "
    "Shock = peak - baseline (ICU, wait) or baseline - peak (ED), relative for wait. "
    "Shock index = mean of three z-scores (population std, ddof=0) across 32 countries. "
    "Strain score = min-max scale of shock index to 0-100. "
    "This is a relative ranking within this 32-country synthetic dataset, not an absolute measure."
)

METHOD_RECOVERY = (
    "Recovery score (0-100, higher = more recovered) measures return to baseline for each metric "
    "where the shock met its minimum threshold (ICU ≥2pp, ED ≥2pp, wait ≥10%). "
    "Recovered share = 1 - (Post-Pandemic distance from baseline) / shock, clipped to [0,1]. "
    "Recovery score = 100 × mean of available metric shares. "
    "If no metric qualifies, score is null and quadrant is 'No material shock'."
)

METHOD_EFFICIENCY = (
    "Resource efficiency score (0-100, higher = more efficient) regresses an outcome composite "
    "on ln(health spend per capita) and ln(doctors+nurses per 1000) across 32 countries. "
    "Outcome composite = mean of 5 z-scores (ddof=0): +z(ED 4hr), -z(readmission), -z(LOS), -z(wait), -z(excess mortality). "
    "Predictors: Post-Pandemic mean spend; mean workforce density 2023-2024. "
    "OLS with intercept; efficiency = min-max scale of residuals. "
    "R² ≈ 0.14; spend and workforce strongly correlated (r≈0.91); coefficients unstable. "
    "Efficiency is a weak, relative signal on synthetic data."
)

METHOD_PROXIES = (
    "Waste and environmental proxies (labelled as proxies): "
    "readmission_bed_days_per_100 = readmission_30d_pct × avg_length_of_stay_days per country-phase; "
    "los_change_days = Post-Pandemic minus Pre-Pandemic avg length of stay; "
    "icu_high_pressure_share = share of Post-Pandemic quarters with ICU occupancy > 85% (assumption); "
    "spend_per_capita_usd = Post-Pandemic mean health spend per person (context). "
    "No direct inventory, procurement, or waste data exists in the dataset."
)


# --- Endpoints ---

@app.get("/api/health", response_model=Envelope)
async def health_check():
    """Health check endpoint."""
    data = HealthResponse(
        status="ok",
        rows={
            "performance": len(store.performance),
            "workforce": len(store.workforce),
            "countries": len(store.country),
            "regions": len(store.health_system),
        }
    )
    return envelope(data.model_dump())


@app.get("/api/upload/template")
async def upload_template():
    """Download the supported aggregate CSV template."""
    return Response(
        content=CSV_TEMPLATE,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=sanivox-upload-template.csv"},
    )


@app.post("/api/upload/preview", response_model=Envelope)
async def preview_upload(request: Request):
    """Validate an aggregate CSV and return a small preview without storing it."""
    raw = await read_csv_upload(request)
    try:
        return envelope(preview_uploaded_csv(raw))
    except UploadValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/upload/analyze", response_model=Envelope)
async def analyze_upload(request: Request):
    """Compute descriptive trends from an aggregate CSV without persisting it."""
    raw = await read_csv_upload(request)
    try:
        return envelope(analyze_uploaded_csv(raw))
    except UploadValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/meta", response_model=Envelope)
async def meta():
    """Metadata endpoint with phases, constants, and method texts."""
    # Phases
    phases = []
    for phase in PANDEMIC_PHASES:
        phase_dates = store.date[store.date["pandemic_phase"] == phase]
        if not phase_dates.empty:
            phases.append(PhaseInfo(
                name=phase,
                first_quarter=phase_dates.iloc[0]["year_quarter"],
                last_quarter=phase_dates.iloc[-1]["year_quarter"],
            ))

    # WHO regions and income groups
    who_regions = sorted(store.country["who_region"].unique().tolist())
    income_groups = sorted(store.country["income_group"].unique().tolist())

    # Metric catalogue
    metric_catalogue = [
        MetricCatalogue(key=k, label=v["label"], unit=v["unit"], higher_is_worse=v["higher_is_worse"])
        for k, v in {
            "icu_occupancy_pct": {"label": "ICU occupancy", "unit": "%", "higher_is_worse": True},
            "ed_4hr_pct": {"label": "ED 4-hour performance", "unit": "%", "higher_is_worse": False},
            "elective_wait_weeks": {"label": "Elective wait", "unit": "weeks", "higher_is_worse": True},
            "excess_mortality_per_100k": {"label": "Excess mortality", "unit": "per 100k", "higher_is_worse": True},
            "readmission_30d_pct": {"label": "Readmission 30-day", "unit": "%", "higher_is_worse": True},
            "avg_length_of_stay_days": {"label": "Avg length of stay", "unit": "days", "higher_is_worse": True},
            "health_spend_per_capita_usd": {"label": "Health spend per capita", "unit": "USD", "higher_is_worse": False},
            "vacancy_rate_pct": {"label": "Vacancy rate", "unit": "%", "higher_is_worse": True},
            "burnout_index": {"label": "Burnout index", "unit": "index", "higher_is_worse": True},
            "doctors_per_1000": {"label": "Doctors per 1000", "unit": "per 1000", "higher_is_worse": False},
            "nurses_per_1000": {"label": "Nurses per 1000", "unit": "per 1000", "higher_is_worse": False},
        }.items()
    ]

    # Constants
    constants = ConstantsInfo(
        ICU_MIN_SHOCK_PP=2.0,
        ED_MIN_SHOCK_PP=2.0,
        WAIT_MIN_SHOCK_REL=0.10,
        SIMILAR_BAND_PP=15.0,
        RESP_RETURN_TOL=0.05,
        ICU_PRESSURE_THRESHOLD=ICU_PRESSURE_THRESHOLD,
        WEAK_CORR_ABS=WEAK_CORR_ABS,
    )

    # Method texts
    method_text = MethodText(
        strain=METHOD_STRAIN,
        recovery=METHOD_RECOVERY,
        efficiency=METHOD_EFFICIENCY,
        proxies=METHOD_PROXIES,
    )

    # AI enabled
    ai_enabled = llm.is_configured()

    data = MetaResponse(
        phases=phases,
        who_regions=who_regions,
        income_groups=income_groups,
        metric_catalogue=metric_catalogue,
        constants=constants,
        method_text=method_text,
        ai_enabled=ai_enabled,
    )
    return envelope(data.model_dump())


@app.get("/api/countries", response_model=Envelope)
async def list_countries(
    who_region: Optional[str] = None,
    income_group: Optional[str] = None,
    quadrant: Optional[str] = None,
    sort_by: Optional[str] = Query(None, description="Sort field: strain_score, recovery_score, efficiency_score, name, population_millions"),
    sort_order: Optional[str] = Query("desc", description="Sort order: asc or desc"),
):
    """List all countries with scores, optionally filtered and sorted."""
    # Merge scores with country info
    df = store.country.copy()

    # Add scores
    strain_map = scores["strain"].set_index("country_id")["strain_score"].to_dict()
    recovery_map = scores["recovery"].set_index("country_id")["recovery_score"].to_dict()
    eff_map = scores["efficiency"].set_index("country_id")["efficiency_score"].to_dict()
    quadrant_map = scores["quadrant"].set_index("country_id")["quadrant"].to_dict()
    rec_metric_map = scores["recovery"].set_index("country_id").to_dict("index")

    df["strain_score"] = df["country_id"].map(strain_map)
    df["recovery_score"] = df["country_id"].map(recovery_map)
    df["efficiency_score"] = df["country_id"].map(eff_map)
    df["quadrant"] = df["country_id"].map(quadrant_map)

    # Recovery by metric
    def get_rec_metrics(cid):
        rm = rec_metric_map.get(cid, {})
        return {
            "icu": rm.get("icu_recovered_pct"),
            "ed": rm.get("ed_recovered_pct"),
            "wait": rm.get("wait_recovered_pct"),
        }
    df["recovery_by_metric"] = df["country_id"].apply(get_rec_metrics)

    # Apply filters
    if who_region:
        df = df[df["who_region"] == who_region]
    if income_group:
        df = df[df["income_group"] == income_group]
    if quadrant:
        df = df[df["quadrant"] == quadrant]

    # Apply sorting
    valid_sort_fields = {"strain_score", "recovery_score", "efficiency_score", "name", "population_millions"}
    if sort_by and sort_by in valid_sort_fields:
        ascending = sort_order.lower() == "asc"
        # Map API field names to dataframe column names
        sort_column = {"name": "country_name"}.get(sort_by, sort_by)
        df = df.sort_values(sort_column, ascending=ascending, na_position="last")

    # Build response
    countries = []
    for _, row in df.iterrows():
        rec = row["recovery_by_metric"]
        countries.append(CountryListItem(
            iso3=row["iso3"],
            name=row["country_name"],
            who_region=row["who_region"],
            income_group=row["income_group"],
            population_millions=round1(row["population_millions"]),
            strain_score=round1(row["strain_score"]),
            recovery_score=round1(row["recovery_score"]) if row["recovery_score"] is not None else None,
            efficiency_score=round1(row["efficiency_score"]),
            quadrant=row["quadrant"],
            recovery_by_metric={
                "icu": round1(rec["icu"]) if rec["icu"] is not None else None,
                "ed": round1(rec["ed"]) if rec["ed"] is not None else None,
                "wait": round1(rec["wait"]) if rec["wait"] is not None else None,
            },
        ))

    # Medians
    all_strain = [c.strain_score for c in countries]
    all_recovery = [c.recovery_score for c in countries if c.recovery_score is not None]
    medians = {
        "strain": round1(float(pd.Series(all_strain).median())) if all_strain else 0,
        "recovery": round1(float(pd.Series(all_recovery).median())) if all_recovery else 0,
    }

    data = CountriesResponse(countries=countries, medians=medians)
    return envelope(data.model_dump())


@app.get("/api/countries/compare", response_model=Envelope)
async def compare_countries(iso3: str = Query(..., description="Comma-separated list of ISO3 codes (2-5 countries)")):
    """Compare multiple countries side by side."""
    iso3_list = [c.strip().upper() for c in iso3.split(",")]
    if len(iso3_list) < 2:
        raise HTTPException(status_code=422, detail="At least 2 countries required for comparison")
    if len(iso3_list) > 5:
        raise HTTPException(status_code=422, detail="Maximum 5 countries for comparison")

    countries_data = []
    metric_summary = {}

    for iso in iso3_list:
        c_id = get_country_id(iso)
        info = get_country_info(iso)

        # Scores
        strain_row = scores["strain"][scores["strain"]["country_id"] == c_id].iloc[0]
        recovery_row = scores["recovery"][scores["recovery"]["country_id"] == c_id].iloc[0]
        eff_row = scores["efficiency"][scores["efficiency"]["country_id"] == c_id].iloc[0]
        quad_row = scores["quadrant"][scores["quadrant"]["country_id"] == c_id].iloc[0]

        strain_score = round1(strain_row["strain_score"])
        recovery_score = round1(recovery_row["recovery_score"]) if recovery_row["recovery_score"] is not None else None
        efficiency_score = round1(eff_row["efficiency_score"])
        quadrant = quad_row["quadrant"]

        recovery_by_metric = {
            "icu": round1(recovery_row["icu_recovered_pct"]) if recovery_row["icu_recovered_pct"] is not None else None,
            "ed": round1(recovery_row["ed_recovered_pct"]) if recovery_row["ed_recovered_pct"] is not None else None,
            "wait": round1(recovery_row["wait_recovered_pct"]) if recovery_row["wait_recovered_pct"] is not None else None,
        }

        # Phase table
        c_phase = aggregations["country_phase"][aggregations["country_phase"]["country_id"] == c_id]
        pre = c_phase[c_phase["pandemic_phase"] == "Pre-Pandemic"].iloc[0]
        acute = c_phase[c_phase["pandemic_phase"] == "Acute Pandemic"].iloc[0]
        recovery_p = c_phase[c_phase["pandemic_phase"] == "Recovery"].iloc[0]
        post = c_phase[c_phase["pandemic_phase"] == "Post-Pandemic"].iloc[0]

        phase_table = [
            PhaseTableRow(
                metric="icu_occupancy_pct", label="ICU occupancy", unit="%", higher_is_worse=True,
                pre=round1(pre["icu_occupancy_pct"]), acute=round1(acute["icu_occupancy_pct"]),
                recovery=round1(recovery_p["icu_occupancy_pct"]), post=round1(post["icu_occupancy_pct"]),
                peak=round1(max(acute["icu_occupancy_pct"], recovery_p["icu_occupancy_pct"])),
                shock=round1(max(acute["icu_occupancy_pct"], recovery_p["icu_occupancy_pct"]) - pre["icu_occupancy_pct"]),
                recovered_pct=recovery_by_metric["icu"],
            ),
            PhaseTableRow(
                metric="ed_4hr_pct", label="ED 4-hour performance", unit="%", higher_is_worse=False,
                pre=round1(pre["ed_4hr_pct"]), acute=round1(acute["ed_4hr_pct"]),
                recovery=round1(recovery_p["ed_4hr_pct"]), post=round1(post["ed_4hr_pct"]),
                peak=round1(min(acute["ed_4hr_pct"], recovery_p["ed_4hr_pct"])),
                shock=round1(pre["ed_4hr_pct"] - min(acute["ed_4hr_pct"], recovery_p["ed_4hr_pct"])),
                recovered_pct=recovery_by_metric["ed"],
            ),
            PhaseTableRow(
                metric="elective_wait_weeks", label="Elective wait", unit="weeks", higher_is_worse=True,
                pre=round1(pre["elective_wait_weeks"]), acute=round1(acute["elective_wait_weeks"]),
                recovery=round1(recovery_p["elective_wait_weeks"]), post=round1(post["elective_wait_weeks"]),
                peak=round1(max(acute["elective_wait_weeks"], recovery_p["elective_wait_weeks"])),
                shock=round1((max(acute["elective_wait_weeks"], recovery_p["elective_wait_weeks"]) - pre["elective_wait_weeks"]) / pre["elective_wait_weeks"] * 100) if pre["elective_wait_weeks"] > 0 else 0,
                recovered_pct=recovery_by_metric["wait"],
            ),
        ]

        # Workforce
        wf = aggregations["country_year_workforce"][aggregations["country_year_workforce"]["country_id"] == c_id].sort_values("survey_year")
        workforce = WorkforceData(
            years=wf["survey_year"].astype(int).tolist(),
            burnout_index=[round1(x) for x in wf["burnout_index"].tolist()],
            vacancy_rate_pct=[round1(x) for x in wf["vacancy_rate_pct"].tolist()],
            doctors_per_1000=[round1(x) for x in wf["doctors_per_1000"].tolist()],
            nurses_per_1000=[round1(x) for x in wf["nurses_per_1000"].tolist()],
        )

        # Waste proxies
        waste_row = scores["waste"][scores["waste"]["country_id"] == c_id].iloc[0]
        waste_proxies = WasteProxies(
            readmission_bed_days_per_100={
                "pre": round1(waste_row["readmission_bed_days_per_100_pre"]),
                "post": round1(waste_row["readmission_bed_days_per_100_post"]),
            },
            los_change_days=round1(waste_row["los_change_days"]),
            icu_high_pressure_share=round1(waste_row["icu_high_pressure_share"] * 100) / 100,
            spend_per_capita_usd=round0(waste_row["spend_per_capita_usd_post"]),
        )

        # Efficiency
        efficiency = EfficiencyData(
            score=efficiency_score,
            model_r2=round1(scores["efficiency_model"]["r2"] * 100) / 100,
            n=scores["efficiency_model"]["n"],
            coefficients={k: round1(v) for k, v in scores["efficiency_model"]["coefficients"].items()},
        )

        # Build metric summary
        metric_summary.setdefault("strain_score", {})[iso] = strain_score
        metric_summary.setdefault("recovery_score", {})[iso] = recovery_score
        metric_summary.setdefault("efficiency_score", {})[iso] = efficiency_score
        metric_summary.setdefault("icu_occupancy_post", {})[iso] = round1(post["icu_occupancy_pct"])
        metric_summary.setdefault("ed_4hr_post", {})[iso] = round1(post["ed_4hr_pct"])
        metric_summary.setdefault("elective_wait_post", {})[iso] = round1(post["elective_wait_weeks"])
        metric_summary.setdefault("spend_per_capita_post", {})[iso] = round0(post["health_spend_per_capita_usd"])
        metric_summary.setdefault("burnout_2024", {})[iso] = round1(wf[wf["survey_year"] == 2024]["burnout_index"].iloc[0]) if 2024 in wf["survey_year"].values else None
        metric_summary.setdefault("vacancy_2024", {})[iso] = round1(wf[wf["survey_year"] == 2024]["vacancy_rate_pct"].iloc[0]) if 2024 in wf["survey_year"].values else None

        countries_data.append(CountryComparisonItem(
            iso3=info["iso3"],
            name=info["name"],
            who_region=info["who_region"],
            income_group=info["income_group"],
            population_millions=round1(info["population_millions"]),
            strain_score=strain_score,
            recovery_score=recovery_score,
            efficiency_score=efficiency_score,
            quadrant=quadrant,
            recovery_by_metric=recovery_by_metric,
            phase_table=phase_table,
            workforce=workforce,
            waste_proxies=waste_proxies,
            efficiency=efficiency,
        ))

    data = CountryComparisonResponse(countries=countries_data, metric_summary=metric_summary)
    return envelope(data.model_dump())


@app.get("/api/countries/{iso3}", response_model=Envelope)
async def get_scorecard(iso3: str):
    """Get full country scorecard."""
    c_id = get_country_id(iso3)
    info = get_country_info(iso3)

    # Scores
    strain_row = scores["strain"][scores["strain"]["country_id"] == c_id].iloc[0]
    recovery_row = scores["recovery"][scores["recovery"]["country_id"] == c_id].iloc[0]
    eff_row = scores["efficiency"][scores["efficiency"]["country_id"] == c_id].iloc[0]
    quad_row = scores["quadrant"][scores["quadrant"]["country_id"] == c_id].iloc[0]

    strain_score = round1(strain_row["strain_score"])
    recovery_score = round1(recovery_row["recovery_score"]) if recovery_row["recovery_score"] is not None else None
    efficiency_score = round1(eff_row["efficiency_score"])
    quadrant = quad_row["quadrant"]
    strain_median = round1(quad_row["strain_median"])
    recovery_median = round1(quad_row["recovery_median"])

    recovery_by_metric = {
        "icu": round1(recovery_row["icu_recovered_pct"]) if recovery_row["icu_recovered_pct"] is not None else None,
        "ed": round1(recovery_row["ed_recovered_pct"]) if recovery_row["ed_recovered_pct"] is not None else None,
        "wait": round1(recovery_row["wait_recovered_pct"]) if recovery_row["wait_recovered_pct"] is not None else None,
    }

    # Phase table
    c_phase = aggregations["country_phase"][aggregations["country_phase"]["country_id"] == c_id]
    pre = c_phase[c_phase["pandemic_phase"] == "Pre-Pandemic"].iloc[0]
    acute = c_phase[c_phase["pandemic_phase"] == "Acute Pandemic"].iloc[0]
    recovery_p = c_phase[c_phase["pandemic_phase"] == "Recovery"].iloc[0]
    post = c_phase[c_phase["pandemic_phase"] == "Post-Pandemic"].iloc[0]

    phase_table = [
        PhaseTableRow(
            metric="icu_occupancy_pct", label="ICU occupancy", unit="%", higher_is_worse=True,
            pre=round1(pre["icu_occupancy_pct"]), acute=round1(acute["icu_occupancy_pct"]),
            recovery=round1(recovery_p["icu_occupancy_pct"]), post=round1(post["icu_occupancy_pct"]),
            peak=round1(max(acute["icu_occupancy_pct"], recovery_p["icu_occupancy_pct"])),
            shock=round1(max(acute["icu_occupancy_pct"], recovery_p["icu_occupancy_pct"]) - pre["icu_occupancy_pct"]),
            recovered_pct=recovery_by_metric["icu"],
        ),
        PhaseTableRow(
            metric="ed_4hr_pct", label="ED 4-hour performance", unit="%", higher_is_worse=False,
            pre=round1(pre["ed_4hr_pct"]), acute=round1(acute["ed_4hr_pct"]),
            recovery=round1(recovery_p["ed_4hr_pct"]), post=round1(post["ed_4hr_pct"]),
            peak=round1(min(acute["ed_4hr_pct"], recovery_p["ed_4hr_pct"])),
            shock=round1(pre["ed_4hr_pct"] - min(acute["ed_4hr_pct"], recovery_p["ed_4hr_pct"])),
            recovered_pct=recovery_by_metric["ed"],
        ),
        PhaseTableRow(
            metric="elective_wait_weeks", label="Elective wait", unit="weeks", higher_is_worse=True,
            pre=round1(pre["elective_wait_weeks"]), acute=round1(acute["elective_wait_weeks"]),
            recovery=round1(recovery_p["elective_wait_weeks"]), post=round1(post["elective_wait_weeks"]),
            peak=round1(max(acute["elective_wait_weeks"], recovery_p["elective_wait_weeks"])),
            shock=round1((max(acute["elective_wait_weeks"], recovery_p["elective_wait_weeks"]) - pre["elective_wait_weeks"]) / pre["elective_wait_weeks"] * 100) if pre["elective_wait_weeks"] > 0 else 0,
            recovered_pct=recovery_by_metric["wait"],
        ),
    ]

    # Workforce
    wf = aggregations["country_year_workforce"][aggregations["country_year_workforce"]["country_id"] == c_id].sort_values("survey_year")
    workforce = WorkforceData(
        years=wf["survey_year"].astype(int).tolist(),
        burnout_index=[round1(x) for x in wf["burnout_index"].tolist()],
        vacancy_rate_pct=[round1(x) for x in wf["vacancy_rate_pct"].tolist()],
        doctors_per_1000=[round1(x) for x in wf["doctors_per_1000"].tolist()],
        nurses_per_1000=[round1(x) for x in wf["nurses_per_1000"].tolist()],
    )

    # Peers (income group)
    income_group = info["income_group"]
    peer_ids = store.country[store.country["income_group"] == income_group]["country_id"].tolist()
    peer_post = aggregations["country_phase"][
        (aggregations["country_phase"]["country_id"].isin(peer_ids)) &
        (aggregations["country_phase"]["pandemic_phase"] == "Post-Pandemic")
    ]
    peer_medians = {}
    for metric in ["elective_wait_weeks", "icu_occupancy_pct", "ed_4hr_pct", "avg_length_of_stay_days", "readmission_30d_pct", "health_spend_per_capita_usd"]:
        peer_medians[metric] = round1(peer_post[metric].median())

    country_post = post
    peer_metrics = []
    for metric, label in [
        ("elective_wait_weeks", "Elective wait"),
        ("icu_occupancy_pct", "ICU occupancy"),
        ("ed_4hr_pct", "ED 4-hour"),
        ("avg_length_of_stay_days", "Length of stay"),
        ("readmission_30d_pct", "Readmission"),
        ("health_spend_per_capita_usd", "Spend per capita"),
    ]:
        peer_metrics.append(PeerMetric(
            metric=label,
            country=round1(country_post[metric]),
            peer_median=peer_medians[metric],
            gap=round1(country_post[metric] - peer_medians[metric]),
        ))

    peers = PeersData(group=income_group, metrics=peer_metrics)

    # Waste proxies
    waste_row = scores["waste"][scores["waste"]["country_id"] == c_id].iloc[0]
    waste_proxies = WasteProxies(
        readmission_bed_days_per_100={
            "pre": round1(waste_row["readmission_bed_days_per_100_pre"]),
            "post": round1(waste_row["readmission_bed_days_per_100_post"]),
        },
        los_change_days=round1(waste_row["los_change_days"]),
        icu_high_pressure_share=round1(waste_row["icu_high_pressure_share"] * 100) / 100,
        spend_per_capita_usd=round0(waste_row["spend_per_capita_usd_post"]),
    )

    # Efficiency
    efficiency = EfficiencyData(
        score=efficiency_score,
        model_r2=round1(scores["efficiency_model"]["r2"] * 100) / 100,
        n=scores["efficiency_model"]["n"],
        coefficients={k: round1(v) for k, v in scores["efficiency_model"]["coefficients"].items()},
    )

    # Method texts
    method = MethodTextScorecard(
        strain=METHOD_STRAIN,
        recovery=METHOD_RECOVERY,
        efficiency=METHOD_EFFICIENCY,
        proxies=METHOD_PROXIES,
    )

    # Country object for scorecard
    country_obj = ScorecardCountry(
        iso3=info["iso3"],
        name=info["name"],
        who_region=info["who_region"],
        income_group=info["income_group"],
        population_millions=round1(info["population_millions"]),
        healthcare_model=info["healthcare_model"],
        is_eu_member=info["is_eu_member"],
        is_oecd_member=info["is_oecd_member"],
        strain_score=strain_score,
        recovery_score=recovery_score,
        efficiency_score=efficiency_score,
        quadrant=quadrant,
        recovery_by_metric=recovery_by_metric,
    )

    data = ScorecardResponse(
        country=country_obj,
        phase_table=phase_table,
        workforce=workforce,
        peers=peers,
        waste_proxies=waste_proxies,
        efficiency=efficiency,
        method=method,
    )
    return envelope(data.model_dump())


@app.get("/api/countries/{iso3}/timeseries", response_model=Envelope)
async def get_timeseries(
    iso3: str,
    metrics: str = "icu_occupancy_pct,ed_4hr_pct,elective_wait_weeks",
    freq: str = "quarter",
    peer: bool = False,
):
    """Get time series for a country."""
    c_id = get_country_id(iso3)
    metric_list = [m.strip() for m in metrics.split(",")]

    # Validate metrics
    valid_metrics = PERFORMANCE_METRICS + ["doctors_per_1000", "nurses_per_1000", "vacancy_rate_pct", "burnout_index"]
    for m in metric_list:
        if m not in valid_metrics:
            raise HTTPException(status_code=422, detail=f"Invalid metric: {m}")

    # Workforce metrics only allowed with freq=year
    workforce_metrics = {"doctors_per_1000", "nurses_per_1000", "vacancy_rate_pct", "burnout_index"}
    if any(m in workforce_metrics for m in metric_list) and freq != "year":
        raise HTTPException(status_code=422, detail="Workforce metrics require freq=year")

    if freq == "quarter":
        df = aggregations["country_quarter"][aggregations["country_quarter"]["country_id"] == c_id].sort_values("date_id")
        df = df.merge(store.date[["date_id", "year", "quarter"]], on="date_id", suffixes=("", "_dt"))
        df["label"] = df["year"].astype(str) + " Q" + df["quarter"].astype(str)
        x = df["label"].tolist()
    elif freq == "year":
        # For performance metrics: yearly mean of quarters
        perf = aggregations["country_quarter"][aggregations["country_quarter"]["country_id"] == c_id]
        perf_yearly = perf.groupby("year")[PERFORMANCE_METRICS].mean().reset_index()

        # For workforce metrics
        wf = aggregations["country_year_workforce"][aggregations["country_year_workforce"]["country_id"] == c_id]
        wf_yearly = wf[["survey_year"] + list(workforce_metrics)].rename(columns={"survey_year": "year"})

        df = perf_yearly.merge(wf_yearly, on="year", how="outer").sort_values("year")
        x = df["year"].astype(int).astype(str).tolist()
    else:
        raise HTTPException(status_code=422, detail="freq must be 'quarter' or 'year'")

    series = []
    for m in metric_list:
        if m in df.columns:
            values = [round1(v) if pd.notna(v) else None for v in df[m].tolist()]
        else:
            values = [None] * len(x)
        series.append(TimeseriesSeries(metric=m, values=values))

    # Peer median overlay (optional)
    if peer:
        income_group = get_country_info(iso3)["income_group"]
        peer_ids = store.country[store.country["income_group"] == income_group]["country_id"].tolist()

        if freq == "quarter":
            peer_df = aggregations["country_quarter"][
                aggregations["country_quarter"]["country_id"].isin(peer_ids)
            ].groupby("date_id")[metric_list].median().reset_index()
            peer_df = peer_df.merge(store.date[["date_id", "year", "quarter"]], on="date_id", suffixes=("", "_dt"))
            peer_df["label"] = peer_df["year"].astype(str) + " Q" + peer_df["quarter"].astype(str)
        else:
            peer_df = aggregations["country_quarter"][
                aggregations["country_quarter"]["country_id"].isin(peer_ids)
            ].groupby("year")[metric_list].median().reset_index()
            peer_df["label"] = peer_df["year"].astype(int).astype(str)

        for s in series:
            peer_values = [round1(v) if pd.notna(v) else None for v in peer_df[s.metric].tolist()]
            # Add as separate series with _peer suffix
            series.append(TimeseriesSeries(metric=f"{s.metric}_peer", values=peer_values))

    data = TimeseriesResponse(x=x, series=series)
    return envelope(data.model_dump())


@app.get("/api/countries/{iso3}/regions", response_model=Envelope)
async def get_regions(iso3: str):
    """Get latest-year values per region (optional, built last)."""
    c_id = get_country_id(iso3)

    # Latest performance data (Post-Pandemic, latest quarter)
    latest_date = store.date[store.date["pandemic_phase"] == "Post-Pandemic"]["date_id"].max()
    latest_perf = store.performance[
        (store.performance["country_id"] == c_id) &
        (store.performance["date_id"] == latest_date)
    ]

    # Merge with health_system
    regions_df = latest_perf.merge(store.health_system[["system_id", "system_code", "system_name", "area_type", "population_thousands", "hospitals_count"]], on="system_id")

    regions = []
    for _, row in regions_df.iterrows():
        regions.append(RegionData(
            system_code=row["system_code"],
            system_name=row["system_name"],
            area_type=row["area_type"],
            population_thousands=int(row["population_thousands"]),
            hospitals_count=int(row["hospitals_count"]),
            icu_occupancy_pct=round1(row["icu_occupancy_pct"]),
            ed_4hr_pct=round1(row["ed_4hr_pct"]),
            elective_wait_weeks=round1(row["elective_wait_weeks"]),
            excess_mortality_per_100k=round1(row["excess_mortality_per_100k"]),
            readmission_30d_pct=round1(row["readmission_30d_pct"]),
            avg_length_of_stay_days=round1(row["avg_length_of_stay_days"]),
            health_spend_per_capita_usd=round0(row["health_spend_per_capita_usd"]),
        ))

    data = RegionsResponse(regions=regions)
    return envelope(data.model_dump())


@app.get("/api/drivers", response_model=Envelope)
async def get_drivers():
    """Get driver correlations and country values."""
    pairs = [DriverPair(**p) for p in scores["driver_pairs"]]
    countries = [DriverCountry(**c) for c in scores["driver_countries"]]

    data = DriversResponse(
        pairs=pairs,
        countries=countries,
        caveat=scores["driver_caveat"],
    )
    return envelope(data.model_dump())


@app.get("/api/insights", response_model=Envelope)
async def list_insights():
    """List all 14 insight keys."""
    insights = [InsightListItem(**i) for i in get_insight_keys()]
    data = InsightsListResponse(insights=insights)
    return envelope(data.model_dump())


@app.get("/api/insights/{key}", response_model=Envelope)
async def get_insight(key: str):
    """Get a specific insight by key."""
    if key not in INSIGHT_KEYS:
        raise HTTPException(status_code=404, detail=f"Insight {key} not found")

    insight = compute_insight(
        key,
        aggregations["country_quarter"],
        aggregations["country_phase"],
        aggregations["country_year_workforce"],
        store.workforce,
        store.health_system,
        store.country,
    )

    # Convert chart to InsightChart
    chart = InsightChart(**insight["chart"])

    data = InsightResponse(
        key=insight["key"],
        title=insight["title"],
        finding=insight["finding"],
        definition=insight["definition"],
        periods=insight["periods"],
        table=insight["table"],
        chart=chart,
        caveat=insight["caveat"],
    )
    return envelope(data.model_dump())


@app.get("/api/countries/{iso3}/briefing", response_model=Envelope)
async def get_briefing(iso3: str, refresh: bool = False):
    """Get AI or template briefing for a country."""
    c_id = get_country_id(iso3)

    briefing = await generate_country_briefing(
        iso3,
        store.country,
        aggregations["country_phase"],
        aggregations["country_quarter"],
        aggregations["country_year_workforce"],
        scores["strain"],
        scores["recovery"],
        scores["quadrant"],
        scores["efficiency"],
        scores["efficiency_model"],
        scores["waste"],
        scores["driver_pairs"],
        scores["driver_caveat"],
        refresh=refresh,
    )

    data = BriefingResponse(**briefing)
    return envelope(data.model_dump())


@app.post("/api/chat", response_model=Envelope)
async def chat(request: Request, payload: ChatRequest):
    """Answer a data question using the configured server-side LLM."""
    view_context = payload.view_context
    if view_context is not None:
        if view_context.view == "country" and len(view_context.countries) != 1:
            raise HTTPException(
                status_code=422,
                detail="A country view must include exactly one country.",
            )
        for iso3 in view_context.countries:
            get_country_id(iso3)

    if not _is_site_related_question(
        payload.question,
        payload.history,
        has_view_context=view_context is not None,
    ):
        return envelope(ChatResponse(answer=_CHAT_SCOPE_REPLY).model_dump())

    if not llm.is_configured():
        raise HTTPException(
            status_code=503,
            detail=(
                "The AI assistant is not configured on this server. Set LLM_PROVIDER, "
                "LLM_API_KEY, and LLM_MODEL in the backend environment; "
                "OpenAI-compatible providers also require LLM_BASE_URL."
            ),
        )

    client_id = request.client.host if request.client else "unknown"
    _enforce_chat_rate_limit(client_id)

    recent_history = []
    history_chars_remaining = 3000
    for message in reversed(payload.history):
        formatted_message = f"{message.role.upper()}: {message.content}"
        if len(formatted_message) > history_chars_remaining:
            break
        recent_history.append(formatted_message)
        history_chars_remaining -= len(formatted_message) + 1
    history = "\n".join(reversed(recent_history)) or "(No previous messages.)"
    user_prompt = (
        "AUTHORITATIVE DATASET CONTEXT (JSON):\n"
        f"{_build_chat_context(payload.question, payload.history, view_context)}\n\n"
        "RECENT CONVERSATION:\n"
        f"{history}\n\n"
        "CURRENT QUESTION:\n"
        f"{payload.question}"
    )

    try:
        answer, _, _ = await llm.generate_briefing(CHAT_SYSTEM_PROMPT, user_prompt)
    except llm.LLMError as error:
        logger.warning("Sanivox chat provider request failed: %s", type(error).__name__)
        if error.status_code == 429:
            headers = {}
            if error.retry_after and error.retry_after.isdigit():
                headers["Retry-After"] = str(min(int(error.retry_after), 3600))
            raise HTTPException(
                status_code=429,
                detail="The AI provider is rate-limited or its usage quota is reached. Please wait and try again.",
                headers=headers,
            ) from error
        raise HTTPException(
            status_code=502,
            detail="The AI assistant could not answer right now. Please try again.",
        ) from error

    if not answer.strip():
        raise HTTPException(
            status_code=502,
            detail="The AI assistant returned an empty answer. Please try again.",
        )

    try:
        response_data = ChatResponse(answer=answer.strip()).model_dump()
    except ValueError as error:
        logger.warning("Sanivox chat provider response failed validation: %s", type(error).__name__)
        raise HTTPException(
            status_code=502,
            detail="The AI assistant returned an invalid answer. Please try again.",
        ) from error

    return envelope(response_data)


@app.delete("/api/countries/{iso3}/briefing/cache", response_model=Envelope)
async def clear_briefing_cache_endpoint(iso3: str):
    """Clear briefing cache for a specific country."""
    count = clear_briefing_cache(iso3)
    data = {"cleared": count, "iso3": iso3}
    return envelope(data)


@app.delete("/api/briefing/cache", response_model=Envelope)
async def clear_all_briefing_cache():
    """Clear all briefing caches."""
    count = clear_briefing_cache()
    data = {"cleared": count}
    return envelope(data)


@app.get("/api/version", response_model=Envelope)
async def get_version():
    """Get API version and build info."""
    data = VersionResponse(
        version="1.0.0",
        api_name="Health System Resilience Navigator",
        description="Backend API for analyzing health system performance across 32 countries using synthetic data",
        data_last_updated="2024 Q4 (synthetic data through 2024 Q4)",
        endpoints_count=12,
    )
    return envelope(data.model_dump())


# --- Static files (must be after API routes) ---
static_dir = os.path.join(os.path.dirname(__file__), "..", "static")
if os.path.exists(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")


# For running directly
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)