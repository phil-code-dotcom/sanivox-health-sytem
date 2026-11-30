"""
Tests for scoring calculations - checkpoints C1 and C2 from specification.
"""
import pandas as pd
import numpy as np
import pytest
from app.data import load_and_validate
from app.aggregate import compute_all_aggregations
from app.scoring import compute_all_scores
from app.config import PANDEMIC_PHASES


@pytest.fixture(scope="module")
def data():
    """Load data and compute aggregations and scores once per module."""
    country, date, health_system, performance, workforce = load_and_validate()
    aggregations = compute_all_aggregations(country, date, health_system, performance, workforce)
    scores = compute_all_scores(
        country,
        aggregations["country_quarter"],
        aggregations["country_phase"],
        aggregations["country_year_workforce"],
    )
    return {
        "country": country,
        "date": date,
        "health_system": health_system,
        "performance": performance,
        "workforce": workforce,
        "aggregations": aggregations,
        "scores": scores,
    }


class TestC1Checkpoints:
    """C1: Country-average phase means from specification Table."""

    def test_icu_occupancy_phase_means(self, data):
        """ICU occupancy % phase means should match C1 checkpoints."""
        global_phase = data["aggregations"]["global_phase"]
        pre = global_phase[global_phase["pandemic_phase"] == "Pre-Pandemic"]["icu_occupancy_pct"].values[0]
        acute = global_phase[global_phase["pandemic_phase"] == "Acute Pandemic"]["icu_occupancy_pct"].values[0]
        recovery = global_phase[global_phase["pandemic_phase"] == "Recovery"]["icu_occupancy_pct"].values[0]
        post = global_phase[global_phase["pandemic_phase"] == "Post-Pandemic"]["icu_occupancy_pct"].values[0]

        assert abs(pre - 71.03) <= 0.05, f"ICU Pre: {pre}"
        assert abs(acute - 81.21) <= 0.05, f"ICU Acute: {acute}"
        assert abs(recovery - 75.16) <= 0.05, f"ICU Recovery: {recovery}"
        assert abs(post - 70.94) <= 0.05, f"ICU Post: {post}"

    def test_ed_4hr_phase_means(self, data):
        """ED 4-hour % phase means should match C1 checkpoints."""
        global_phase = data["aggregations"]["global_phase"]
        pre = global_phase[global_phase["pandemic_phase"] == "Pre-Pandemic"]["ed_4hr_pct"].values[0]
        acute = global_phase[global_phase["pandemic_phase"] == "Acute Pandemic"]["ed_4hr_pct"].values[0]
        recovery = global_phase[global_phase["pandemic_phase"] == "Recovery"]["ed_4hr_pct"].values[0]
        post = global_phase[global_phase["pandemic_phase"] == "Post-Pandemic"]["ed_4hr_pct"].values[0]

        assert abs(pre - 79.68) <= 0.05, f"ED Pre: {pre}"
        assert abs(acute - 75.94) <= 0.05, f"ED Acute: {acute}"
        assert abs(recovery - 63.42) <= 0.05, f"ED Recovery: {recovery}"
        assert abs(post - 68.58) <= 0.05, f"ED Post: {post}"

    def test_elective_wait_phase_means(self, data):
        """Elective wait weeks phase means should match C1 checkpoints."""
        global_phase = data["aggregations"]["global_phase"]
        pre = global_phase[global_phase["pandemic_phase"] == "Pre-Pandemic"]["elective_wait_weeks"].values[0]
        acute = global_phase[global_phase["pandemic_phase"] == "Acute Pandemic"]["elective_wait_weeks"].values[0]
        recovery = global_phase[global_phase["pandemic_phase"] == "Recovery"]["elective_wait_weeks"].values[0]
        post = global_phase[global_phase["pandemic_phase"] == "Post-Pandemic"]["elective_wait_weeks"].values[0]

        assert abs(pre - 9.61) <= 0.05, f"Wait Pre: {pre}"
        assert abs(acute - 15.80) <= 0.05, f"Wait Acute: {acute}"
        assert abs(recovery - 15.78) <= 0.05, f"Wait Recovery: {recovery}"
        assert abs(post - 12.77) <= 0.05, f"Wait Post: {post}"

    def test_respiratory_phase_means(self, data):
        """Respiratory illness % phase means should match C1 checkpoints."""
        global_phase = data["aggregations"]["global_phase"]
        pre = global_phase[global_phase["pandemic_phase"] == "Pre-Pandemic"]["respiratory_illness_pct"].values[0]
        acute = global_phase[global_phase["pandemic_phase"] == "Acute Pandemic"]["respiratory_illness_pct"].values[0]
        recovery = global_phase[global_phase["pandemic_phase"] == "Recovery"]["respiratory_illness_pct"].values[0]
        post = global_phase[global_phase["pandemic_phase"] == "Post-Pandemic"]["respiratory_illness_pct"].values[0]

        assert abs(pre - 8.66) <= 0.05, f"Resp Pre: {pre}"
        assert abs(acute - 10.43) <= 0.05, f"Resp Acute: {acute}"
        assert abs(recovery - 9.16) <= 0.05, f"Resp Recovery: {recovery}"
        assert abs(post - 8.62) <= 0.05, f"Resp Post: {post}"

    def test_excess_mortality_phase_means(self, data):
        """Excess mortality per 100k phase means should match C1 checkpoints."""
        global_phase = data["aggregations"]["global_phase"]
        pre = global_phase[global_phase["pandemic_phase"] == "Pre-Pandemic"]["excess_mortality_per_100k"].values[0]
        acute = global_phase[global_phase["pandemic_phase"] == "Acute Pandemic"]["excess_mortality_per_100k"].values[0]
        recovery = global_phase[global_phase["pandemic_phase"] == "Recovery"]["excess_mortality_per_100k"].values[0]
        post = global_phase[global_phase["pandemic_phase"] == "Post-Pandemic"]["excess_mortality_per_100k"].values[0]

        assert abs(pre - 0.13) <= 0.05, f"ExMort Pre: {pre}"
        assert abs(acute - 24.36) <= 0.05, f"ExMort Acute: {acute}"
        assert abs(recovery - 19.08) <= 0.05, f"ExMort Recovery: {recovery}"
        assert abs(post - 10.05) <= 0.05, f"ExMort Post: {post}"

    def test_readmission_phase_means(self, data):
        """Readmission 30-day % phase means should match C1 checkpoints."""
        global_phase = data["aggregations"]["global_phase"]
        pre = global_phase[global_phase["pandemic_phase"] == "Pre-Pandemic"]["readmission_30d_pct"].values[0]
        acute = global_phase[global_phase["pandemic_phase"] == "Acute Pandemic"]["readmission_30d_pct"].values[0]
        recovery = global_phase[global_phase["pandemic_phase"] == "Recovery"]["readmission_30d_pct"].values[0]
        post = global_phase[global_phase["pandemic_phase"] == "Post-Pandemic"]["readmission_30d_pct"].values[0]

        assert abs(pre - 13.19) <= 0.05, f"Readm Pre: {pre}"
        assert abs(acute - 13.09) <= 0.05, f"Readm Acute: {acute}"
        assert abs(recovery - 13.13) <= 0.05, f"Readm Recovery: {recovery}"
        assert abs(post - 13.14) <= 0.05, f"Readm Post: {post}"

    def test_los_phase_means(self, data):
        """Length of stay days phase means should match C1 checkpoints."""
        global_phase = data["aggregations"]["global_phase"]
        pre = global_phase[global_phase["pandemic_phase"] == "Pre-Pandemic"]["avg_length_of_stay_days"].values[0]
        acute = global_phase[global_phase["pandemic_phase"] == "Acute Pandemic"]["avg_length_of_stay_days"].values[0]
        recovery = global_phase[global_phase["pandemic_phase"] == "Recovery"]["avg_length_of_stay_days"].values[0]
        post = global_phase[global_phase["pandemic_phase"] == "Post-Pandemic"]["avg_length_of_stay_days"].values[0]

        assert abs(pre - 6.96) <= 0.05, f"LOS Pre: {pre}"
        assert abs(acute - 6.99) <= 0.05, f"LOS Acute: {acute}"
        assert abs(recovery - 6.97) <= 0.05, f"LOS Recovery: {recovery}"
        assert abs(post - 6.97) <= 0.05, f"LOS Post: {post}"


