"""FallbackClient: the primary LLM provider is tried first; the fallback answers only when the primary call fails."""

from __future__ import annotations

import asyncio

import pytest

from analysis.llm_analyzer import FallbackClient


class _Ok:
    def __init__(self, text: str) -> None:
        self.text = text
        self.calls = 0

    async def complete(self, system: str, user: str) -> str:
        self.calls += 1
        return self.text


class _Fails:
    def __init__(self) -> None:
        self.calls = 0

    async def complete(self, system: str, user: str) -> str:
        self.calls += 1
        raise RuntimeError("429 rate limited")


def test_fallback_answers_when_primary_fails():
    primary, fallback = _Fails(), _Ok('{"ok": 1}')
    client = FallbackClient(primary, fallback, "groq", "google")

    assert asyncio.run(client.complete("sys", "user")) == '{"ok": 1}'
    assert primary.calls == 1 and fallback.calls == 1


def test_fallback_not_called_when_primary_succeeds():
    primary, fallback = _Ok("primary"), _Ok("fallback")
    client = FallbackClient(primary, fallback, "groq", "google")

    assert asyncio.run(client.complete("sys", "user")) == "primary"
    assert fallback.calls == 0


def test_error_propagates_when_both_providers_fail():
    client = FallbackClient(_Fails(), _Fails(), "groq", "google")

    with pytest.raises(RuntimeError, match="429"):
        asyncio.run(client.complete("sys", "user"))
