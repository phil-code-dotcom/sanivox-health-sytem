"""
Configuration and constants for the Health System Resilience Navigator backend.
All constants from Section 6.1 of the specification are defined here.
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # LLM Provider settings
    llm_provider: Literal["anthropic", "openai_compatible", "none"] = "none"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""
    llm_timeout_s: int = 20


# Global settings instance
settings = Settings()

# --- Constants from Section 6.1 ---

# Minimum shock thresholds
ICU_MIN_SHOCK_PP = 2.0          # Smallest ICU rise (pp) counted as a shock
ED_MIN_SHOCK_PP = 2.0           # Smallest ED 4-hour drop (pp) counted as a shock
WAIT_MIN_SHOCK_REL = 0.10       # Smallest relative rise in elective wait (10%)

# Similarity band for "moved by a similar amount"
SIMILAR_BAND_PP = 15.0          # Within ±15 pp of median relative change

# Respiratory illness return tolerance
RESP_RETURN_TOL = 0.05          # Returned when within 5% above Pre-Pandemic mean

# ICU pressure threshold (assumption, not from data)
ICU_PRESSURE_THRESHOLD = 85.0   # ICU occupancy above this is flagged as high pressure

# Correlation strength thresholds
WEAK_CORR_ABS = 0.30            # |r| below this is "weak or none"

# Data file paths
DATA_DIR = Path(__file__).parent.parent / "data"
COUNTRY_CSV = DATA_DIR / "country.csv"
DATE_CSV = DATA_DIR / "date.csv"
HEALTH_SYSTEM_CSV = DATA_DIR / "health_system.csv"
PERFORMANCE_CSV = DATA_DIR / "fact_health_performance.csv"
WORKFORCE_CSV = DATA_DIR / "workforce.csv"

# Expected row counts for validation
EXPECTED_ROWS = {
    "country": 32,
    "date": 28,
    "health_system": 212,
    "performance": 5936,
    "workforce": 1484,
}

# Pandemic phases in order
PANDEMIC_PHASES = [
    "Pre-Pandemic",
    "Acute Pandemic",
    "Recovery",
    "Post-Pandemic",
]

# Footer text for all API responses
SYNTHETIC_FOOTER = "Synthetic data: simulated for a training challenge; not real-world evidence."

# API metadata
API_VERSION = "1.0"
PROJECT_NAME = "Health System Resilience Navigator"