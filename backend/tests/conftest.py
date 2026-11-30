"""Keep tests isolated from any provider credentials in the local environment."""
import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def disable_external_llm_provider(monkeypatch):
    monkeypatch.setattr(settings, "llm_provider", "none")
