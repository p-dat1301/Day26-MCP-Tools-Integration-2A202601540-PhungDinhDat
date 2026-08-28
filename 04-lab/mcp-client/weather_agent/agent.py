import logging
from typing import Literal

from google.adk import Agent
from google.adk.tools.mcp_tool.mcp_toolset import (
    McpToolset,
    StreamableHTTPConnectionParams,
)

from .config import GEMINI_MODEL, MCP_SERVER_URL, MCP_TIMEOUT, require_mcp_auth_token

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

logger.info("🌐 Initializing weather agent with MCP server")
logger.info(f"📡 MCP Server: {MCP_SERVER_URL}")

connection_params = StreamableHTTPConnectionParams(
    url=MCP_SERVER_URL,
    timeout=MCP_TIMEOUT,
    headers={"Authorization": f"Bearer {require_mcp_auth_token()}"},
)

logger.info("🔌 Connecting to MCP server...")
weather_tools = McpToolset(
    connection_params=connection_params,
)
MCP_CONNECTION_STATUS: Literal["toolset_configured"] = "toolset_configured"
logger.info("✅ MCP toolset created successfully")

root_agent = Agent(
    name="weather_agent",
    model=GEMINI_MODEL,
    tools=[weather_tools],
)
logger.info("✅ Weather agent initialized with versioned MCP tools")
logger.info("🎉 MCP toolset configured")
