"""
Pydantic response schemas for the API.
Implements the envelope and response shapes from Section 8.3.
"""
import re
from typing import Any, Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field, field_validator
from datetime import datetime, UTC


class Meta(BaseModel):
    """Response metadata envelope."""
    synthetic: bool = True
    footer: str = "Synthetic data: simulated for a training challenge; not real-world evidence."
    generated_at: str = Field(default_factory=lambda: datetime.now(UTC).isoformat().replace("+00:00", "Z"))


class Envelope(BaseModel):
    """Standard API response envelope."""
    data: Dict[str, Any]
    meta: Meta = Field(default_factory=Meta)


# --- /api/health ---
class HealthResponse(BaseModel):
    status: str = "ok"
    rows: Dict[str, int]


# --- /api/meta ---
class PhaseInfo(BaseModel):
    name: str
    first_quarter: str
    last_quarter: str


class MetricCatalogue(BaseModel):
    key: str
    label: str
    unit: str
    higher_is_worse: bool


class ConstantsInfo(BaseModel):
    ICU_MIN_SHOCK_PP: float
    ED_MIN_SHOCK_PP: float
    WAIT_MIN_SHOCK_REL: float
    SIMILAR_BAND_PP: float
    RESP_RETURN_TOL: float
    ICU_PRESSURE_THRESHOLD: float
    WEAK_CORR_ABS: float


class MethodText(BaseModel):
    strain: str
    recovery: str
    efficiency: str
    proxies: str


class MetaResponse(BaseModel):
    phases: List[PhaseInfo]
    who_regions: List[str]
    income_groups: List[str]
    metric_catalogue: List[MetricCatalogue]
    constants: ConstantsInfo
    method_text: MethodText
    ai_enabled: bool


# --- /api/countries ---
class CountryListItem(BaseModel):
    iso3: str
    name: str
    who_region: str
    income_group: str
    population_millions: float
    strain_score: float
    recovery_score: float
    efficiency_score: float
    quadrant: str
    recovery_by_metric: Dict[str, float]


class CountriesResponse(BaseModel):
    countries: List[CountryListItem]
    medians: Dict[str, float]


# --- /api/countries/{iso3} (Scorecard) ---
class PhaseTableRow(BaseModel):
    metric: str
    label: str
    unit: str
    higher_is_worse: bool
    pre: float
    acute: float
    recovery: float
    post: float
    peak: float
    shock: float
    recovered_pct: Optional[float] = None


class WorkforceData(BaseModel):
    years: List[int]
    burnout_index: List[float]
    vacancy_rate_pct: List[float]
    doctors_per_1000: List[float]
    nurses_per_1000: List[float]


class PeerMetric(BaseModel):
    metric: str
    country: float
    peer_median: float
    gap: float


class PeersData(BaseModel):
    group: str
    metrics: List[PeerMetric]


class WasteProxies(BaseModel):
    readmission_bed_days_per_100: Dict[str, float]
    los_change_days: float
    icu_high_pressure_share: float
    spend_per_capita_usd: float


class EfficiencyData(BaseModel):
    score: float
    model_r2: float
    n: int
    coefficients: Dict[str, float]

    model_config = {"protected_namespaces": ()}


class MethodTextScorecard(BaseModel):
    strain: str
    recovery: str
    efficiency: str
    proxies: str


class ScorecardCountry(BaseModel):
    iso3: str
    name: str
    who_region: str
    income_group: str
    population_millions: float
    healthcare_model: str
    is_eu_member: bool
    is_oecd_member: bool
    strain_score: float
    recovery_score: float
    efficiency_score: float
    quadrant: str
    recovery_by_metric: Dict[str, float]


class ScorecardResponse(BaseModel):
    country: ScorecardCountry
    phase_table: List[PhaseTableRow]
    workforce: WorkforceData
    peers: PeersData
    waste_proxies: WasteProxies
    efficiency: EfficiencyData
    method: MethodTextScorecard


