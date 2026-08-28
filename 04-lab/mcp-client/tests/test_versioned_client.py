from __future__ import annotations

from mcp.types import Tool

from versioned_client import select_weather_tool

INPUT_SCHEMA: dict[str, str | dict[str, str]] = {
    "type": "object",
    "properties": {},
}


def test_select_weather_tool_when_v2_exists_prefers_v2() -> None:
    # Given: server exposes both compatible weather tools
    tools = [
        Tool(name="get_weather", inputSchema=INPUT_SCHEMA),
        Tool(name="get_weather_v2", inputSchema=INPUT_SCHEMA),
    ]

    # When: client selects a weather tool
    selected = select_weather_tool(tools)

    # Then: newest compatible tool wins
    assert selected == "get_weather_v2"


def test_select_weather_tool_when_v2_missing_falls_back_to_v1() -> None:
    # Given: server exposes only legacy compatible tool
    tools = [Tool(name="get_weather", inputSchema=INPUT_SCHEMA)]

    # When: client selects a weather tool
    selected = select_weather_tool(tools)

    # Then: legacy tool remains supported
    assert selected == "get_weather"
