from __future__ import annotations

import sys
from pathlib import Path
from typing import Self

import httpx

sys.path.insert(0, str(Path(__file__).parents[1]))
import verify_setup


def test_check_mcp_server_uses_configured_url_and_get(monkeypatch) -> None:
    # Given: configured local endpoint and HTTP client spy
    calls: list[tuple[str, str]] = []

    class Client:
        async def __aenter__(self) -> Self:
            return self

        async def __aexit__(self, *args: object) -> None:
            return None

        async def get(self, url: str) -> httpx.Response:
            calls.append(("GET", url))
            return httpx.Response(200)

    monkeypatch.setattr(verify_setup.httpx, "AsyncClient", lambda **kwargs: Client())
    monkeypatch.setattr(verify_setup, "MCP_SERVER_URL", "http://test.local/mcp")

    # When: connectivity check runs
    result = verify_setup.check_mcp_server()

    # Then: only configured endpoint receives GET
    assert result is True
    assert calls == [("GET", "http://test.local/mcp")]
