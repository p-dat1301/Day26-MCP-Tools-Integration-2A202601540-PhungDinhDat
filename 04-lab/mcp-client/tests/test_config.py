from __future__ import annotations

import importlib

import pytest

from weather_agent import config


def test_config_when_environment_missing_uses_local_defaults(monkeypatch) -> None:
    # Given: no optional configuration
    for name in ("MCP_SERVER_URL", "MCP_TIMEOUT", "GEMINI_MODEL", "MCP_AUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)

    # When: settings reload
    loaded = importlib.reload(config)

    # Then: local defaults are selected
    assert loaded.MCP_SERVER_URL == "http://localhost:8085/mcp"
    assert loaded.MCP_TIMEOUT == 30.0
    assert loaded.GEMINI_MODEL == "gemini-2.5-flash"

    with pytest.raises(RuntimeError, match="MCP_AUTH_TOKEN"):
        loaded.require_mcp_auth_token()


def test_config_when_environment_is_set_uses_overrides(monkeypatch) -> None:
    # Given: explicit settings
    monkeypatch.setenv("MCP_SERVER_URL", "http://127.0.0.1:9000/mcp")
    monkeypatch.setenv("MCP_TIMEOUT", "7.5")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    monkeypatch.setenv("MCP_AUTH_TOKEN", "test-token")

    # When: settings reload
    loaded = importlib.reload(config)

    # Then: explicit values win
    assert loaded.MCP_SERVER_URL == "http://127.0.0.1:9000/mcp"
    assert loaded.MCP_TIMEOUT == 7.5
    assert loaded.GEMINI_MODEL == "gemini-test"
    assert loaded.require_mcp_auth_token() == "test-token"
