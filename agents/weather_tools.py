"""
Direct weather API calls used by subagents when the MCP server is not running.
Mirrors the MCP server tools but callable in-process via httpx.
"""

import os
import httpx
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
BASE_URL = "https://api.openweathermap.org"


def _get(endpoint: str, params: dict) -> dict:
    params["appid"] = API_KEY
    with httpx.Client(timeout=10) as client:
        resp = client.get(f"{BASE_URL}{endpoint}", params=params)
        resp.raise_for_status()
        return resp.json()


def get_current_weather(city: str, units: str = "metric") -> str:
    if not API_KEY:
        return "ERROR: OPENWEATHER_API_KEY not set."
    try:
        data = _get("/data/2.5/weather", {"q": city, "units": units})
        sym = {"metric": "°C", "imperial": "°F", "standard": "K"}.get(units, "°C")
        return (
            f"Current weather in {data['name']}, {data['sys']['country']}:\n"
            f"  Condition: {data['weather'][0]['description'].capitalize()}\n"
            f"  Temperature: {data['main']['temp']}{sym} (feels like {data['main']['feels_like']}{sym})\n"
            f"  Humidity: {data['main']['humidity']}%\n"
            f"  Wind: {data['wind']['speed']} m/s, {data['wind'].get('deg', 'N/A')}°\n"
            f"  Pressure: {data['main']['pressure']} hPa\n"
            f"  Coords: lat={data['coord']['lat']}, lon={data['coord']['lon']}"
        )
    except Exception as e:
        return f"Error fetching current weather: {e}"


def get_forecast(city: str, days: int = 3, units: str = "metric") -> str:
    if not API_KEY:
        return "ERROR: OPENWEATHER_API_KEY not set."
    try:
        data = _get("/data/2.5/forecast", {"q": city, "units": units, "cnt": days * 8})
        sym = {"metric": "°C", "imperial": "°F", "standard": "K"}.get(units, "°C")
        lines = [f"Forecast for {data['city']['name']}, {data['city']['country']}:"]
        seen: dict[str, list] = {}
        for item in data["list"]:
            date = item["dt_txt"].split(" ")[0]
            seen.setdefault(date, []).append(item)
        for date, items in list(seen.items())[:days]:
            temps = [i["main"]["temp"] for i in items]
            desc = items[len(items) // 2]["weather"][0]["description"].capitalize()
            lines.append(f"  {date}: {min(temps):.1f}–{max(temps):.1f}{sym}, {desc}")
        return "\n".join(lines)
    except Exception as e:
        return f"Error fetching forecast: {e}"


def get_weather_alerts(lat: float, lon: float) -> str:
    if not API_KEY:
        return "ERROR: OPENWEATHER_API_KEY not set."
    try:
        data = _get(
            "/data/3.0/onecall",
            {"lat": lat, "lon": lon, "exclude": "current,minutely,hourly,daily"},
        )
        alerts = data.get("alerts", [])
        if not alerts:
            return "No active weather alerts for this location."
        lines = [f"Active alerts ({len(alerts)}):"]
        for a in alerts:
            lines.append(f"  [{a['event']}] {a['description'][:200]}...")
        return "\n".join(lines)
    except Exception as e:
        return f"Error fetching alerts: {e}"


def geocode_location(query: str) -> str:
    if not API_KEY:
        return "ERROR: OPENWEATHER_API_KEY not set."
    try:
        data = _get("/geo/1.0/direct", {"q": query, "limit": 1})
        if not data:
            return f"No location found for: {query}"
        loc = data[0]
        return f"{loc.get('name')}, {loc.get('state', '')}, {loc.get('country')} — lat={loc['lat']}, lon={loc['lon']}"
    except Exception as e:
        return f"Error geocoding: {e}"
