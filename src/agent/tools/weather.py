"""Weather tool — current conditions + short forecast via Open-Meteo (no key).

Open-Meteo provides a free geocoding endpoint and a free forecast endpoint with
no API key, so this tool works out of the box.
"""

from __future__ import annotations

from langchain_core.tools import tool

from agent.config import Settings

from .registry import register_tool

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def _geocode(client, location: str):
    resp = client.get(GEOCODE_URL, params={"name": location, "count": 1})
    resp.raise_for_status()
    results = resp.json().get("results")
    if not results:
        return None
    top = results[0]
    return top["latitude"], top["longitude"], top.get("name", location), top.get("country", "")


def _lookup(location: str) -> str:
    import httpx

    with httpx.Client(timeout=20.0) as client:
        geo = _geocode(client, location)
        if geo is None:
            return f"Could not find a location named {location!r}."
        lat, lon, name, country = geo
        resp = client.get(
            FORECAST_URL,
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "forecast_days": 3,
                "timezone": "auto",
            },
        )
        resp.raise_for_status()
        data = resp.json()

    cur = data.get("current", {})
    daily = data.get("daily", {})
    lines = [
        f"Weather for {name}, {country} ({lat:.2f}, {lon:.2f}):",
        f"  Now: {cur.get('temperature_2m')}°C, humidity {cur.get('relative_humidity_2m')}%, "
        f"wind {cur.get('wind_speed_10m')} km/h",
    ]
    dates = daily.get("time", [])
    highs = daily.get("temperature_2m_max", [])
    lows = daily.get("temperature_2m_min", [])
    pops = daily.get("precipitation_probability_max", [])
    for i, day in enumerate(dates):
        lines.append(
            f"  {day}: {lows[i]}–{highs[i]}°C, precip {pops[i]}%"
        )
    return "\n".join(lines)


@register_tool
def make_weather_tool(settings: Settings):
    """Factory for the weather tool."""

    @tool
    def get_weather(location: str) -> str:
        """Get current weather and a 3-day forecast for a place by name.

        Example: get_weather("Cairo") or get_weather("Tokyo, Japan").
        """
        try:
            return _lookup(location)
        except Exception as exc:
            return f"Error: weather lookup failed: {exc}"

    return get_weather
