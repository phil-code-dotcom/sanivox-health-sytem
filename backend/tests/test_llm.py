"""Tests for provider response validation."""
import asyncio

import pytest

from app.briefing import llm


class StubResponse:
    def __init__(self, data=None, status_code=200, json_error=None):
        self.data = data
        self.status_code = status_code
        self.headers = {}
        self.json_error = json_error

    def json(self):
        if self.json_error:
            raise self.json_error
        return self.data


def stub_async_client(monkeypatch, response):
    class StubAsyncClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, *args, **kwargs):
            return response

    monkeypatch.setattr(llm.httpx, "AsyncClient", StubAsyncClient)


def test_anthropic_response_extracts_text_and_ignores_non_text_blocks(monkeypatch):
    stub_async_client(
        monkeypatch,
        StubResponse({
            "content": [
                {"type": "thinking", "thinking": "internal"},
                {"type": "text", "text": " Grounded answer. "},
            ],
        }),
    )
    config = llm.LLMConfig(
        provider="anthropic",
        key="test-key",
        model="test-model",
        base_url="",
        timeout=1,
    )

    answer = asyncio.run(llm.generate_anthropic("system", "question", config))

    assert answer == "Grounded answer."


def test_openai_compatible_response_extracts_message_text(monkeypatch):
    stub_async_client(
        monkeypatch,
        StubResponse({"choices": [{"message": {"content": "  Grounded answer.  "}}]}),
    )
    config = llm.LLMConfig(
        provider="openai_compatible",
        key="test-key",
        model="test-model",
        base_url="https://example.invalid/v1",
        timeout=1,
    )

    answer = asyncio.run(llm.generate_openai_compatible("system", "question", config))

    assert answer == "Grounded answer."


@pytest.mark.parametrize(
    ("provider_call", "response"),
    [
        (
            "anthropic",
            StubResponse(json_error=ValueError("not-json")),
        ),
        (
            "anthropic",
            StubResponse({"content": {"type": "text", "text": "unexpected"}}),
        ),
        (
            "openai",
            StubResponse({"choices": []}),
        ),
        (
            "openai",
            StubResponse({"choices": [{"message": {"content": ["not", "text"]}}]}),
        ),
    ],
)
def test_provider_rejects_malformed_or_empty_responses(monkeypatch, provider_call, response):
    stub_async_client(monkeypatch, response)
    config = llm.LLMConfig(
        provider="anthropic" if provider_call == "anthropic" else "openai_compatible",
        key="test-key",
        model="test-model",
        base_url="https://example.invalid/v1",
        timeout=1,
    )
    generate = (
        llm.generate_anthropic
        if provider_call == "anthropic"
        else llm.generate_openai_compatible
    )

    with pytest.raises(llm.LLMError):
        asyncio.run(generate("system", "question", config))
