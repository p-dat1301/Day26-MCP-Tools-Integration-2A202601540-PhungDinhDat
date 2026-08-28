# Lab 04 — Versioned Weather MCP

Practical use: client gets city weather through authenticated MCP, while v1 clients remain usable during migration.

```
MCP client / ADK ── Bearer Streamable HTTP ──> FastMCP /mcp ──> WeatherAPI
                                      └──────> server://info
```

## Server contract

Exactly two tools:

| Tool | Input | Output | State |
|---|---|---|---|
| `get_weather(city)` | `{"city":"Hanoi"}` | plain text current conditions | deprecated v1 |
| `get_weather_v2(city, include_forecast=False, units="celsius")` | `{"city":"Hanoi","include_forecast":true,"units":"fahrenheit"}` | JSON current weather; optional one-day forecast | supported v2 |

`server://info` returns JSON `version: "2.0.0"`, tool state, migration: replace `get_weather(city)` with `get_weather_v2(city)`; add options only when wanted.

## Setup

```bash
cd mcp-server
cp .env.example .env
# Set WEATHERAPI_KEY and MCP_AUTH_TOKEN locally. Never commit .env.
uv sync --locked
uv run python weather.py
```

Server runs Streamable HTTP at `http://localhost:8085/mcp`. Missing `MCP_AUTH_TOKEN` denies all requests. Token never logged.

Token boundary commands, with server running:

```bash
curl -i http://localhost:8085/mcp                 # expected 401
curl -i -H 'Authorization: Bearer invalid' http://localhost:8085/mcp  # expected 401
curl -i -H "Authorization: Bearer $MCP_AUTH_TOKEN" http://localhost:8085/mcp # expected MCP HTTP response, not 401
```

Use MCP initialize/list-tools flow after auth. `GET` is transport-level boundary probe, not weather call.

## Metadata client

```bash
cd mcp-client
cp .env.example .env
# Set MCP_AUTH_TOKEN; GOOGLE_API_KEY only needed for ADK.
uv sync --locked
uv run python versioned_client.py
```

`versioned_client.py` initializes session, reads `server://info`, lists tools, chooses `get_weather_v2`, falls back to v1 only when v2 absent, then calls chosen tool. No live API call in tests.

ADK uses installed `StreamableHTTPConnectionParams(headers=...)`; it requires `MCP_AUTH_TOKEN` before connecting.

## Claude Code

Export the same token used by `mcp-server/.env`, then register the local HTTP server:

```bash
export MCP_AUTH_TOKEN="replace-with-your-local-token"
claude mcp add --transport http weather http://localhost:8085/mcp
```

For a project-scoped `.mcp.json`, Claude Code supports environment-variable expansion in HTTP headers:

```json
{
  "mcpServers": {
    "weather": {
      "type": "http",
      "url": "http://localhost:8085/mcp",
      "headers": {
        "Authorization": "Bearer ${MCP_AUTH_TOKEN}"
      }
    }
  }
}
```

Do not commit `.mcp.json` when it contains a literal token. Keep `MCP_AUTH_TOKEN` in the shell or an ignored local env file.

## Verify

```bash
cd mcp-server && uv sync --locked && uv run ruff check . && uv run pytest -q && uv lock --check
cd ../mcp-client && uv sync --locked && uv run ruff check . && uv run pytest -q && uv lock --check
```

Expected: lint clean, offline tests pass, locks current. Tests never call WeatherAPI or Gemini.
