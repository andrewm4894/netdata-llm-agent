"""Tests for NetdataLLMAgent LLM construction."""

import os

import pytest

# Dummy keys so provider clients build without a real credential.
os.environ.setdefault("OPENAI_API_KEY", "sk-test")
os.environ.setdefault("ANTHROPIC_API_KEY", "sk-test")
os.environ.setdefault("OPENROUTER_API_KEY", "sk-test")

from netdata_llm_agent.agent import NetdataLLMAgent

HOSTS = ["http://localhost:19999/"]


def test_openai_supported_model_builds():
    agent = NetdataLLMAgent(HOSTS, model="gpt-4o")
    assert agent.llm.model_name == "gpt-4o"


def test_openai_unsupported_model_raises():
    with pytest.raises(ValueError):
        NetdataLLMAgent(HOSTS, model="not-a-real-model")


def test_unsupported_platform_raises():
    with pytest.raises(ValueError):
        NetdataLLMAgent(HOSTS, model="gpt-4o", platform="does-not-exist")


def test_ollama_supported_model_builds():
    agent = NetdataLLMAgent(HOSTS, model="llama3.1", platform="ollama")
    assert agent.llm.model == "llama3.1"


def test_ollama_unsupported_model_raises():
    with pytest.raises(ValueError):
        NetdataLLMAgent(HOSTS, model="gpt-4o", platform="ollama")


def test_openrouter_builds_any_model_with_default_base_url():
    agent = NetdataLLMAgent(
        HOSTS, model="thinkingmachines/inkling-small:free", platform="openrouter"
    )
    assert agent.llm.model_name == "thinkingmachines/inkling-small:free"
    assert agent.llm.openai_api_base == "https://openrouter.ai/api/v1"


def test_base_url_and_api_key_are_used():
    agent = NetdataLLMAgent(
        HOSTS,
        model="gpt-4o",
        base_url="https://gateway.example/v1",
        api_key="sk-explicit",
    )
    assert agent.llm.openai_api_base == "https://gateway.example/v1"
    assert agent.llm.openai_api_key.get_secret_value() == "sk-explicit"


def test_permission_denied_becomes_clear_message():
    import httpx
    from openai import PermissionDeniedError

    agent = NetdataLLMAgent(HOSTS, model="gpt-4o")

    def raise_403(_messages):
        response = httpx.Response(
            403, request=httpx.Request("POST", "https://example/v1")
        )
        raise PermissionDeniedError(
            "is only available on agentic harnesses", response=response, body=None
        )

    agent.agent.invoke = raise_403

    with pytest.raises(PermissionError, match="gpt-4o"):
        agent.chat("hello")
