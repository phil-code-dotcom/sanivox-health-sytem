"""
Scoring module implementing Section 6 methods.
Computes strain, recovery, efficiency scores, waste proxies, and driver correlations.
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from .config import (
    ICU_MIN_SHOCK_PP, ED_MIN_SHOCK_PP, WAIT_MIN_SHOCK_REL,
    SIMILAR_BAND_PP, RESP_RETURN_TOL, ICU_PRESSURE_THRESHOLD,
    WEAK_CORR_ABS, PANDEMIC_PHASES
)
from .aggregate import PERFORMANCE_METRICS, HIGHER_IS_WORSE


def compute_strain_score(country_phase: pd.DataFrame) -> pd.DataFrame:
    """
    Section 6.2: Capacity strain score (0-100, higher = more strain).
    Uses ICU occupancy, ED 4-hour, elective wait.
    """
    # Get Pre-Pandemic baseline (B) and Peak (K = worse of Acute/Recovery)
    pre = country_phase[country_phase["pandemic_phase"] == "Pre-Pandemic"].set_index("country_id")
    acute = country_phase[country_phase["pandemic_phase"] == "Acute Pandemic"].set_index("country_id")
    recovery = country_phase[country_phase["pandemic_phase"] == "Recovery"].set_index("country_id")

    countries = country_phase["country_id"].unique()

    shocks = []
    for c in countries:
        if c not in pre.index:
            continue

        # ICU: higher is worse, peak = max(Acute, Recovery)
        icu_b = pre.loc[c, "icu_occupancy_pct"]
        icu_k = max(acute.loc[c, "icu_occupancy_pct"], recovery.loc[c, "icu_occupancy_pct"])
        icu_shock = icu_k - icu_b if icu_k - icu_b >= ICU_MIN_SHOCK_PP else 0.0

        # ED: lower is worse, peak = min(Acute, Recovery) (worst performance)
        ed_b = pre.loc[c, "ed_4hr_pct"]
        ed_k = min(acute.loc[c, "ed_4hr_pct"], recovery.loc[c, "ed_4hr_pct"])
        ed_shock = ed_b - ed_k if ed_b - ed_k >= ED_MIN_SHOCK_PP else 0.0

        # Wait: higher is worse, relative change
        wait_b = pre.loc[c, "elective_wait_weeks"]
        wait_k = max(acute.loc[c, "elective_wait_weeks"], recovery.loc[c, "elective_wait_weeks"])
        wait_shock_rel = (wait_k - wait_b) / wait_b if wait_b > 0 else 0.0
        wait_shock = wait_shock_rel if wait_shock_rel >= WAIT_MIN_SHOCK_REL else 0.0

        shocks.append({
            "country_id": c,
            "icu_shock": icu_shock,
            "ed_shock": ed_shock,
            "wait_shock": wait_shock,
        })

    shocks_df = pd.DataFrame(shocks)

    # Z-score each shock across 32 countries (population std, ddof=0)
    for col in ["icu_shock", "ed_shock", "wait_shock"]:
        mean_val = shocks_df[col].mean()
        std_val = shocks_df[col].std(ddof=0)
        if std_val > 0:
            shocks_df[f"{col}_z"] = (shocks_df[col] - mean_val) / std_val
        else:
            shocks_df[f"{col}_z"] = 0.0

    # Shock index = mean of three z-scores
    shocks_df["shock_index"] = shocks_df[["icu_shock_z", "ed_shock_z", "wait_shock_z"]].mean(axis=1)

    # Min-max scale to 0-100
    min_si = shocks_df["shock_index"].min()
    max_si = shocks_df["shock_index"].max()
    if max_si > min_si:
        shocks_df["strain_score"] = 100 * (shocks_df["shock_index"] - min_si) / (max_si - min_si)
    else:
        shocks_df["strain_score"] = 0.0

    return shocks_df[["country_id", "strain_score", "icu_shock", "ed_shock", "wait_shock",
                      "icu_shock_z", "ed_shock_z", "wait_shock_z", "shock_index"]]


def compute_recovery_score(
    country_phase: pd.DataFrame,
    shocks_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Section 6.3: Recovery score (0-100, higher = more recovered).
    For each metric where shock meets minimum, compute recovered share.
    """
    pre = country_phase[country_phase["pandemic_phase"] == "Pre-Pandemic"].set_index("country_id")
    post = country_phase[country_phase["pandemic_phase"] == "Post-Pandemic"].set_index("country_id")

    countries = country_phase["country_id"].unique()

    results = []
    for c in countries:
        if c not in pre.index or c not in post.index:
            continue

        # ICU
        icu_b = pre.loc[c, "icu_occupancy_pct"]
        icu_p = post.loc[c, "icu_occupancy_pct"]
        icu_shock = shocks_df.loc[shocks_df["country_id"] == c, "icu_shock"].values[0]
        if icu_shock > 0:
            icu_resid = icu_p - icu_b  # positive = worse than baseline
            icu_recovered = 1 - (icu_resid / icu_shock)
            icu_recovered = np.clip(icu_recovered, 0, 1)
        else:
            icu_recovered = None

        # ED
        ed_b = pre.loc[c, "ed_4hr_pct"]
        ed_p = post.loc[c, "ed_4hr_pct"]
        ed_shock = shocks_df.loc[shocks_df["country_id"] == c, "ed_shock"].values[0]
        if ed_shock > 0:
            ed_resid = ed_b - ed_p  # positive = worse than baseline (lower ED)
            ed_recovered = 1 - (ed_resid / ed_shock)
            ed_recovered = np.clip(ed_recovered, 0, 1)
        else:
            ed_recovered = None

        # Wait
        wait_b = pre.loc[c, "elective_wait_weeks"]
        wait_p = post.loc[c, "elective_wait_weeks"]
        wait_shock = shocks_df.loc[shocks_df["country_id"] == c, "wait_shock"].values[0]
        if wait_shock > 0:
            wait_resid = (wait_p - wait_b) / wait_b if wait_b > 0 else 0
            wait_recovered = 1 - (wait_resid / wait_shock)
            wait_recovered = np.clip(wait_recovered, 0, 1)
        else:
            wait_recovered = None

        # Recovery score = mean of available metric shares * 100
        available = [v for v in [icu_recovered, ed_recovered, wait_recovered] if v is not None]
        if available:
            recovery_score = 100 * np.mean(available)
        else:
            recovery_score = None  # "No material shock"

        results.append({
            "country_id": c,
            "recovery_score": recovery_score,
            "icu_recovered_pct": icu_recovered * 100 if icu_recovered is not None else None,
            "ed_recovered_pct": ed_recovered * 100 if ed_recovered is not None else None,
            "wait_recovered_pct": wait_recovered * 100 if wait_recovered is not None else None,
        })

    return pd.DataFrame(results)


