# MCP Client

Set `MCP_AUTH_TOKEN` in local `.env`; never print or commit it. Defaults remain `MCP_SERVER_URL=http://localhost:8085/mcp`, timeout `30.0`, model `gemini-2.5-flash`.

`uv run python versioned_client.py` opens authenticated Streamable HTTP session, initializes MCP, reads `server://info`, lists tools, prefers `get_weather_v2`, falls back to v1.

ADK agent uses same Bearer header because installed `StreamableHTTPConnectionParams` supports `headers`. `GOOGLE_API_KEY` needed only for ADK live run.

```bash
uv sync --locked
uv run ruff check .
uv run pytest -q
uv lock --check
```

Tests use no WeatherAPI, MCP network, or Gemini calls.
