"""
Briefing module - coordinates facts, LLM, and template for generating country briefings.
"""
import json
import time
from datetime import datetime, UTC
from typing import Dict, Any, Optional
from .facts import build_facts
from .prompts import SYSTEM_PROMPT, build_user_prompt
from . import llm
from .template import generate_template_briefing
from ..config import settings

# In-memory cache: {iso3: {"briefing": BriefingResponse, "timestamp": float}}
_briefing_cache: Dict[str, Dict[str, Any]] = {}
# Rate limiting: one live call per country per minute
_briefing_rate_limit: Dict[str, float] = {}


def clear_briefing_cache(iso3: Optional[str] = None) -> int:
    """Clear briefing cache. If iso3 provided, clear only that country. Returns count cleared."""
    global _briefing_cache
    if iso3:
        if iso3 in _briefing_cache:
            del _briefing_cache[iso3]
            return 1
        return 0
    count = len(_briefing_cache)
    _briefing_cache.clear()
    return count


async def generate_country_briefing(
    iso3: str,
    country: Any,
    country_phase: Any,
    country_quarter: Any,
    country_year_wf: Any,
    strain_df: Any,
    recovery_df: Any,
    quadrant_df: Any,
    efficiency_df: Any,
    efficiency_model: Dict,
    waste_df: Any,
    driver_pairs: list,
    driver_caveat: str,
    refresh: bool = False,
) -> Dict[str, Any]:
    """
    Generate a country briefing, using cache unless refresh=True.
    Returns dict matching BriefingResponse schema.
    """
    now = time.time()

    # Check cache
    if not refresh and iso3 in _briefing_cache:
        cached = _briefing_cache[iso3]
        # Cache for 5 minutes
        if now - cached["timestamp"] < 300:
            return cached["briefing"]

    # Rate limiting for live LLM calls
    can_call_llm = True
    if iso3 in _briefing_rate_limit:
        if now - _briefing_rate_limit[iso3] < 60:
            can_call_llm = False

    # Build facts
    facts = build_facts(
        iso3, country, country_phase, country_quarter, country_year_wf,
        strain_df, recovery_df, quadrant_df, efficiency_df, efficiency_model,
        waste_df, driver_pairs, driver_caveat
    )

    # Build prompts
    user_prompt = build_user_prompt(facts["country_name"], facts)

    # Try LLM if enabled and rate limit allows
    source = "template"
    model = None
    text = None

    if settings.llm_provider != "none" and can_call_llm:
        try:
            text, source, model = await llm.generate_briefing(SYSTEM_PROMPT, user_prompt)
            _briefing_rate_limit[iso3] = now
        except llm.LLMError:
            # Fall back to template
            pass

    # Use template if LLM failed or not enabled
    if text is None:
        text = generate_template_briefing(facts)
        source = "template"
        model = None

    # Build response
    response = {
        "iso3": iso3,
        "text": text,
        "source": source,
        "model": model,
        "facts": facts,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
    }

    # Cache it
    _briefing_cache[iso3] = {"briefing": response, "timestamp": now}

    return response