class TestC2Checkpoints:
    """C2: Scores for selected countries from specification."""

    def get_country_scores(self, data, iso3):
        """Helper to get scores for a country by iso3."""
        c_id = data["country"][data["country"]["iso3"] == iso3]["country_id"].values[0]
        strain = data["scores"]["strain"][data["scores"]["strain"]["country_id"] == c_id].iloc[0]
        recovery = data["scores"]["recovery"][data["scores"]["recovery"]["country_id"] == c_id].iloc[0]
        quadrant = data["scores"]["quadrant"][data["scores"]["quadrant"]["country_id"] == c_id].iloc[0]
        return strain, recovery, quadrant

    def test_gbr_scores(self, data):
        """United Kingdom (GBR) scores."""
        strain, recovery, quadrant = self.get_country_scores(data, "GBR")
        assert abs(strain["strain_score"] - 45.5) <= 0.1, f"GBR strain: {strain['strain_score']}"
        assert abs(recovery["recovery_score"] - 44.7) <= 0.1, f"GBR recovery: {recovery['recovery_score']}"
        assert quadrant["quadrant"] == "Mild, lagging", f"GBR quadrant: {quadrant['quadrant']}"
        assert abs(recovery["icu_recovered_pct"] - 100.0) <= 0.1
        assert abs(recovery["ed_recovered_pct"] - 34.0) <= 0.1
        assert abs(recovery["wait_recovered_pct"] - 0.0) <= 0.1

    def test_deu_scores(self, data):
        """Germany (DEU) scores."""
        strain, recovery, quadrant = self.get_country_scores(data, "DEU")
        assert abs(strain["strain_score"] - 82.7) <= 0.1, f"DEU strain: {strain['strain_score']}"
        assert abs(recovery["recovery_score"] - 77.8) <= 0.1, f"DEU recovery: {recovery['recovery_score']}"
        assert quadrant["quadrant"] == "Hit hard, recovered", f"DEU quadrant: {quadrant['quadrant']}"
        assert abs(recovery["icu_recovered_pct"] - 98.0) <= 0.5
        assert abs(recovery["ed_recovered_pct"] - 35.0) <= 0.5
        assert abs(recovery["wait_recovered_pct"] - 100.0) <= 0.5

    def test_fin_scores(self, data):
        """Finland (FIN) scores."""
        strain, recovery, quadrant = self.get_country_scores(data, "FIN")
        assert abs(strain["strain_score"] - 12.8) <= 0.1, f"FIN strain: {strain['strain_score']}"
        assert abs(recovery["recovery_score"] - 78.6) <= 0.1, f"FIN recovery: {recovery['recovery_score']}"
        assert quadrant["quadrant"] == "Mild, recovered", f"FIN quadrant: {quadrant['quadrant']}"
        assert abs(recovery["icu_recovered_pct"] - 100.0) <= 0.5
        assert abs(recovery["ed_recovered_pct"] - 38.0) <= 0.5
        assert abs(recovery["wait_recovered_pct"] - 98.0) <= 0.5

    def test_rwa_scores(self, data):
        """Rwanda (RWA) scores."""
        strain, recovery, quadrant = self.get_country_scores(data, "RWA")
        assert abs(strain["strain_score"] - 100.0) <= 0.1, f"RWA strain: {strain['strain_score']}"
        assert abs(recovery["recovery_score"] - 59.5) <= 0.1, f"RWA recovery: {recovery['recovery_score']}"
        assert quadrant["quadrant"] == "Hit hard, lagging", f"RWA quadrant: {quadrant['quadrant']}"
        assert abs(recovery["icu_recovered_pct"] - 100.0) <= 0.5
        assert abs(recovery["ed_recovered_pct"] - 34.0) <= 0.5
        assert abs(recovery["wait_recovered_pct"] - 45.0) <= 0.5


