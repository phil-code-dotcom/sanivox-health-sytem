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


def is_configured() -> bool:
    """Return whether the selected provider has the settings required to call it."""
    cfg = get_config()
    return (
        cfg.provider != "none"
        and bool(cfg.key)
        and bool(cfg.model)
        and (cfg.provider != "openai_compatible" or bool(cfg.base_url))
    )


def _response_json(resp: httpx.Response, provider: str) -> dict:
    try:
        data = resp.json()
    except (ValueError, TypeError) as error:
        logger.warning("%s returned invalid JSON", provider)
        raise LLMError("The provider returned an invalid response.") from error

    if not isinstance(data, dict):
        logger.warning("%s returned a non-object response", provider)
        raise LLMError("The provider returned an invalid response.")
    return data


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
        data = _response_json(resp, "Anthropic")
        content = data.get("content")
        if not isinstance(content, list):
            raise LLMError("The provider returned an invalid response.")
        text = "".join(
            block["text"]
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        ).strip()
        if not text:
            raise LLMError("The provider returned an empty response.")
        return text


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

        data = _response_json(resp, "OpenAI-compatible provider")
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise LLMError("The provider returned an invalid response.")
        message = choices[0].get("message") if isinstance(choices[0], dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, str) or not content.strip():
            raise LLMError("The provider returned an empty or invalid response.")
        return content.strip()


async def generate_briefing(system: str, user: str) -> tuple[str, str, Optional[str]]:
    """
    Generate text using the configured provider and return (text, source, model).
    Raises LLMError on configuration, provider, or response-validation failures.
    """
    cfg = get_config()

    if (
        cfg.provider == "none"
        or not cfg.key
        or not cfg.model
        or (cfg.provider == "openai_compatible" and not cfg.base_url)
    ):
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