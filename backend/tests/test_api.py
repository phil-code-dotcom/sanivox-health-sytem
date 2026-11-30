"""
Tests for API endpoints.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.data import create_store
from app.aggregate import compute_all_aggregations
from app.scoring import compute_all_scores
import app.main as main_module


# Create a test client fixture that sets up the app state
@pytest.fixture(scope="session", autouse=True)
def setup_app():
    """Set up app state for testing."""
    store = create_store()
    aggregations = compute_all_aggregations(
        store.country, store.date, store.health_system,
        store.performance, store.workforce,
    )
    scores = compute_all_scores(
        store.country,
        aggregations["country_quarter"],
        aggregations["country_phase"],
        aggregations["country_year_workforce"],
    )
    # Set module globals
    main_module.store = store
    main_module.aggregations = aggregations
    main_module.scores = scores
    yield
    # Cleanup if needed


@pytest.fixture
def api_client():
    """Test client fixture."""
    with TestClient(app) as c:
        yield c


class TestHealthEndpoint:
    def test_health_returns_ok(self, api_client):
        response = api_client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["status"] == "ok"
        assert "rows" in data["data"]
        assert data["data"]["rows"]["performance"] == 5936
        assert data["data"]["rows"]["workforce"] == 1484
        assert data["data"]["rows"]["countries"] == 32
        assert data["data"]["rows"]["regions"] == 212
        # Check envelope
        assert data["meta"]["synthetic"] is True
        assert "footer" in data["meta"]


class TestMetaEndpoint:
    def test_meta_returns_structure(self, api_client):
        response = api_client.get("/api/meta")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert "phases" in d
        assert "who_regions" in d
        assert "income_groups" in d
        assert "metric_catalogue" in d
        assert "constants" in d
        assert "method_text" in d
        assert "ai_enabled" in d
        # Check constants
        assert d["constants"]["ICU_PRESSURE_THRESHOLD"] == 85.0
        assert d["constants"]["WEAK_CORR_ABS"] == 0.30
        # Check method texts present
        assert "strain" in d["method_text"]
        assert "recovery" in d["method_text"]
        assert "efficiency" in d["method_text"]
        assert "proxies" in d["method_text"]


class TestCountriesEndpoint:
    def test_countries_list(self, api_client):
        response = api_client.get("/api/countries")
        assert response.status_code == 200
        data = response.json()
        assert "countries" in data["data"]
        assert "medians" in data["data"]
        assert len(data["data"]["countries"]) == 32
        # Check first country structure
        c = data["data"]["countries"][0]
        assert "iso3" in c
        assert "name" in c
        assert "strain_score" in c
        assert "recovery_score" in c
        assert "efficiency_score" in c
        assert "quadrant" in c
        assert "recovery_by_metric" in c

    def test_countries_filter_who_region(self, api_client):
        response = api_client.get("/api/countries?who_region=European%20Region")
        assert response.status_code == 200
        data = response.json()
        for c in data["data"]["countries"]:
            assert c["who_region"] == "European Region"

    def test_countries_filter_income_group(self, api_client):
        response = api_client.get("/api/countries?income_group=High%20income")
        assert response.status_code == 200
        data = response.json()
        for c in data["data"]["countries"]:
            assert c["income_group"] == "High income"

    def test_countries_filter_quadrant(self, api_client):
        response = api_client.get("/api/countries?quadrant=Hit%20hard,%20recovered")
        assert response.status_code == 200
        data = response.json()
        for c in data["data"]["countries"]:
            assert c["quadrant"] == "Hit hard, recovered"

    def test_countries_sort_by_strain_desc(self, api_client):
        response = api_client.get("/api/countries?sort_by=strain_score&sort_order=desc")
        assert response.status_code == 200
        data = response.json()
        countries = data["data"]["countries"]
        scores = [c["strain_score"] for c in countries]
        assert scores == sorted(scores, reverse=True)

    def test_countries_sort_by_strain_asc(self, api_client):
        response = api_client.get("/api/countries?sort_by=strain_score&sort_order=asc")
        assert response.status_code == 200
        data = response.json()
        countries = data["data"]["countries"]
        scores = [c["strain_score"] for c in countries]
        assert scores == sorted(scores)

    def test_countries_sort_by_recovery(self, api_client):
        response = api_client.get("/api/countries?sort_by=recovery_score&sort_order=desc")
        assert response.status_code == 200
        data = response.json()
        countries = data["data"]["countries"]
        scores = [c["recovery_score"] for c in countries if c["recovery_score"] is not None]
        assert scores == sorted(scores, reverse=True)

    def test_countries_sort_by_efficiency(self, api_client):
        response = api_client.get("/api/countries?sort_by=efficiency_score&sort_order=desc")
        assert response.status_code == 200
        data = response.json()
        countries = data["data"]["countries"]
        scores = [c["efficiency_score"] for c in countries]
        assert scores == sorted(scores, reverse=True)

    def test_countries_sort_by_name(self, api_client):
        response = api_client.get("/api/countries?sort_by=name&sort_order=asc")
        assert response.status_code == 200
        data = response.json()
        countries = data["data"]["countries"]
        names = [c["name"] for c in countries]
        assert names == sorted(names)

    def test_countries_sort_by_population(self, api_client):
        response = api_client.get("/api/countries?sort_by=population_millions&sort_order=desc")
        assert response.status_code == 200
        data = response.json()
        countries = data["data"]["countries"]
        pops = [c["population_millions"] for c in countries]
        assert pops == sorted(pops, reverse=True)

    def test_countries_sort_invalid_field(self, api_client):
        # Invalid sort field should not error, just ignore sort
        response = api_client.get("/api/countries?sort_by=invalid&sort_order=desc")
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["countries"]) == 32


class TestComparisonEndpoint:
    def test_compare_countries(self, api_client):
        response = api_client.get("/api/countries/compare?iso3=GBR,DEU,FRA")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert "countries" in d
        assert "metric_summary" in d
        assert len(d["countries"]) == 3
        for c in d["countries"]:
            assert "iso3" in c
            assert "name" in c
            assert "strain_score" in c
            assert "recovery_score" in c
            assert "efficiency_score" in c
            assert "quadrant" in c
            assert "phase_table" in c
            assert len(c["phase_table"]) == 3
            assert "workforce" in c
            assert "waste_proxies" in c
            assert "efficiency" in c

        # Check metric_summary
        ms = d["metric_summary"]
        assert "strain_score" in ms
        assert "recovery_score" in ms
        assert "efficiency_score" in ms
        assert "icu_occupancy_post" in ms
        assert "ed_4hr_post" in ms
        assert "elective_wait_post" in ms
        assert "spend_per_capita_post" in ms
        assert "burnout_2024" in ms
        assert "vacancy_2024" in ms
        # Each metric has all 3 countries
        for metric, values in ms.items():
            assert set(values.keys()) == {"GBR", "DEU", "FRA"}

    def test_compare_min_two_countries(self, api_client):
        response = api_client.get("/api/countries/compare?iso3=GBR,DEU")
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["countries"]) == 2

    def test_compare_max_five_countries(self, api_client):
        response = api_client.get("/api/countries/compare?iso3=GBR,DEU,FRA,USA,CAN")
        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]["countries"]) == 5

    def test_compare_too_few_countries(self, api_client):
        response = api_client.get("/api/countries/compare?iso3=GBR")
        assert response.status_code == 422
        assert "At least 2 countries" in response.json()["detail"]

    def test_compare_too_many_countries(self, api_client):
        response = api_client.get("/api/countries/compare?iso3=GBR,DEU,FRA,USA,CAN,AUS,NZL")
        assert response.status_code == 422
        assert "Maximum 5 countries" in response.json()["detail"]

    def test_compare_invalid_country(self, api_client):
        response = api_client.get("/api/countries/compare?iso3=GBR,XXX")
        assert response.status_code == 404


class TestScorecardEndpoint:
    def test_scorecard_gbr(self, api_client):
        response = api_client.get("/api/countries/GBR")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["country"]["iso3"] == "GBR"
        assert d["country"]["name"] == "United Kingdom"
        assert "phase_table" in d
        assert len(d["phase_table"]) == 3
        assert "workforce" in d
        assert "peers" in d
        assert "waste_proxies" in d
        assert "efficiency" in d
        assert "method" in d

    def test_scorecard_404(self, api_client):
        response = api_client.get("/api/countries/XXX")
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert "XXX" in data["detail"]

    def test_scorecard_structure(self, api_client):
        response = api_client.get("/api/countries/DEU")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        # Phase table has required fields
        for row in d["phase_table"]:
            assert "metric" in row
            assert "label" in row
            assert "unit" in row
            assert "higher_is_worse" in row
            assert "pre" in row
            assert "acute" in row
            assert "recovery" in row
            assert "post" in row
            assert "peak" in row
            assert "shock" in row
            assert "recovered_pct" in row
        # Workforce
        wf = d["workforce"]
        assert "years" in wf
        assert "burnout_index" in wf
        assert "vacancy_rate_pct" in wf
        assert "doctors_per_1000" in wf
        assert "nurses_per_1000" in wf
        # Peers
        assert d["peers"]["group"] == "High income"
        assert len(d["peers"]["metrics"]) > 0
        # Waste proxies
        wp = d["waste_proxies"]
        assert "readmission_bed_days_per_100" in wp
        assert "los_change_days" in wp
        assert "icu_high_pressure_share" in wp
        assert "spend_per_capita_usd" in wp
        # Efficiency
        eff = d["efficiency"]
        assert "score" in eff
        assert "model_r2" in eff
        assert "n" in eff
        assert "coefficients" in eff


class TestTimeseriesEndpoint:
    def test_timeseries_default(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert "x" in d
        assert "series" in d
        assert len(d["x"]) == 28  # 28 quarters
        assert len(d["series"]) == 3  # default 3 metrics

    def test_timeseries_custom_metrics(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?metrics=icu_occupancy_pct,ed_4hr_pct")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert len(d["series"]) == 2

    def test_timeseries_freq_year(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?freq=year")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert len(d["x"]) == 7  # 2018-2024

    def test_timeseries_workforce_requires_year(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?metrics=vacancy_rate_pct&freq=quarter")
        assert response.status_code == 422

    def test_timeseries_workforce_with_year(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?metrics=vacancy_rate_pct&freq=year")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert len(d["series"]) == 1
        assert d["series"][0]["metric"] == "vacancy_rate_pct"

    def test_timeseries_invalid_metric(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?metrics=invalid_metric")
        assert response.status_code == 422

    def test_timeseries_invalid_freq(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?freq=month")
        assert response.status_code == 422


class TestRegionsEndpoint:
    def test_regions_gbr(self, api_client):
        response = api_client.get("/api/countries/GBR/regions")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert "regions" in d
        assert len(d["regions"]) == 12  # UK has 12 regions
        for r in d["regions"]:
            assert "system_code" in r
            assert "system_name" in r
            assert "area_type" in r
            assert "population_thousands" in r
            assert "hospitals_count" in r
            assert "icu_occupancy_pct" in r
            assert "ed_4hr_pct" in r
            assert "elective_wait_weeks" in r


class TestDriversEndpoint:
    def test_drivers_structure(self, api_client):
        response = api_client.get("/api/drivers")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert "pairs" in d
        assert "countries" in d
        assert "caveat" in d
        assert len(d["pairs"]) > 0
        assert len(d["countries"]) == 32
        # Check pair structure
        for p in d["pairs"]:
            assert "x" in p
            assert "y" in p
            assert "r" in p
            assert "n" in p
            assert "strength" in p
            assert "direction" in p
        # Check caveat
        assert "correlation" in d["caveat"].lower()
        assert "cause" in d["caveat"].lower()

    def test_drivers_key_correlations(self, api_client):
        response = api_client.get("/api/drivers")
        data = response.json()
        pairs = data["data"]["pairs"]
        # Find specific pairs from C3 checkpoints
        pair_dict = {(p["x"], p["y"]): p for p in pairs}
        pair_dict.update({(p["y"], p["x"]): p for p in pairs})

        # spend - workforce_density: strong positive (~0.91)
        p = pair_dict.get(("spend", "workforce_density")) or pair_dict.get(("workforce_density", "spend"))
        assert p is not None
        assert abs(p["r"] - 0.91) <= 0.05
        assert p["strength"] == "strong"
        assert p["direction"] == "positive"

        # spend - elective_wait: moderate negative (~-0.56)
        p = pair_dict.get(("spend", "elective_wait")) or pair_dict.get(("elective_wait", "spend"))
        assert p is not None
        assert abs(p["r"] - (-0.56)) <= 0.05
        assert p["strength"] == "moderate"
        assert p["direction"] == "negative"


class TestInsightsEndpoint:
    def test_insights_list(self, api_client):
        response = api_client.get("/api/insights")
        assert response.status_code == 200
        data = response.json()
        assert "insights" in data["data"]
        assert len(data["data"]["insights"]) == 14
        for i in data["data"]["insights"]:
            assert "key" in i
            assert "title" in i
            assert "definition" in i

    def test_insight_icu_shock(self, api_client):
        response = api_client.get("/api/insights/icu-shock")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "icu-shock"
        assert "finding" in d
        assert "definition" in d
        assert "periods" in d
        assert "table" in d
        assert "chart" in d
        assert "caveat" in d
        assert "synthetic" in d["caveat"].lower()

    def test_insight_ed_trough(self, api_client):
        response = api_client.get("/api/insights/ed-trough")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "ed-trough"
        assert "2022 Q3" in d["finding"]
        assert "63.01" in d["finding"]

    def test_insight_respiratory_return(self, api_client):
        response = api_client.get("/api/insights/respiratoryreturn")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "respiratoryreturn"
        assert "8.66" in d["finding"]
        assert "10.92" in d["finding"]

    def test_insight_elective_backlog(self, api_client):
        response = api_client.get("/api/insights/electivebacklog")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "electivebacklog"
        assert "86%" in d["finding"] or "86" in d["finding"]

    def test_insight_nordic_germany_waits(self, api_client):
        response = api_client.get("/api/insights/nordic-germanywaits")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "nordic-germanywaits"
        assert "Germany" in d["finding"]
        assert "24.1" in d["finding"]
        assert "9.4" in d["finding"]

    def test_insight_uk_elective_vs_eu(self, api_client):
        response = api_client.get("/api/insights/uk-elective-vseu")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "uk-elective-vseu"
        assert "7.8" in d["finding"]
        assert "15.4" in d["finding"]

    def test_insight_uk_spend_vs_eu(self, api_client):
        response = api_client.get("/api/insights/uk-spend-vs-eu")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "uk-spend-vs-eu"
        assert "4,758" in d["finding"] or "4758" in d["finding"]
        assert "5,544" in d["finding"] or "5544" in d["finding"]

    def test_insight_burnout_trend(self, api_client):
        response = api_client.get("/api/insights/burnout-trend")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "burnout-trend"
        assert "57.9" in d["finding"]
        assert "72.2" in d["finding"]

    def test_insight_vacancy_vs_burnout(self, api_client):
        response = api_client.get("/api/insights/vacancy-vsburnout")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "vacancy-vsburnout"
        assert "0.580" in d["finding"] or "0.58" in d["finding"]
        assert "moderate" in d["finding"].lower()
        assert "positive" in d["finding"].lower()
        assert d["chart"]["y"] == "burnout_index"
        assert d["chart"]["trendline"]["slope"] > 0
        assert d["chart"]["series"][0]["data"]

    def test_insight_uk_vacancy_vs_eu(self, api_client):
        response = api_client.get("/api/insights/uk-vacancy-vseu")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "uk-vacancy-vseu"
        assert "9.2" in d["finding"]
        assert "16.7" in d["finding"]

    def test_insight_burnout_after_2022(self, api_client):
        response = api_client.get("/api/insights/burnout-after2022")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "burnout-after2022"
        assert "74.1" in d["finding"]
        assert "69.8" in d["finding"]

    def test_insight_cvd_trend(self, api_client):
        response = api_client.get("/api/insights/cvd-trend")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "cvd-trend"
        assert "African" in d["finding"]
        assert "European" in d["finding"]

    def test_insight_diabetes_trend(self, api_client):
        response = api_client.get("/api/insights/diabetes-trend")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "diabetes-trend"
        assert "African" in d["finding"]
        assert "European" in d["finding"]

    def test_insight_cancer_trend(self, api_client):
        response = api_client.get("/api/insights/cancer-trend")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["key"] == "cancer-trend"
        assert "High income" in d["finding"]
        assert "recorded" in d["caveat"].lower()
        assert "diagnostic" in d["caveat"].lower()

    def test_insight_404(self, api_client):
        response = api_client.get("/api/insights/unknown-key")
        assert response.status_code == 404


class TestBriefingEndpoint:
    def test_briefing_template(self, api_client):
        """With LLM_PROVIDER=none, should return template briefing."""
        response = api_client.get("/api/countries/GBR/briefing")
        assert response.status_code == 200
        data = response.json()
        d = data["data"]
        assert d["iso3"] == "GBR"
        assert d["source"] == "template"
        assert d["model"] is None
        assert "text" in d
        assert "facts" in d
        assert "generated_at" in d
        # Check four headings
        text = d["text"]
        assert "Situation:" in text
        assert "What the data shows:" in text
        assert "Recommendation:" in text
        assert "Caveats:" in text
        assert "synthetic" in text.lower()

    def test_briefing_all_countries(self, api_client):
        """All 32 countries should return a briefing."""
        for iso3 in ["GBR", "DEU", "FIN", "RWA", "NZL", "USA", "JPN", "CHN", "IND", "ZAF"]:
            response = api_client.get(f"/api/countries/{iso3}/briefing")
            assert response.status_code == 200
            data = response.json()
            assert data["data"]["iso3"] == iso3
            assert data["data"]["source"] == "template"
            assert "Situation:" in data["data"]["text"]

    def test_briefing_404(self, api_client):
        response = api_client.get("/api/countries/XXX/briefing")
        assert response.status_code == 404


class TestChatEndpoint:
    def test_chat_redirects_unrelated_questions_without_calling_provider(self, api_client, monkeypatch):
        async def unexpected_provider_call(system, user):
            pytest.fail("Out-of-scope questions must not be sent to the AI provider")

        monkeypatch.setattr(main_module.llm, "generate_briefing", unexpected_provider_call)

        response = api_client.post("/api/chat", json={"question": "Write me a poem about football"})

        assert response.status_code == 200
        assert "Sanivox dashboard" in response.json()["data"]["answer"]

    def test_chat_allows_a_contextual_follow_up(self, api_client, monkeypatch):
        captured = {}

        async def fake_generate_briefing(system, user):
            captured["user"] = user
            return "The recovery score is relative to the synthetic dataset.", "llm", "mock-model"

        monkeypatch.setattr(main_module.settings, "llm_provider", "openai_compatible")
        monkeypatch.setattr(main_module.settings, "llm_api_key", "test-key")
        monkeypatch.setattr(main_module.settings, "llm_model", "mock-model")
        monkeypatch.setattr(main_module.settings, "llm_base_url", "https://example.invalid/v1")
        monkeypatch.setattr(main_module.llm, "generate_briefing", fake_generate_briefing)

        response = api_client.post(
            "/api/chat",
            json={
                "question": "Why?",
                "history": [{"role": "user", "content": "Which country has the strongest recovery?"}],
            },
        )

        assert response.status_code == 200
        assert "Which country has the strongest recovery?" in captured["user"]

    def test_chat_accepts_assistant_history_longer_than_user_question_limit(self, api_client, monkeypatch):
        async def fake_generate_briefing(system, user):
            return "Follow-up answered from the dataset.", "llm", "mock-model"

        monkeypatch.setattr(main_module.settings, "llm_provider", "openai_compatible")
        monkeypatch.setattr(main_module.settings, "llm_api_key", "test-key")
        monkeypatch.setattr(main_module.settings, "llm_model", "mock-model")
        monkeypatch.setattr(main_module.settings, "llm_base_url", "https://example.invalid/v1")
        monkeypatch.setattr(main_module.llm, "generate_briefing", fake_generate_briefing)

        response = api_client.post(
            "/api/chat",
            json={
                "question": "Can you explain that?",
                "history": [
                    {"role": "user", "content": "What are the workforce correlations?"},
                    {"role": "assistant", "content": "A detailed dataset explanation. " * 60},
                ],
            },
        )

        assert response.status_code == 200
        assert response.json()["data"]["answer"] == "Follow-up answered from the dataset."

    def test_chat_uses_dataset_context_and_recent_history(self, api_client, monkeypatch):
        captured = {}

        async def fake_generate_briefing(system, user):
            captured["system"] = system
            captured["user"] = user
            return "The dataset is synthetic.", "llm", "mock-model"

        monkeypatch.setattr(main_module.settings, "llm_provider", "openai_compatible")
        monkeypatch.setattr(main_module.settings, "llm_api_key", "test-key")
        monkeypatch.setattr(main_module.settings, "llm_model", "mock-model")
        monkeypatch.setattr(main_module.settings, "llm_base_url", "https://example.invalid/v1")
        monkeypatch.setattr(main_module.llm, "generate_briefing", fake_generate_briefing)

        response = api_client.post(
            "/api/chat",
            json={
                "question": "What happened to ICU occupancy?",
                "history": [{"role": "assistant", "content": "We were discussing the UK."}],
            },
        )

        assert response.status_code == 200
        assert response.json()["data"]["answer"] == "The dataset is synthetic."
        assert "synthetic health-system" in captured["system"]
        assert "icu-shock" in captured["user"]
        assert "We were discussing the UK." in captured["user"]
        assert len(captured["user"].encode()) < 8_000

    def test_chat_context_omits_unrequested_metrics_and_insight_tables(self, api_client):
        context = main_module._build_chat_context("Which country has the strongest recovery?")
        assert len(context.encode()) < 12_000
        assert '"table"' not in context
        assert '"country_metrics"' not in context
        assert '"driver_correlations"' not in context

    def test_chat_context_includes_metric_data_when_relevant(self, api_client):
        context = main_module._build_chat_context("Compare elective wait by country")
        assert '"country_metrics"' in context
        assert len(context.encode()) < 8_000

    def test_chat_context_is_targeted_for_workforce_correlations(self, api_client):
        context = main_module._build_chat_context("What are the main workforce correlations?")
        assert '"driver_correlations"' in context
        assert '"country_scores"' not in context
        assert '"insights"' not in context
        assert len(context.encode()) < 8_000

    def test_chat_rejects_unconfigured_provider(self, api_client, monkeypatch):
        monkeypatch.setattr(main_module.settings, "llm_provider", "none")
        response = api_client.post("/api/chat", json={"question": "Compare countries"})
        assert response.status_code == 503
        assert "not configured" in response.json()["detail"]

    def test_chat_rejects_oversized_history(self, api_client):
        response = api_client.post(
            "/api/chat",
            json={
                "question": "Compare countries",
                "history": [{"role": "user", "content": "previous"}] * 9,
            },
        )
        assert response.status_code == 422

    def test_chat_hides_provider_error_details(self, api_client, monkeypatch):
        async def failed_generate_briefing(system, user):
            raise main_module.llm.LLMError("provider response contained sensitive details")

        monkeypatch.setattr(main_module.settings, "llm_provider", "openai_compatible")
        monkeypatch.setattr(main_module.settings, "llm_api_key", "test-key")
        monkeypatch.setattr(main_module.settings, "llm_model", "mock-model")
        monkeypatch.setattr(main_module.settings, "llm_base_url", "https://example.invalid/v1")
        monkeypatch.setattr(main_module.llm, "generate_briefing", failed_generate_briefing)

        response = api_client.post("/api/chat", json={"question": "Compare countries"})

        assert response.status_code == 502
        assert "sensitive details" not in response.json()["detail"]

    def test_chat_reports_provider_rate_limit(self, api_client, monkeypatch):
        async def rate_limited_generate_briefing(system, user):
            raise main_module.llm.LLMError(
                "OpenAI-compatible API error: 429",
                status_code=429,
                retry_after="15",
            )

        monkeypatch.setattr(main_module.settings, "llm_provider", "openai_compatible")
        monkeypatch.setattr(main_module.settings, "llm_api_key", "test-key")
        monkeypatch.setattr(main_module.settings, "llm_model", "mock-model")
        monkeypatch.setattr(main_module.settings, "llm_base_url", "https://example.invalid/v1")
        monkeypatch.setattr(main_module.llm, "generate_briefing", rate_limited_generate_briefing)

        response = api_client.post("/api/chat", json={"question": "What does the recovery score mean?"})

        assert response.status_code == 429
        assert "rate-limited" in response.json()["detail"]
        assert response.headers["Retry-After"] == "15"

    def test_chat_rate_limits_requests_per_client(self, api_client, monkeypatch):
        async def fake_generate_briefing(system, user):
            return "The dataset is synthetic.", "llm", "mock-model"

        main_module._chat_requests_by_client.clear()
        monkeypatch.setattr(main_module.settings, "llm_provider", "openai_compatible")
        monkeypatch.setattr(main_module.settings, "llm_api_key", "test-key")
        monkeypatch.setattr(main_module.settings, "llm_model", "mock-model")
        monkeypatch.setattr(main_module.settings, "llm_base_url", "https://example.invalid/v1")
        monkeypatch.setattr(main_module.llm, "generate_briefing", fake_generate_briefing)

        for _ in range(8):
            response = api_client.post("/api/chat", json={"question": "Compare countries"})
            assert response.status_code == 200

        limited_response = api_client.post("/api/chat", json={"question": "Compare countries"})
        assert limited_response.status_code == 429
        assert "Retry-After" in limited_response.headers


class TestEnvelopeAndFooter:
    def test_all_endpoints_have_envelope_and_footer(self, api_client):
        """Every successful response should have envelope with footer."""
        endpoints = [
            "/api/health",
            "/api/meta",
            "/api/countries",
            "/api/countries/GBR",
            "/api/countries/GBR/timeseries",
            "/api/countries/GBR/regions",
            "/api/drivers",
            "/api/insights",
            "/api/insights/icu-shock",
            "/api/countries/GBR/briefing",
        ]
        for ep in endpoints:
            response = api_client.get(ep)
            assert response.status_code == 200, f"{ep} failed"
            data = response.json()
            assert "data" in data
            assert "meta" in data
            assert data["meta"]["synthetic"] is True
            assert data["meta"]["footer"] == "Synthetic data: simulated for a training challenge; not real-world evidence."
            assert "generated_at" in data["meta"]


class TestErrorResponses:
    def test_404_country_not_found(self, api_client):
        response = api_client.get("/api/countries/XXX")
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert "XXX" in data["detail"]

    def test_422_invalid_timeseries_freq(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?freq=invalid")
        assert response.status_code == 422

    def test_422_workforce_metric_with_quarter(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?metrics=vacancy_rate_pct&freq=quarter")
        assert response.status_code == 422

    def test_422_invalid_metric(self, api_client):
        response = api_client.get("/api/countries/GBR/timeseries?metrics=not_a_metric")
        assert response.status_code == 422