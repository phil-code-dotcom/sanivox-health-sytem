"""
Deterministic template fallback briefing.
Used when LLM is unavailable or fails.
"""
from typing import Dict, Any


def generate_template_briefing(facts: Dict[str, Any]) -> str:
    """
    Generate a briefing using deterministic rules from the facts dictionary.
    Follows the four headings: Situation, What the data shows, Recommendation, Caveats.
    """
    name = facts["country_name"]
    quadrant = facts["quadrant"]
    strain = facts["strain_score"]
    recovery = facts["recovery_score"]
    efficiency = facts["efficiency_score"]

    # ICU values
    icu = next((m for m in facts["phase_table"] if m["metric"] == "icu_occupancy_pct"), {})
    icu_pre = icu.get("pre", 0)
    icu_peak = icu.get("peak", 0)
    icu_post = icu.get("post", 0)

    # Elective wait values
    wait = next((m for m in facts["phase_table"] if m["metric"] == "elective_wait_weeks"), {})
    wait_pre = wait.get("pre", 0)
    wait_peak = wait.get("peak", 0)
    wait_post = wait.get("post", 0)

    # Workforce
    wf = facts["workforce"]
    burnout_2022 = wf.get("burnout_2022")
    burnout_2024 = wf.get("burnout_2024")
    vacancy_2022 = wf.get("vacancy_2022")
    vacancy_2024 = wf.get("vacancy_2024")
    peak_burnout_year = wf.get("peak_burnout_year")
    peak_burnout = wf.get("peak_burnout_value")

    # Recovery by metric
    rec = facts["recovery_by_metric"]
    icu_rec = rec.get("icu")
    ed_rec = rec.get("ed")
    wait_rec = rec.get("wait")

    # Waste proxies
    waste = facts["waste_proxies"]
    icu_pressure_share = waste.get("icu_high_pressure_share", 0)

    # Spend vs peer
    spend = facts["spend_vs_peer"]
    spend_gap = spend.get("gap", 0)

    # Recommendation rules
    rec_parts = []

    # Rule 1: Elective wait recovery below 50%
    if wait_rec is not None and wait_rec < 50:
        rec_parts.append("prioritise elective backlog reduction")

    # Rule 2: ICU high-pressure share above 0.25
    if icu_pressure_share > 0.25:
        rec_parts.append("review surge capacity for ICU")

    # Rule 3: Vacancy above peer median (approximate using spend gap as proxy for peer comparison)
    # Since we don't have peer vacancy directly, use vacancy_2024 > 10 as heuristic
    if vacancy_2024 is not None and vacancy_2024 > 10:
        rec_parts.append("address clinical staffing gaps")

    # Rule 4: Burnout still high
    if burnout_2024 is not None and burnout_2024 > 65:
        rec_parts.append("invest in staff wellbeing and retention")

    # Rule 5: Efficiency score low (below 30)
    if efficiency < 30:
        rec_parts.append("review resource allocation efficiency")

    if not rec_parts:
        rec_parts.append("maintain current improvement trajectory")

    recommendation = "; ".join(rec_parts) + "."

    # Build briefing
    lines = [
        f"Situation: {name} is classed {quadrant}: strain {strain:.1f} and recovery {recovery:.1f} on a 0 to 100 scale across 32 countries.",
        f"What the data shows: ICU occupancy {icu_pre:.1f}% before the pandemic, {icu_peak:.1f}% at peak, {icu_post:.1f}% after; "
        f"elective waits {wait_pre:.1f} weeks, {wait_peak:.1f}, {wait_post:.1f}. "
        f"ICU recovery {icu_rec:.0f}%, ED recovery {ed_rec:.0f}%, wait recovery {wait_rec:.0f}%. "
        f"Burnout peaked at {peak_burnout:.1f} in {peak_burnout_year}; vacancy {vacancy_2022:.1f}% (2022) to {vacancy_2024:.1f}% (2024). "
        f"Efficiency score {efficiency:.1f} (R² {facts['efficiency']['r2']:.2f}). "
        f"Waste proxies: readmission bed-days/100 {waste['readmission_bed_days_per_100_pre']:.1f}→{waste['readmission_bed_days_per_100_post']:.1f}, "
        f"LOS change {waste['los_change_days']:+.1f} days, ICU high-pressure share {icu_pressure_share:.0%}.",
        f"Recommendation: {recommendation}",
        "Caveats: synthetic data; scores are relative; waste measures are proxies; correlation is not causation.",
    ]

    return " ".join(lines)