def compute_quadrant(
    strain_df: pd.DataFrame,
    recovery_df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Section 6.4: Quadrant classification.
    Compare to medians across countries.
    """
    merged = strain_df[["country_id", "strain_score"]].merge(
        recovery_df[["country_id", "recovery_score"]], on="country_id"
    )

    strain_median = merged["strain_score"].median()
    recovery_median = merged["recovery_score"].median()

    def classify(row):
        strain_label = "Hit hard" if row["strain_score"] >= strain_median else "Mild"
        if row["recovery_score"] is None:
            recovery_label = "No material shock"
        else:
            recovery_label = "recovered" if row["recovery_score"] >= recovery_median else "lagging"
        return f"{strain_label}, {recovery_label}"

    merged["quadrant"] = merged.apply(classify, axis=1)
    merged["strain_median"] = strain_median
    merged["recovery_median"] = recovery_median

    return merged[["country_id", "quadrant", "strain_median", "recovery_median"]]


def compute_efficiency_score(
    country_phase: pd.DataFrame,
    country_year_wf: pd.DataFrame,
    country: pd.DataFrame,
) -> Tuple[pd.DataFrame, Dict]:
    """
    Section 6.5: Resource efficiency score (0-100, higher = more efficient).
    Regress outcome composite on ln(spend) and ln(workforce).
    """
    # Post-Pandemic country-phase values for outcome metrics
    post = country_phase[country_phase["pandemic_phase"] == "Post-Pandemic"].set_index("country_id")

    # Outcome composite: mean of 5 z-scores
    # +z(ed_4hr_pct), -z(readmission_30d_pct), -z(avg_length_of_stay_days),
    # -z(elective_wait_weeks), -z(excess_mortality_per_100k)
    outcome_metrics = {
        "ed_4hr_pct": 1,           # higher is better
        "readmission_30d_pct": -1, # lower is better
        "avg_length_of_stay_days": -1,
        "elective_wait_weeks": -1,
        "excess_mortality_per_100k": -1,
    }

    countries = post.index.tolist()
    outcome_data = []
    for c in countries:
        z_scores = []
        for metric, sign in outcome_metrics.items():
            vals = post[metric].values
            mean_val = np.mean(vals)
            std_val = np.std(vals, ddof=0)
            if std_val > 0:
                z = sign * (post.loc[c, metric] - mean_val) / std_val
            else:
                z = 0.0
            z_scores.append(z)
        outcome_composite = np.mean(z_scores)
        outcome_data.append({"country_id": c, "outcome_composite": outcome_composite})

    outcome_df = pd.DataFrame(outcome_data)

    # Predictors: ln(spend) Post-Pandemic mean, ln(doctors+nurses) mean of 2023-2024
    spend_post = post["health_spend_per_capita_usd"].rename("spend")

    # Workforce: 2023 and 2024 country-year means
    wf_recent = country_year_wf[country_year_wf["survey_year"].isin([2023, 2024])]
    wf_density = wf_recent.groupby("country_id").apply(
        lambda x: np.mean(x["doctors_per_1000"] + x["nurses_per_1000"]),
        include_groups=False
    ).rename("workforce_density")

    predictors = pd.DataFrame({
        "ln_spend": np.log(spend_post),
        "ln_workforce": np.log(wf_density),
    }).dropna()

    # Merge with outcome
    model_data = outcome_df.set_index("country_id").join(predictors, how="inner")

    # OLS with intercept
    X = np.column_stack([
        np.ones(len(model_data)),
        model_data["ln_spend"].values,
        model_data["ln_workforce"].values,
    ])
    y = model_data["outcome_composite"].values

    coeffs, residuals, rank, s = np.linalg.lstsq(X, y, rcond=None)
    y_pred = X @ coeffs
    residuals = y - y_pred

    # R-squared
    ss_res = np.sum(residuals**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0.0

    # Efficiency score = min-max scale of residual
    min_res = residuals.min()
    max_res = residuals.max()
    if max_res > min_res:
        efficiency = 100 * (residuals - min_res) / (max_res - min_res)
    else:
        efficiency = np.zeros_like(residuals)

    efficiency_df = pd.DataFrame({
        "country_id": model_data.index,
        "efficiency_score": efficiency,
    })

    # Coefficients dict
    coeff_dict = {
        "const": float(coeffs[0]),
        "ln_spend": float(coeffs[1]),
        "ln_workforce": float(coeffs[2]),
    }

    model_info = {
        "r2": float(r2),
        "n": len(model_data),
        "coefficients": coeff_dict,
    }

    return efficiency_df, model_info


def compute_waste_proxies(
    country_phase: pd.DataFrame,
) -> pd.DataFrame:
    """
    Section 6.6: Waste and environmental proxies.
    """
    pre = country_phase[country_phase["pandemic_phase"] == "Pre-Pandemic"].set_index("country_id")
    post = country_phase[country_phase["pandemic_phase"] == "Post-Pandemic"].set_index("country_id")

    countries = country_phase["country_id"].unique()

    results = []
    for c in countries:
        if c not in pre.index or c not in post.index:
            continue

        # readmission_bed_days_per_100 = readmission_30d_pct * avg_length_of_stay_days
        readm_pre = pre.loc[c, "readmission_30d_pct"] * pre.loc[c, "avg_length_of_stay_days"]
        readm_post = post.loc[c, "readmission_30d_pct"] * post.loc[c, "avg_length_of_stay_days"]

        # los_change_days = Post-Pandemic minus Pre-Pandemic avg length of stay
        los_change = post.loc[c, "avg_length_of_stay_days"] - pre.loc[c, "avg_length_of_stay_days"]

        # icu_high_pressure_share = share of Post-Pandemic quarters with ICU > threshold
        # Need country-quarter data for this, not just phase means
        # This will be computed separately with country_quarter data
        results.append({
            "country_id": c,
            "readmission_bed_days_per_100_pre": readm_pre,
            "readmission_bed_days_per_100_post": readm_post,
            "los_change_days": los_change,
            "spend_per_capita_usd_post": post.loc[c, "health_spend_per_capita_usd"],
        })

    return pd.DataFrame(results)


def compute_icu_high_pressure_share(
    country_quarter: pd.DataFrame,
) -> pd.DataFrame:
    """
    Compute share of Post-Pandemic quarters with ICU occupancy > ICU_PRESSURE_THRESHOLD.
    """
    post_quarters = country_quarter[country_quarter["pandemic_phase"] == "Post-Pandemic"]
    high_pressure = post_quarters.groupby("country_id")["icu_occupancy_pct"].apply(
        lambda x: (x > ICU_PRESSURE_THRESHOLD).mean()
    ).rename("icu_high_pressure_share").reset_index()
    return high_pressure


def compute_driver_correlations(
    country_phase: pd.DataFrame,
    country_year_wf: pd.DataFrame,
    country: pd.DataFrame,
) -> Tuple[List[Dict], List[Dict]]:
    """
    Section 6.7: Driver analysis correlations at country level (Post-Pandemic).
    Returns (pairs_list, countries_list).
    """
    # Build one row per country from Post-Pandemic data
    post = country_phase[country_phase["pandemic_phase"] == "Post-Pandemic"].set_index("country_id")

    # Workforce: 2023-2024 means
    wf_recent = country_year_wf[country_year_wf["survey_year"].isin([2023, 2024])]
    wf_agg = wf_recent.groupby("country_id").agg({
        "doctors_per_1000": "mean",
        "nurses_per_1000": "mean",
        "vacancy_rate_pct": "mean",
        "burnout_index": "mean",
    }).rename(columns={
        "doctors_per_1000": "doctors",
        "nurses_per_1000": "nurses",
    })

    wf_agg["workforce_density"] = wf_agg["doctors"] + wf_agg["nurses"]

    # Build country-level dataframe
    driver_data = pd.DataFrame({
        "spend": post["health_spend_per_capita_usd"],
        "workforce_density": wf_agg["workforce_density"],
        "vacancy": wf_agg["vacancy_rate_pct"],
        "burnout": wf_agg["burnout_index"],
        "elective_wait": post["elective_wait_weeks"],
        "length_of_stay": post["avg_length_of_stay_days"],
        "readmission": post["readmission_30d_pct"],
        "ed_4hr": post["ed_4hr_pct"],
    }).dropna()

    # Compute correlation matrix
    corr_matrix = driver_data.corr(method="pearson")
    n = len(driver_data)

    # Build pairs list (upper triangle only)
    pairs = []
    cols = driver_data.columns.tolist()
    for i, x in enumerate(cols):
        for y in cols[i+1:]:
            r = corr_matrix.loc[x, y]
            abs_r = abs(r)
            if abs_r < WEAK_CORR_ABS:
                strength = "weak or none"
            elif abs_r < 0.6:
                strength = "moderate"
            else:
                strength = "strong"
            direction = "positive" if r > 0 else "negative"
            pairs.append({
                "x": x,
                "y": y,
                "r": round(float(r), 3),
                "n": n,
                "strength": strength,
                "direction": direction,
            })

    # Per-country values for scatter plots
    countries_list = []
    for c in driver_data.index:
        c_info = country[country["country_id"] == c].iloc[0]
        countries_list.append({
            "iso3": c_info["iso3"],
            "name": c_info["country_name"],
            "spend": round(float(driver_data.loc[c, "spend"]), 1),
            "workforce_density": round(float(driver_data.loc[c, "workforce_density"]), 2),
            "vacancy": round(float(driver_data.loc[c, "vacancy"]), 1),
            "burnout": round(float(driver_data.loc[c, "burnout"]), 1),
            "elective_wait": round(float(driver_data.loc[c, "elective_wait"]), 1),
            "length_of_stay": round(float(driver_data.loc[c, "length_of_stay"]), 1),
            "readmission": round(float(driver_data.loc[c, "readmission"]), 1),
            "ed_4hr": round(float(driver_data.loc[c, "ed_4hr"]), 1),
        })

    caveat = (
        "Correlation across 32 synthetic countries does not show cause. "
        "Correlations at region level (e.g., vacancy vs burnout) can differ from country level."
    )

    return pairs, countries_list, caveat


def compute_all_scores(
    country: pd.DataFrame,
    country_quarter: pd.DataFrame,
    country_phase: pd.DataFrame,
    country_year_wf: pd.DataFrame,
) -> Dict:
    """
    Compute all scores and return as a dictionary of DataFrames and metadata.
    """
    # Strain score
    strain_df = compute_strain_score(country_phase)

    # Recovery score
    recovery_df = compute_recovery_score(country_phase, strain_df)

    # Quadrant
    quadrant_df = compute_quadrant(strain_df, recovery_df)

    # Efficiency score
    efficiency_df, efficiency_model = compute_efficiency_score(country_phase, country_year_wf, country)

    # Waste proxies
    waste_df = compute_waste_proxies(country_phase)
    icu_pressure_df = compute_icu_high_pressure_share(country_quarter)
    waste_df = waste_df.merge(icu_pressure_df, on="country_id", how="left")

    # Driver correlations
    driver_pairs, driver_countries, driver_caveat = compute_driver_correlations(
        country_phase, country_year_wf, country
    )

    return {
        "strain": strain_df,
        "recovery": recovery_df,
        "quadrant": quadrant_df,
        "efficiency": efficiency_df,
        "efficiency_model": efficiency_model,
        "waste": waste_df,
        "driver_pairs": driver_pairs,
        "driver_countries": driver_countries,
        "driver_caveat": driver_caveat,
    }