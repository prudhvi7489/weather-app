"""Subagent: checks for active weather alerts at a location."""

from .base_agent import BaseWeatherAgent
from .weather_tools import geocode_location, get_weather_alerts


GEOCODE_TOOL = {
    "name": "geocode_location",
    "description": "Convert a city name to lat/lon coordinates.",
    "input_schema": {
        "type": "object",
        "properties": {"query": {"type": "string"}},
        "required": ["query"],
    },
}

ALERTS_TOOL = {
    "name": "get_weather_alerts",
    "description": "Fetch active weather alerts for lat/lon coordinates.",
    "input_schema": {
        "type": "object",
        "properties": {
            "lat": {"type": "number"},
            "lon": {"type": "number"},
        },
        "required": ["lat", "lon"],
    },
}


class AlertsAgent(BaseWeatherAgent):
    """Subagent that checks for weather warnings and alerts."""

    def __init__(self):
        super().__init__()
        self.system_prompt = (
            "You are a weather safety specialist. "
            "First use geocode_location to get coordinates, "
            "then use get_weather_alerts to check for active warnings. "
            "If there are alerts, clearly state the hazard, severity, and recommended action. "
            "If none, reassure the user it's clear. Be direct and safety-focused."
        )
        self.tools = [GEOCODE_TOOL, ALERTS_TOOL]

    def fetch(self, city: str) -> str:
        # Parse coordinates out of geocode result for the tool handler
        _coords: dict = {}

        def handle_tool(name: str, inputs: dict) -> str:
            if name == "geocode_location":
                result = geocode_location(inputs["query"])
                # Extract lat/lon from result string for subsequent alert call
                import re
                match = re.search(r"lat=(-?\d+\.?\d*), lon=(-?\d+\.?\d*)", result)
                if match:
                    _coords["lat"] = float(match.group(1))
                    _coords["lon"] = float(match.group(2))
                return result
            elif name == "get_weather_alerts":
                lat = inputs.get("lat", _coords.get("lat", 0))
                lon = inputs.get("lon", _coords.get("lon", 0))
                return get_weather_alerts(lat, lon)
            return f"Unknown tool: {name}"

        return self.run(
            f"Check for active weather alerts in {city}.",
            tool_handler=handle_tool,
        )
