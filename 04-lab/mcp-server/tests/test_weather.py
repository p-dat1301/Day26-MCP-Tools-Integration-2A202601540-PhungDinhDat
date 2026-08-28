from __future__ import annotations

import json

import pytest

import weather


@pytest.mark.anyio
async def test_get_weather_when_key_missing_returns_existing_configuration_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given: no WeatherAPI credential
    monkeypatch.delenv("WEATHERAPI_KEY", raising=False)

    # When: legacy tool runs
    result = await weather.get_weather("Hanoi")

    # Then: user gets existing no-key guidance without network access
    assert "not configured" in result


@pytest.mark.anyio
async def test_get_weather_v2_when_defaults_used_returns_celsius_current_data(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given: deterministic WeatherAPI current response
    monkeypatch.setattr(weather, "make_weather_request", current_request)

    # When: v2 tool uses defaults
    result = await weather.get_weather_v2("Hanoi")

    # Then: JSON contains current Celsius data only
    payload = json.loads(result)
    assert payload["units"] == "celsius"
    assert payload["current"]["temperature"] == 20
    assert "forecast" not in payload


@pytest.mark.anyio
async def test_get_weather_v2_when_forecast_and_fahrenheit_requested_returns_both(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Given: deterministic WeatherAPI forecast response
    monkeypatch.setattr(weather, "make_weather_request", forecast_request)

    # When: v2 tool requests optional forecast in Fahrenheit
    result = await weather.get_weather_v2(
        "Hanoi", include_forecast=True, units="fahrenheit"
    )

    # Then: JSON selects Fahrenheit values and includes forecast
    payload = json.loads(result)
    assert payload["units"] == "fahrenheit"
    assert payload["current"]["temperature"] == 68
    assert payload["forecast"][0]["high"] == 77


@pytest.mark.anyio
async def test_static_token_verifier_when_valid_returns_access_token() -> None:
    # Given: configured static token verifier
    verifier = weather.StaticTokenVerifier("test-token")

    # When: valid bearer value reaches verifier
    access_token = await verifier.verify_token("test-token")

    # Then: verifier returns authorized token metadata
    assert access_token is not None
    assert access_token.client_id == "weather-mcp-client"


@pytest.mark.anyio
async def test_static_token_verifier_when_missing_or_invalid_denies_access() -> None:
    # Given: configured static token verifier
    verifier = weather.StaticTokenVerifier("test-token")

    # When: no token or wrong token reaches verifier
    missing = await verifier.verify_token("")
    invalid = await verifier.verify_token("wrong-token")

    # Then: both requests are denied
    assert missing is None
    assert invalid is None


@pytest.mark.anyio
async def test_server_metadata_when_read_declares_v2_and_legacy_migration() -> None:
    # Given: versioned MCP resource
    # When: server information is requested
    payload = json.loads(await weather.server_info())

    # Then: clients can select v2 and understand legacy status
    assert payload["version"] == "2.0.0"
    assert payload["tools"]["get_weather_v2"]["status"] == "supported"
    assert payload["tools"]["get_weather"]["status"] == "deprecated"
    assert payload["migration"]["from"] == "get_weather"


@pytest.mark.anyio
async def test_registered_tools_when_listed_contains_exactly_versioned_pair() -> None:
    # Given: initialized FastMCP server
    # When: registered tools are listed
    names = {tool.name for tool in await weather.mcp.list_tools()}

    # Then: only versioned weather tools are exposed
    assert names == {"get_weather", "get_weather_v2"}


async def current_request(
    endpoint: str, params: dict[str, str]
) -> weather.WeatherResponse:
    assert endpoint == "current.json"
    assert params["q"] == "Hanoi"
    return weather.WeatherResponse.model_validate(current_payload())


async def forecast_request(
    endpoint: str, params: dict[str, str]
) -> weather.WeatherResponse:
    assert endpoint == "forecast.json"
    assert params["q"] == "Hanoi"
    return weather.WeatherResponse.model_validate(forecast_payload())


def current_payload() -> dict[str, object]:
    return {
        "location": {"name": "Hanoi", "region": "Ha Noi", "country": "Vietnam"},
        "current": {
            "temp_c": 20,
            "temp_f": 68,
            "feelslike_c": 19,
            "feelslike_f": 66,
            "condition": {"text": "Clear"},
            "humidity": 55,
            "wind_kph": 5,
            "wind_mph": 3,
        },
    }


def forecast_payload() -> dict[str, object]:
    return {
        **current_payload(),
        "forecast": {
            "forecastday": [
                {
                    "date": "2026-08-28",
                    "day": {
                        "maxtemp_c": 25,
                        "maxtemp_f": 77,
                        "mintemp_c": 18,
                        "mintemp_f": 64,
                        "condition": {"text": "Clear"},
                    },
                }
            ]
        },
    }
