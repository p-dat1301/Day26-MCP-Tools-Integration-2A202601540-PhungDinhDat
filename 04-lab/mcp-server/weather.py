"""Versioned WeatherAPI MCP server over authenticated Streamable HTTP."""

import hmac
import json
import os
from collections.abc import Mapping
from typing import Final

import httpx
from dotenv import load_dotenv
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.fastmcp import FastMCP
from pydantic import AnyHttpUrl, BaseModel

_ = load_dotenv()

WEATHERAPI_BASE: Final = "https://api.weatherapi.com/v1"
USER_AGENT: Final = "weather-mcp/2.0.0"
MISSING_KEY_MESSAGE: Final = (
    "❌ WeatherAPI key not configured. Please set WEATHERAPI_KEY environment variable "
    "with your API key from weatherapi.com"
)
SUPPORTED_UNITS: Final = frozenset({"celsius", "fahrenheit"})


class Condition(BaseModel):
    text: str


class Location(BaseModel):
    name: str
    region: str
    country: str


class CurrentWeather(BaseModel):
    temp_c: float
    temp_f: float
    feelslike_c: float
    feelslike_f: float
    condition: Condition
    humidity: int
    wind_kph: float
    wind_mph: float


class ForecastDayWeather(BaseModel):
    maxtemp_c: float
    maxtemp_f: float
    mintemp_c: float
    mintemp_f: float
    condition: Condition


class ForecastDay(BaseModel):
    date: str
    day: ForecastDayWeather


class Forecast(BaseModel):
    forecastday: list[ForecastDay]


class WeatherResponse(BaseModel):
    location: Location
    current: CurrentWeather
    forecast: Forecast | None = None


class StaticTokenVerifier:
    """Verify configured bearer token without exposing token value."""

    def __init__(self, expected_token: str) -> None:
        self._expected_token: Final = expected_token

    async def verify_token(self, token: str) -> AccessToken | None:
        """Return access metadata only for configured token."""
        if not self._expected_token or not hmac.compare_digest(
            token, self._expected_token
        ):
            return None
        return AccessToken(token=token, client_id="weather-mcp-client", scopes=[])


port = int(os.getenv("PORT", "8085"))
server_url = f"http://localhost:{port}"
mcp = FastMCP(
    "weather",
    host="0.0.0.0",
    port=port,
    auth=AuthSettings(
        issuer_url=AnyHttpUrl(server_url),
        resource_server_url=AnyHttpUrl(f"{server_url}/mcp"),
    ),
    token_verifier=StaticTokenVerifier(os.getenv("MCP_AUTH_TOKEN", "")),
)


async def make_weather_request(
    endpoint: str, params: Mapping[str, str]
) -> WeatherResponse | None:
    """Call WeatherAPI, returning no data for recoverable API failures."""
    api_key = os.getenv("WEATHERAPI_KEY")
    if not api_key:
        return None
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.get(
                f"{WEATHERAPI_BASE}/{endpoint}",
                headers={"User-Agent": USER_AGENT},
                params={**params, "key": api_key},
            )
            response.raise_for_status()
            return WeatherResponse.model_validate(response.json())
        except httpx.HTTPStatusError:
            return None
        except httpx.RequestError:
            return None


def missing_weather_response(city: str) -> str:
    """Return safe user response without exposing service credential."""
    if not os.getenv("WEATHERAPI_KEY"):
        return MISSING_KEY_MESSAGE
    return f"Unable to fetch weather data for {city}. Please check city name and API key configuration."


def current_values(data: CurrentWeather, units: str) -> tuple[float, float, float]:
    """Select current values in requested units."""
    if units == "celsius":
        return data.temp_c, data.feelslike_c, data.wind_kph
    return data.temp_f, data.feelslike_f, data.wind_mph


def forecast_values(data: ForecastDayWeather, units: str) -> tuple[float, float]:
    """Select forecast values in requested units."""
    if units == "celsius":
        return data.maxtemp_c, data.mintemp_c
    return data.maxtemp_f, data.mintemp_f


@mcp.tool()
async def get_weather(city: str) -> str:
    """Legacy v1 weather text. Deprecated; migrate to get_weather_v2."""
    data = await make_weather_request("current.json", {"q": city, "aqi": "no"})
    if data is None:
        return missing_weather_response(city)
    location = data.location
    current = data.current
    return (
        f"Current Weather for {location.name}, {location.region}, {location.country}:\n"
        f"Temperature: {current.temp_c}°C ({current.temp_f}°F)\n"
        f"Feels like: {current.feelslike_c}°C ({current.feelslike_f}°F)\n"
        f"Condition: {current.condition.text}\n"
        f"Humidity: {current.humidity}%\n"
        f"Wind: {current.wind_kph} km/h ({current.wind_mph} mph)"
    )


@mcp.tool()
async def get_weather_v2(
    city: str, include_forecast: bool = False, units: str = "celsius"
) -> str:
    """Get version-2 JSON weather; optional one-day forecast; Celsius or Fahrenheit."""
    if units not in SUPPORTED_UNITS:
        return json.dumps({"error": "units must be celsius or fahrenheit"})
    endpoint = "forecast.json" if include_forecast else "current.json"
    params = {"q": city, "aqi": "no"}
    if include_forecast:
        params["days"] = "1"
        params["alerts"] = "no"
    data = await make_weather_request(endpoint, params)
    if data is None:
        return json.dumps({"error": missing_weather_response(city)})
    location = data.location
    current = data.current
    temperature, feels_like, wind = current_values(current, units)
    result: dict[str, object] = {
        "version": "2.0.0",
        "units": units,
        "location": {
            "name": location.name,
            "region": location.region,
            "country": location.country,
        },
        "current": {
            "temperature": temperature,
            "feels_like": feels_like,
            "condition": current.condition.text,
            "humidity": current.humidity,
            "wind": wind,
        },
    }
    if include_forecast:
        forecast = data.forecast
        if forecast is None:
            return json.dumps({"error": "WeatherAPI response missing forecast"})
        first_day = forecast.forecastday[0]
        day = first_day.day
        high, low = forecast_values(day, units)
        result["forecast"] = [
            {
                "date": first_day.date,
                "high": high,
                "low": low,
                "condition": day.condition.text,
            }
        ]
    return json.dumps(result)


@mcp.resource("server://info")
async def server_info() -> str:
    """Publish machine-readable compatibility and migration metadata."""
    return json.dumps(
        {
            "version": "2.0.0",
            "tools": {
                "get_weather": {
                    "status": "deprecated",
                    "output": "plain text",
                },
                "get_weather_v2": {
                    "status": "supported",
                    "output": "JSON",
                },
            },
            "migration": {
                "from": "get_weather",
                "to": "get_weather_v2",
                "guide": "Use get_weather_v2(city); add include_forecast or units when needed.",
            },
        }
    )


if __name__ == "__main__":
    mcp.run(transport="streamable-http", mount_path="/mcp")
