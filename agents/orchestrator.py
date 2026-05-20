"""
Orchestrator Agent — routes natural-language weather queries to the right subagents.

This is the top-level agent the CLI talks to. It:
1. Parses the user's intent (current / forecast / alerts / full report)
2. Spins up the appropriate subagents in sequence
3. Combines their outputs into a final answer
4. Optionally runs the Summarizer skill for a one-liner overview
"""

import os
import re
import anthropic
from dotenv import load_dotenv

from .current_agent import CurrentWeatherAgent
from .forecast_agent import ForecastAgent
from .alerts_agent import AlertsAgent
from skills.location_parser import normalize_city, extract_country_code, build_owm_query

load_dotenv()


# --- Intent classification ---------------------------------------------------

_INTENT_TOOL = {
    "name": "route_weather_query",
    "description": "Classify a weather query into city + required data types.",
    "input_schema": {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "The city the user is asking about",
            },
            "needs_current": {
                "type": "boolean",
                "description": "True if current conditions are needed",
            },
            "needs_forecast": {
                "type": "boolean",
                "description": "True if a multi-day forecast is needed",
            },
            "needs_alerts": {
                "type": "boolean",
                "description": "True if the user wants to know about weather warnings",
            },
            "forecast_days": {
                "type": "integer",
                "default": 3,
                "description": "How many forecast days were requested (1-5)",
            },
            "units": {
                "type": "string",
                "enum": ["metric", "imperial"],
                "default": "metric",
                "description": "Temperature units",
            },
        },
        "required": ["city", "needs_current", "needs_forecast", "needs_alerts"],
    },
}

_ROUTER_SYSTEM = """You are a query router for a weather application.
Your only job is to call the route_weather_query tool to classify the user's request.
Extract: the city name, which data types are needed (current/forecast/alerts),
how many forecast days, and whether they want metric or imperial units.
When in doubt about data type, set needs_current=true.
Always call the tool — never reply with plain text."""


class WeatherOrchestrator:
    """
    Top-level orchestrator. Delegates to subagents based on intent classification.
    Uses Claude with prompt caching for the routing step.
    """

    def __init__(self, on_status=None):
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))
        # on_status(msg) is called with progress updates for the CLI to display
        self.on_status = on_status or (lambda msg: None)

    def _classify_intent(self, query: str) -> dict:
        """Use Claude to extract city + intent from a natural-language query."""
        response = self.client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=256,
            system=[
                {
                    "type": "text",
                    "text": _ROUTER_SYSTEM,
                    "cache_control": {"type": "ephemeral"},  # Cache router prompt
                }
            ],
            tools=[_INTENT_TOOL],
            tool_choice={"type": "any"},
            messages=[{"role": "user", "content": query}],
        )
        for block in response.content:
            if block.type == "tool_use" and block.name == "route_weather_query":
                return block.input
        # Fallback: try to extract city with regex
        match = re.search(r"(?:in|for|at)\s+([A-Za-z\s,]+?)(?:\?|$|\s+(?:today|tomorrow|this week))", query, re.I)
        city = match.group(1).strip() if match else query
        return {
            "city": city,
            "needs_current": True,
            "needs_forecast": False,
            "needs_alerts": False,
            "forecast_days": 3,
            "units": "metric",
        }

    def answer(self, query: str) -> dict:
        """
        Main entry point. Returns a dict with keys:
          city, current, forecast, alerts, intent
        """
        self.on_status("Classifying your query...")
        intent = self._classify_intent(query)

        raw_city = intent.get("city", query)
        city_name, country = extract_country_code(raw_city)
        city_name = normalize_city(city_name)
        owm_city = build_owm_query(city_name, country)

        units = intent.get("units", "metric")
        result = {
            "city": owm_city,
            "intent": intent,
            "current": None,
            "forecast": None,
            "alerts": None,
        }

        # Dispatch subagents based on intent
        if intent.get("needs_current", True):
            self.on_status(f"Fetching current conditions for {owm_city}...")
            result["current"] = CurrentWeatherAgent().fetch(owm_city, units)

        if intent.get("needs_forecast"):
            days = int(intent.get("forecast_days", 3))
            self.on_status(f"Fetching {days}-day forecast for {owm_city}...")
            result["forecast"] = ForecastAgent().fetch(owm_city, days, units)

        if intent.get("needs_alerts"):
            self.on_status(f"Checking weather alerts for {owm_city}...")
            result["alerts"] = AlertsAgent().fetch(owm_city)

        return result