# --- /api/countries/{iso3}/timeseries ---
class TimeseriesSeries(BaseModel):
    metric: str
    values: List[float]


class TimeseriesResponse(BaseModel):
    x: List[str]
    series: List[TimeseriesSeries]


# --- /api/countries/{iso3}/regions ---
class RegionData(BaseModel):
    system_code: str
    system_name: str
    area_type: str
    population_thousands: int
    hospitals_count: int
    icu_occupancy_pct: float
    ed_4hr_pct: float
    elective_wait_weeks: float
    excess_mortality_per_100k: float
    readmission_30d_pct: float
    avg_length_of_stay_days: float
    health_spend_per_capita_usd: float


class RegionsResponse(BaseModel):
    regions: List[RegionData]


# --- /api/drivers ---
class DriverPair(BaseModel):
    x: str
    y: str
    r: float
    n: int
    strength: str
    direction: str


class DriverCountry(BaseModel):
    iso3: str
    name: str
    spend: float
    workforce_density: float
    vacancy: float
    burnout: float
    elective_wait: float
    length_of_stay: float
    readmission: float
    ed_4hr: float


class DriversResponse(BaseModel):
    pairs: List[DriverPair]
    countries: List[DriverCountry]
    caveat: str


# --- /api/insights ---
class InsightListItem(BaseModel):
    key: str
    title: str
    definition: str


class InsightsListResponse(BaseModel):
    insights: List[InsightListItem]


class InsightChart(BaseModel):
    type: str
    x: str
    y: Optional[str] = None
    series: List[Dict[str, Any]]
    trendline: Optional[Dict[str, Any]] = None


class InsightResponse(BaseModel):
    key: str
    title: str
    finding: str
    definition: str
    periods: str
    table: List[Dict[str, Any]]
    chart: InsightChart
    caveat: str


# --- /api/countries/{iso3}/briefing ---
class BriefingResponse(BaseModel):
    iso3: str
    text: str
    source: str  # "llm" or "template"
    model: Optional[str] = None
    facts: Dict[str, Any]
    generated_at: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def content_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank")
        return value


class ChatViewContext(BaseModel):
    view: Literal["country", "comparison"]
    countries: List[str] = Field(min_length=1, max_length=5)

    @field_validator("countries")
    @classmethod
    def country_codes_must_be_unique_iso3(cls, values: List[str]) -> List[str]:
        normalized = [value.strip().upper() for value in values]
        if any(not re.fullmatch(r"[A-Z]{3}", value) for value in normalized):
            raise ValueError("Country codes must be three-letter ISO codes.")
        if len(set(normalized)) != len(normalized):
            raise ValueError("Country codes must be unique.")
        return normalized


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1200)
    history: List[ChatMessage] = Field(default_factory=list, max_length=8)
    view_context: Optional[ChatViewContext] = None

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Question cannot be blank")
        return value


class ChatResponse(BaseModel):
    answer: str = Field(min_length=1, max_length=4000)


# --- Error responses ---
class ErrorResponse(BaseModel):
    error: str
    detail: str


# --- /api/countries/compare ---
class CountryComparisonItem(BaseModel):
    """Country data for comparison."""
    iso3: str
    name: str
    who_region: str
    income_group: str
    population_millions: float
    strain_score: float
    recovery_score: float
    efficiency_score: float
    quadrant: str
    recovery_by_metric: Dict[str, float]
    phase_table: List[PhaseTableRow]
    workforce: WorkforceData
    waste_proxies: WasteProxies
    efficiency: EfficiencyData


class CountryComparisonResponse(BaseModel):
    """Response for country comparison endpoint."""
    countries: List[CountryComparisonItem]
    metric_summary: Dict[str, Dict[str, float]]  # metric -> {country_iso3: value}


# --- /api/version ---
class VersionResponse(BaseModel):
    """API version and build info."""
    version: str
    api_name: str
    description: str
    data_last_updated: str
    endpoints_count: int