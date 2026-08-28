"""Authenticated Streamable HTTP MCP client with metadata-driven compatibility."""

import json
from typing import Final

import anyio
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.types import (
    BlobResourceContents,
    CallToolResult,
    TextContent,
    TextResourceContents,
    Tool,
)
from pydantic import AnyUrl, BaseModel

from weather_agent.config import MCP_SERVER_URL, MCP_TIMEOUT, require_mcp_auth_token

WEATHER_INFO_URI: Final[AnyUrl] = AnyUrl("server://info")


class ServerInfo(BaseModel):
    """Typed metadata returned by server://info."""

    version: str


def select_weather_tool(tools: list[Tool]) -> str:
    """Select newest supported weather tool, falling back to v1."""
    names = {tool.name for tool in tools}
    return "get_weather_v2" if "get_weather_v2" in names else "get_weather"


def extract_text_resource(
    contents: TextResourceContents | BlobResourceContents,
) -> str:
    """Extract text from supported resource contents."""
    if isinstance(contents, TextResourceContents):
        return contents.text
    raise RuntimeError("server://info returned unsupported resource content")


def extract_tool_text(result: CallToolResult) -> str:
    """Extract text from supported tool content."""
    content = result.content[0]
    if isinstance(content, TextContent):
        return content.text
    raise RuntimeError("weather tool returned unsupported content")


async def fetch_weather(city: str) -> str:
    """Initialize server, inspect metadata, select v2 first, then call weather tool."""
    headers = {"Authorization": f"Bearer {require_mcp_auth_token()}"}
    async with (
        httpx.AsyncClient(headers=headers, timeout=MCP_TIMEOUT) as http_client,
        streamable_http_client(MCP_SERVER_URL, http_client=http_client) as (
            read_stream,
            write_stream,
            _,
        ),
        ClientSession(read_stream, write_stream) as session,
    ):
        _ = await session.initialize()
        metadata = await session.read_resource(WEATHER_INFO_URI)
        info = ServerInfo.model_validate_json(
            extract_text_resource(metadata.contents[0])
        )
        tools = await session.list_tools()
        selected = select_weather_tool(tools.tools)
        result = await session.call_tool(selected, {"city": city})
        return json.dumps(
            {
                "server": info.version,
                "tool": selected,
                "result": extract_tool_text(result),
            }
        )


if __name__ == "__main__":
    print(anyio.run(fetch_weather, "Hanoi"))