class TestScoreConstraints:
    """General score constraints."""

    def test_all_scores_in_range(self, data):
        """All scores should be within 0-100."""
        for df_name in ["strain", "recovery", "efficiency"]:
            df = data["scores"][df_name]
            score_col = f"{df_name}_score"
            if df_name == "recovery":
                # Recovery can have None values
                valid = df[score_col].dropna()
                assert (valid >= 0).all() and (valid <= 100).all()
            else:
                assert (df[score_col] >= 0).all() and (df[score_col] <= 100).all()

    def test_no_nan_scores(self, data):
        """No NaN in strain or efficiency scores."""
        assert not data["scores"]["strain"]["strain_score"].isna().any()
        assert not data["scores"]["efficiency"]["efficiency_score"].isna().any()

    def test_quadrant_counts(self, data):
        """Each quadrant should have exactly 8 countries."""
        quad_counts = data["scores"]["quadrant"]["quadrant"].value_counts()
        for q in ["Hit hard, recovered", "Hit hard, lagging", "Mild, recovered", "Mild, lagging"]:
            assert quad_counts.get(q, 0) == 8, f"Quadrant {q}: {quad_counts.get(q, 0)}"

    def test_strain_recovery_medians(self, data):
        """Strain median 52.5, recovery median 59.7."""
        strain_median = data["scores"]["strain"]["strain_score"].median()
        recovery_median = data["scores"]["recovery"]["recovery_score"].median()
        assert abs(strain_median - 52.5) <= 0.1, f"Strain median: {strain_median}"
        assert abs(recovery_median - 59.7) <= 0.1, f"Recovery median: {recovery_median}"

    def test_recovery_shares_in_bounds(self, data):
        """Recovered shares should be in [0, 1]."""
        for col in ["icu_recovered_pct", "ed_recovered_pct", "wait_recovered_pct"]:
            valid = data["scores"]["recovery"][col].dropna() / 100
            assert (valid >= 0).all() and (valid <= 1).all()

    def test_efficiency_r2_range(self, data):
        """Efficiency R-squared should be around 0.14."""
        r2 = data["scores"]["efficiency_model"]["r2"]
        assert 0.10 <= r2 <= 0.20, f"Efficiency R2: {r2}"

    def test_efficiency_coefficients(self, data):
        """Efficiency coefficients should match expected values."""
        coeffs = data["scores"]["efficiency_model"]["coefficients"]
        assert abs(coeffs["const"] - (-0.127)) <= 0.01, f"const: {coeffs['const']}"
        assert abs(coeffs["ln_spend"] - (-0.068)) <= 0.01, f"ln_spend: {coeffs['ln_spend']}"
        assert abs(coeffs["ln_workforce"] - 0.313) <= 0.01, f"ln_workforce: {coeffs['ln_workforce']}"

    def test_readmission_bed_days_post_mean(self, data):
        """Post-Pandemic mean of readmission_bed_days_per_100 across countries ~92.4."""
        mean_val = data["scores"]["waste"]["readmission_bed_days_per_100_post"].mean()
        assert abs(mean_val - 92.4) <= 1.0, f"Readmission bed days post mean: {mean_val}"