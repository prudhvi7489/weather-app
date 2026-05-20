"""Subagent: fetches and interprets multi-day forecasts."""

from .base_agent import BaseWeatherAgent
from .weather_tools import get_forecast


FORECAST_TOOL = {
    "name": "get_forecast",
    "description": "Fetch a multi-day weather forecast for a city.",
    "input_schema": {
        "type": "object",
        "properties": {
            "city": {"type": "string"},
            "days": {"type": "integer", "minimum": 1, "maximum": 5, "default": 3},
            "units": {"type": "string", "enum": ["metric", "imperial"], "default": "metric"},
        },
        "required": ["city"],
    },
}


class ForecastAgent(BaseWeatherAgent):
    """Subagent specializing in weather forecasts."""

    def __init__(self):
        super().__init__()
        self.system_prompt = (
            "You are a meteorologist specializing in weather forecasting. "
            "Use the get_forecast tool to retrieve forecast data, "
            "then explain the week ahead in plain language: "
            "highlight temperature trends, any rain/storm days, "
            "and the best day of the period. Keep it under 80 words."
        )
        self.tools = [FORECAST_TOOL]

    def fetch(self, city: str, days: int = 3, units: str = "metric") -> str:
        def handle_tool(name: str, inputs: dict) -> str:
            return get_forecast(inputs["city"], inputs.get("days", days), inputs.get("units", units))

        return self.run(
            f"Provide a {days}-day forecast for {city} in {units} units.",
            tool_handler=handle_tool,
        )
