"""Tests for discovery config resolver."""

from agent.config_resolver import resolve_discovery_config, resolve_llm_config


def test_resolve_llm_disabled_by_target():
    run = {"llm_inference_enabled": False, "agent_llm_api_key": "sk-test"}
    assert resolve_llm_config(run) is None


def test_resolve_discovery_config_prefers_target_override():
    run = {
        "discovery_mode": 2,
        "agent_default_discovery_mode": 1,
        "max_list_pages_override": 5,
        "agent_default_max_list_pages": 2,
        "browser_channel": 0,
        "llm_inference_enabled": False,
    }
    config = resolve_discovery_config(run)
    assert config.discovery_mode == "heuristic"
    assert config.max_list_pages == 5
    assert config.browser_channel == "chromium"
