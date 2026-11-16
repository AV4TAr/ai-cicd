"""Shared pytest configuration."""

import pytest


@pytest.fixture(autouse=True)
def _no_external_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the suite offline.

    ``CLIRuntime.from_defaults()`` switches to the LLM goal decomposer when
    ``OPENROUTER_API_KEY`` is set, which would send test data to OpenRouter.
    """
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
