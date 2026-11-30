"""
Tests for data loading and validation.
"""
import pandas as pd
import pytest
from app.data import load_and_validate, DataValidationError
from app.config import EXPECTED_ROWS, PANDEMIC_PHASES


def test_row_counts():
    """Test that all CSV files have expected row counts."""
    country, date, health_system, performance, workforce = load_and_validate()

    assert len(country) == EXPECTED_ROWS["country"]
    assert len(date) == EXPECTED_ROWS["date"]
    assert len(health_system) == EXPECTED_ROWS["health_system"]
    assert len(performance) == EXPECTED_ROWS["performance"]
    assert len(workforce) == EXPECTED_ROWS["workforce"]


def test_no_nulls():
    """Test that no table has null values."""
    country, date, health_system, performance, workforce = load_and_validate()

    for name, df in [
        ("country", country),
        ("date", date),
        ("health_system", health_system),
        ("performance", performance),
        ("workforce", workforce),
    ]:
        assert not df.isnull().any().any(), f"Null values found in {name}"


def test_keys_unique():
    """Test that all primary keys are unique."""
    country, date, health_system, performance, workforce = load_and_validate()

    assert country["country_id"].is_unique
    assert date["date_id"].is_unique
    assert health_system["system_id"].is_unique
    assert performance.set_index(["system_id", "date_id"]).index.is_unique
    assert workforce.set_index(["system_id", "survey_year"]).index.is_unique


def test_foreign_keys_resolve():
    """Test that all foreign keys resolve."""
    country, date, health_system, performance, workforce = load_and_validate()

    # performance -> health_system
    missing = set(performance["system_id"]) - set(health_system["system_id"])
    assert not missing, f"performance.system_id missing in health_system: {missing}"

    # performance -> country
    missing = set(performance["country_id"]) - set(country["country_id"])
    assert not missing, f"performance.country_id missing in country: {missing}"

    # performance -> date
    missing = set(performance["date_id"]) - set(date["date_id"])
    assert not missing, f"performance.date_id missing in date: {missing}"

    # workforce -> health_system
    missing = set(workforce["system_id"]) - set(health_system["system_id"])
    assert not missing, f"workforce.system_id missing in health_system: {missing}"

    # workforce -> country
    missing = set(workforce["country_id"]) - set(country["country_id"])
    assert not missing, f"workforce.country_id missing in country: {missing}"

    # workforce -> date
    missing = set(workforce["date_id"]) - set(date["date_id"])
    assert not missing, f"workforce.date_id missing in date: {missing}"

    # health_system -> country
    missing = set(health_system["country_id"]) - set(country["country_id"])
    assert not missing, f"health_system.country_id missing in country: {missing}"


def test_fact_country_id_matches_region():
    """Test that performance and workforce country_id matches region's country_id."""
    country, date, health_system, performance, workforce = load_and_validate()

    perf_merged = performance.merge(
        health_system[["system_id", "country_id"]], on="system_id", suffixes=("", "_hs")
    )
    mismatched = perf_merged[perf_merged["country_id"] != perf_merged["country_id_hs"]]
    assert len(mismatched) == 0, "performance.country_id mismatches health_system.country_id"

    wf_merged = workforce.merge(
        health_system[["system_id", "country_id"]], on="system_id", suffixes=("", "_hs")
    )
    mismatched = wf_merged[wf_merged["country_id"] != wf_merged["country_id_hs"]]
    assert len(mismatched) == 0, "workforce.country_id mismatches health_system.country_id"


def test_pandemic_phases():
    """Test that date.pandemic_phase contains exactly the four expected phases."""
    country, date, health_system, performance, workforce = load_and_validate()

    actual = set(date["pandemic_phase"].unique())
    expected = set(PANDEMIC_PHASES)
    assert actual == expected, f"Phases mismatch: {actual} != {expected}"


def test_bom_handling():
    """Test that BOM is handled correctly (first column is country_id, not \\ufeffcountry_id)."""
    country, date, health_system, performance, workforce = load_and_validate()

    # First column should be country_id without BOM
    assert country.columns[0] == "country_id"
    assert date.columns[0] == "date_id"
    assert health_system.columns[0] == "system_id"
    assert performance.columns[0] == "perf_id"
    assert workforce.columns[0] == "workforce_id"