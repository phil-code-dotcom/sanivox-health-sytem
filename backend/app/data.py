"""
Data loading and validation module.
Loads all five CSVs, validates them, and returns typed DataFrames.
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Tuple
from .config import (
    COUNTRY_CSV, DATE_CSV, HEALTH_SYSTEM_CSV, PERFORMANCE_CSV, WORKFORCE_CSV,
    EXPECTED_ROWS, PANDEMIC_PHASES
)


class DataValidationError(Exception):
    """Raised when data validation fails."""
    pass


def load_csv(path: Path) -> pd.DataFrame:
    """Load CSV with UTF-8-SIG encoding to handle BOM."""
    return pd.read_csv(path, encoding="utf-8-sig")


def validate_dataframes(
    country: pd.DataFrame,
    date: pd.DataFrame,
    health_system: pd.DataFrame,
    performance: pd.DataFrame,
    workforce: pd.DataFrame,
) -> None:
    """
    Run all six validation checks from Section 4.
    Raises DataValidationError with a clear message if any check fails.
    """
    # 1. Row counts
    actual_rows = {
        "country": len(country),
        "date": len(date),
        "health_system": len(health_system),
        "performance": len(performance),
        "workforce": len(workforce),
    }
    for name, expected in EXPECTED_ROWS.items():
        if actual_rows[name] != expected:
            raise DataValidationError(
                f"Row count mismatch for {name}: expected {expected}, got {actual_rows[name]}"
            )

    # 2. No nulls in any column
    for name, df in [
        ("country", country),
        ("date", date),
        ("health_system", health_system),
        ("performance", performance),
        ("workforce", workforce),
    ]:
        null_cols = df.columns[df.isnull().any()].tolist()
        if null_cols:
            raise DataValidationError(f"Null values found in {name}: {null_cols}")

    # 3. Keys unique
    if not country["country_id"].is_unique:
        raise DataValidationError("country.country_id has duplicate values")
    if not date["date_id"].is_unique:
        raise DataValidationError("date.date_id has duplicate values")
    if not health_system["system_id"].is_unique:
        raise DataValidationError("health_system.system_id has duplicate values")
    if not performance.set_index(["system_id", "date_id"]).index.is_unique:
        raise DataValidationError("performance (system_id, date_id) has duplicate values")
    if not workforce.set_index(["system_id", "survey_year"]).index.is_unique:
        raise DataValidationError("workforce (system_id, survey_year) has duplicate values")

    # 4. Foreign keys resolve
    # performance.system_id -> health_system.system_id
    missing_sys = set(performance["system_id"]) - set(health_system["system_id"])
    if missing_sys:
        raise DataValidationError(f"performance.system_id references missing health_system: {missing_sys}")

    # performance.country_id -> country.country_id
    missing_ctry = set(performance["country_id"]) - set(country["country_id"])
    if missing_ctry:
        raise DataValidationError(f"performance.country_id references missing country: {missing_ctry}")

    # performance.date_id -> date.date_id
    missing_date = set(performance["date_id"]) - set(date["date_id"])
    if missing_date:
        raise DataValidationError(f"performance.date_id references missing date: {missing_date}")

    # workforce.system_id -> health_system.system_id
    missing_sys_w = set(workforce["system_id"]) - set(health_system["system_id"])
    if missing_sys_w:
        raise DataValidationError(f"workforce.system_id references missing health_system: {missing_sys_w}")

    # workforce.country_id -> country.country_id
    missing_ctry_w = set(workforce["country_id"]) - set(country["country_id"])
    if missing_ctry_w:
        raise DataValidationError(f"workforce.country_id references missing country: {missing_ctry_w}")

    # workforce.date_id -> date.date_id
    missing_date_w = set(workforce["date_id"]) - set(date["date_id"])
    if missing_date_w:
        raise DataValidationError(f"workforce.date_id references missing date: {missing_date_w}")

    # health_system.country_id -> country.country_id
    missing_ctry_hs = set(health_system["country_id"]) - set(country["country_id"])
    if missing_ctry_hs:
        raise DataValidationError(f"health_system.country_id references missing country: {missing_ctry_hs}")

    # 5. For every fact row, country_id equals the region's country_id
    perf_merged = performance.merge(health_system[["system_id", "country_id"]], on="system_id", suffixes=("", "_hs"))
    mismatched = perf_merged[perf_merged["country_id"] != perf_merged["country_id_hs"]]
    if len(mismatched) > 0:
        raise DataValidationError(
            f"performance.country_id mismatches health_system.country_id for {len(mismatched)} rows"
        )

    workforce_merged = workforce.merge(health_system[["system_id", "country_id"]], on="system_id", suffixes=("", "_hs"))
    mismatched_w = workforce_merged[workforce_merged["country_id"] != workforce_merged["country_id_hs"]]
    if len(mismatched_w) > 0:
        raise DataValidationError(
            f"workforce.country_id mismatches health_system.country_id for {len(mismatched_w)} rows"
        )

    # 6. date.pandemic_phase contains exactly the four phase names
    actual_phases = set(date["pandemic_phase"].unique())
    expected_phases = set(PANDEMIC_PHASES)
    if actual_phases != expected_phases:
        raise DataValidationError(
            f"pandemic_phase values mismatch. Expected: {expected_phases}, Got: {actual_phases}"
        )


def load_and_validate() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Load all five CSVs and validate them.
    Returns tuple of (country, date, health_system, performance, workforce) DataFrames.
    """
    country = load_csv(COUNTRY_CSV)
    date = load_csv(DATE_CSV)
    health_system = load_csv(HEALTH_SYSTEM_CSV)
    performance = load_csv(PERFORMANCE_CSV)
    workforce = load_csv(WORKFORCE_CSV)

    validate_dataframes(country, date, health_system, performance, workforce)

    return country, date, health_system, performance, workforce


class DataStore:
    """Immutable in-memory store for all loaded and computed data."""

    def __init__(
        self,
        country: pd.DataFrame,
        date: pd.DataFrame,
        health_system: pd.DataFrame,
        performance: pd.DataFrame,
        workforce: pd.DataFrame,
    ):
        self._country = country
        self._date = date
        self._health_system = health_system
        self._performance = performance
        self._workforce = workforce

    @property
    def country(self) -> pd.DataFrame:
        return self._country

    @property
    def date(self) -> pd.DataFrame:
        return self._date

    @property
    def health_system(self) -> pd.DataFrame:
        return self._health_system

    @property
    def performance(self) -> pd.DataFrame:
        return self._performance

    @property
    def workforce(self) -> pd.DataFrame:
        return self._workforce


def create_store() -> DataStore:
    """Load, validate, and create the data store."""
    country, date, health_system, performance, workforce = load_and_validate()
    return DataStore(country, date, health_system, performance, workforce)