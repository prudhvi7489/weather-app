"""Subagent: fetches and interprets current weather conditions."""

from .base_agent import BaseWeatherAgent
from .weather_tools import get_current_weather


CURRENT_TOOL = {
    "name": "get_current_weather",
    "description": "Fetch real-time weather conditions for a city.",
    "input_schema": {
        "type": "object",
        "properties": {
            "city": {"type": "string"},
            "units": {"type": "string", "enum": ["metric", "imperial"], "default": "metric"},
        },
        "required": ["city"],
    },
}


class CurrentWeatherAgent(BaseWeatherAgent):
    """Subagent specializing in current weather conditions."""

    def __init__(self):
        super().__init__()
        self.system_prompt = (
            "You are a weather specialist focused on current conditions. "
            "Use the get_current_weather tool to retrieve live data, "
            "then summarize it clearly: lead with the main condition, "
            "mention temperature and wind, and note anything unusual. "
            "Be concise — 3-4 sentences max."
        )
        self.tools = [CURRENT_TOOL]

    def fetch(self, city: str, units: str = "metric") -> str:
        def handle_tool(name: str, inputs: dict) -> str:
            return get_current_weather(inputs["city"], inputs.get("units", units))

        return self.run(
            f"Get current weather for {city} in {units} units.",
            tool_handler=handle_tool,
        )
