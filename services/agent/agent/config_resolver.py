"""Resolve discovery and LLM configuration from DB run payload with env fallback."""

from __future__ import annotations

import os
from dataclasses import dataclass

PROVIDER_PREFIX = {
    "openai": "",
    "anthropic": "",
    "deepseek": "deepseek/",
    "openrouter": "openrouter/",
    "custom": "",
}

DISCOVERY_MODE_MAP = {
    0: "scripted",
    1: "heuristic",
    2: "llm",
    3: "agent",
}


@dataclass
class LlmConfig:
    provider: str
    model: str
    api_key: str
    api_base: str | None = None


@dataclass
class DiscoveryConfig:
    discovery_mode: str
    llm: LlmConfig | None
    max_list_pages: int
    max_agent_steps: int
    browser_channel: str
    inference_source: str


def _browser_channel_name(value) -> str:
    if value is None:
        return os.environ.get("BROWSER_CHANNEL", "chromium")
    if isinstance(value, int):
        return "chrome" if value == 1 else "chromium"
    return str(value)


def resolve_llm_config(run: dict) -> LlmConfig | None:
    if run.get("llm_inference_enabled") is False:
        return None

    provider = run.get("agent_llm_provider")
    model = run.get("llm_model_override") or run.get("agent_llm_model")
    api_key = run.get("agent_llm_api_key")
    api_base = run.get("agent_llm_api_base")

    if provider is None and model is None and not api_key:
        api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            return None
        model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
        provider = "openai" if os.environ.get("OPENAI_API_KEY") else "anthropic"
        return LlmConfig(provider=provider, model=model, api_key=api_key, api_base=api_base)

    if not api_key:
        api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    provider_name = _provider_name(provider)
    model_name = model or os.environ.get("LLM_MODEL", "gpt-4o-mini")
    prefix = PROVIDER_PREFIX.get(provider_name, "")
    if prefix and not model_name.startswith(prefix):
        model_name = f"{prefix}{model_name}"

    return LlmConfig(provider=provider_name, model=model_name, api_key=api_key, api_base=api_base)


def resolve_discovery_config(run: dict) -> DiscoveryConfig:
    mode_value = run.get("discovery_mode")
    if mode_value is None:
        mode_value = run.get("agent_default_discovery_mode")
    if mode_value is None:
        discovery_mode = os.environ.get("DISCOVERY_MODE", "heuristic")
    elif isinstance(mode_value, int):
        discovery_mode = DISCOVERY_MODE_MAP.get(mode_value, "heuristic")
    else:
        discovery_mode = str(mode_value)

    max_list_pages = run.get("max_list_pages_override") or run.get("agent_default_max_list_pages") or int(
        os.environ.get("DISCOVERY_MAX_LIST_PAGES", "2")
    )
    max_agent_steps = run.get("agent_default_max_agent_steps") or int(os.environ.get("MAX_AGENT_STEPS", "30"))

    llm = resolve_llm_config(run)
    if discovery_mode in ("llm", "agent") and llm is None:
        discovery_mode = "heuristic"

    inference_source = "llm" if llm and discovery_mode in ("llm", "agent", "heuristic") else "heuristic"
    if discovery_mode == "scripted":
        inference_source = "scripted"

    return DiscoveryConfig(
        discovery_mode=discovery_mode,
        llm=llm,
        max_list_pages=int(max_list_pages),
        max_agent_steps=int(max_agent_steps),
        browser_channel=_browser_channel_name(run.get("browser_channel")),
        inference_source=inference_source,
    )


def _provider_name(value) -> str:
    if isinstance(value, int):
        return ["openai", "anthropic", "deepseek", "openrouter", "custom"][value]
    return str(value or "openai")
