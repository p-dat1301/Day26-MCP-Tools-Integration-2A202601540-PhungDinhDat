"""Environment-backed settings for local MCP and ADK runs."""

import os

MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8085/mcp")
MCP_TIMEOUT = float(os.getenv("MCP_TIMEOUT", "30.0"))
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
MCP_AUTH_TOKEN = os.getenv("MCP_AUTH_TOKEN", "")


def require_mcp_auth_token() -> str:
    """Return configured MCP token or fail without exposing its value."""
    if not MCP_AUTH_TOKEN:
        raise RuntimeError("MCP_AUTH_TOKEN must be configured")
    return MCP_AUTH_TOKEN
