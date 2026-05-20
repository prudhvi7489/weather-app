"""
Weather MCP Server — exposes OpenWeatherMap data as tools that Claude agents can call.

Tools exposed:
  - get_current_weather(city, units)
  - get_forecast(city, days, units)
  - get_weather_alerts(city)
  - geocode_location(query)
"""

import os
import asyncio
import httpx
from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

load_dotenv()

API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
BASE_URL = "https://api.openweathermap.org"

app = Server("weather-mcp-server")


async def _fetch(url: str, params: dict) -> dict:
    params["appid"] = API_KEY
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_current_weather",
            description=(
                "Fetch current weather conditions for a city. "
                "Returns temperature, humidity, wind, description, and feels-like."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name, e.g. 'London' or 'New York,US'"},
                    "units": {
                        "type": "string",
                        "enum": ["metric", "imperial", "standard"],
                        "default": "metric",
                        "description": "metric=Celsius, imperial=Fahrenheit, standard=Kelvin",
                    },
                },
                "required": ["city"],
            },
        ),
        Tool(
            name="get_forecast",
            description=(
                "Fetch a multi-day weather forecast (up to 5 days, 3-hour intervals) for a city."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name"},
                    "days": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 5,
                        "default": 3,
                        "description": "Number of days to forecast",
                    },
                    "units": {
                        "type": "string",
                        "enum": ["metric", "imperial", "standard"],
                        "default": "metric",
                    },
                },
                "required": ["city"],
            },
        ),
        Tool(
            name="get_weather_alerts",
            description=(
                "Check for active weather alerts/warnings for a location using coordinates. "
                "Returns alert event, severity, start/end times, and description."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "lat": {"type": "number", "description": "Latitude"},
                    "lon": {"type": "number", "description": "Longitude"},
                },
                "required": ["lat", "lon"],
            },
        ),
        Tool(
            name="geocode_location",
            description="Convert a city name or address to coordinates (lat/lon).",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "City name or address"},
                    "limit": {"type": "integer", "default": 1, "description": "Max results"},
                },
                "required": ["query"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if not API_KEY:
        return [TextContent(type="text", text="ERROR: OPENWEATHER_API_KEY not set in environment.")]

    try:
        if name == "get_current_weather":
            data = await _fetch(
                f"{BASE_URL}/data/2.5/weather",
                {"q": arguments["city"], "units": arguments.get("units", "metric")},
            )
            unit_sym = {"metric": "°C", "imperial": "°F", "standard": "K"}.get(
                arguments.get("units", "metric"), "°C"
            )
            result = (
                f"Current weather in {data['name']}, {data['sys']['country']}:\n"
                f"  Condition: {data['weather'][0]['description'].capitalize()}\n"
                f"  Temperature: {data['main']['temp']}{unit_sym} (feels like {data['main']['feels_like']}{unit_sym})\n"
                f"  Humidity: {data['main']['humidity']}%\n"
                f"  Wind: {data['wind']['speed']} m/s at {data['wind'].get('deg', 'N/A')}°\n"
                f"  Pressure: {data['main']['pressure']} hPa\n"
                f"  Visibility: {data.get('visibility', 'N/A')} m\n"
                f"  Coordinates: lat={data['coord']['lat']}, lon={data['coord']['lon']}"
            )

        elif name == "get_forecast":
            days = arguments.get("days", 3)
            units = arguments.get("units", "metric")
            data = await _fetch(
                f"{BASE_URL}/data/2.5/forecast",
                {"q": arguments["city"], "units": units, "cnt": days * 8},
            )
            unit_sym = {"metric": "°C", "imperial": "°F", "standard": "K"}.get(units, "°C")
            lines = [f"Forecast for {data['city']['name']}, {data['city']['country']}:"]
            seen_dates = {}
            for item in data["list"]:
                date = item["dt_txt"].split(" ")[0]
                if date not in seen_dates:
                    seen_dates[date] = []
                seen_dates[date].append(item)

            for date, items in list(seen_dates.items())[:days]:
                temps = [i["main"]["temp"] for i in items]
                descs = [i["weather"][0]["description"] for i in items]
                lines.append(
                    f"\n  {date}: {min(temps):.1f}–{max(temps):.1f}{unit_sym}, "
                    f"{descs[len(descs)//2].capitalize()}"
                )
            result = "\n".join(lines)

        elif name == "get_weather_alerts":
            data = await _fetch(
                f"{BASE_URL}/data/3.0/onecall",
                {
                    "lat": arguments["lat"],
                    "lon": arguments["lon"],
                    "exclude": "current,minutely,hourly,daily",
                },
            )
            alerts = data.get("alerts", [])
            if not alerts:
                result = "No active weather alerts for this location."
            else:
                lines = [f"Active alerts ({len(alerts)}):"]
                for a in alerts:
                    lines.append(
                        f"\n  [{a['event']}] from {a['sender_name']}\n"
                        f"  {a['description'][:200]}..."
                    )
                result = "\n".join(lines)

        elif name == "geocode_location":
            data = await _fetch(
                f"{BASE_URL}/geo/1.0/direct",
                {"q": arguments["query"], "limit": arguments.get("limit", 1)},
            )
            if not data:
                result = f"No location found for: {arguments['query']}"
            else:
                loc = data[0]
                result = (
                    f"Location: {loc.get('name')}, {loc.get('state', '')}, {loc.get('country')}\n"
                    f"Coordinates: lat={loc['lat']}, lon={loc['lon']}"
                )
        else:
            result = f"Unknown tool: {name}"

    except httpx.HTTPStatusError as e:
        result = f"API error {e.response.status_code}: {e.response.text}"
    except Exception as e:
        result = f"Error: {e}"

    return [TextContent(type="text", text=result)]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="weather-mcp-server",
                server_version="1.0.0",
                capabilities=app.get_capabilities(
                    notification_options=None,
                    experimental_capabilities={},
                ),
            ),
        )


if __name__ == "__main__":
    asyncio.run(main())
