"""
LLM provider adapter with Anthropic and OpenAI-compatible implementations.
"""
import httpx
import logging
from typing import Literal, Optional
from pydantic import BaseModel
from ..config import settings

logger = logging.getLogger(__name__)


class LLMConfig(BaseModel):
    provider: Literal["anthropic", "openai_compatible", "none"]
    key: str
    model: str
    base_url: str
    timeout: int


class LLMError(Exception):
    """Raised when LLM call fails."""

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        retry_after: Optional[str] = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.retry_after = retry_after


def get_config() -> LLMConfig:
    """Build LLM config from settings."""
    return LLMConfig(
        provider=settings.llm_provider,
        key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        timeout=settings.llm_timeout_s,
    )


async def generate_anthropic(system: str, user: str, cfg: LLMConfig) -> str:
    """Call Anthropic Messages API."""
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": cfg.key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    body = {
        "model": cfg.model,
        "max_tokens": 500,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }

    async with httpx.AsyncClient(timeout=cfg.timeout) as client:
        resp = await client.post(url, headers=headers, json=body)
        if resp.status_code != 200:
            logger.warning(f"Anthropic API error: {resp.status_code}")
            raise LLMError(
                f"Anthropic API error: {resp.status_code}",
                status_code=resp.status_code,
                retry_after=resp.headers.get("retry-after"),
            )
        data = resp.json()
        return "".join(b.get("text", "") for b in data.get("content", [])).strip()


async def generate_openai_compatible(system: str, user: str, cfg: LLMConfig) -> str:
    """Call OpenAI-compatible chat completions API."""
    url = cfg.base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg.key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": cfg.model,
        "max_tokens": 500,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }

    async with httpx.AsyncClient(timeout=cfg.timeout) as client:
        resp = await client.post(url, headers=headers, json=body)
        if resp.status_code == 400:
            # Some newer models reject temperature/max_tokens; retry with max_completion_tokens
            body.pop("temperature", None)
            body["max_completion_tokens"] = body.pop("max_tokens", 500)
            resp = await client.post(url, headers=headers, json=body)

        if resp.status_code != 200:
            logger.warning(f"OpenAI-compatible API error: {resp.status_code}")
            raise LLMError(
                f"OpenAI-compatible API error: {resp.status_code}",
                status_code=resp.status_code,
                retry_after=resp.headers.get("retry-after"),
            )

        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()


async def generate_briefing(system: str, user: str) -> tuple[str, str, Optional[str]]:
    """
    Generate briefing using configured LLM provider.
    Returns (text, source, model) where source is "llm" or "template".
    On any failure, falls back to template (handled by caller).
    """
    cfg = get_config()

    if cfg.provider == "none" or not cfg.key or not cfg.model:
        raise LLMError("Provider disabled or not configured")

    try:
        if cfg.provider == "anthropic":
            text = await generate_anthropic(system, user, cfg)
            return text, "llm", cfg.model
        elif cfg.provider == "openai_compatible":
            text = await generate_openai_compatible(system, user, cfg)
            return text, "llm", cfg.model
        else:
            raise LLMError(f"Unknown provider: {cfg.provider}")
    except LLMError as e:
        logger.warning(f"LLM generation failed: {type(e).__name__}")
        raise
    except (httpx.TimeoutException, httpx.RequestError) as e:
        logger.warning(f"LLM generation failed: {type(e).__name__}")
        raise LLMError(str(e)) from e