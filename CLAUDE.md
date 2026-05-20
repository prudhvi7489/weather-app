# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Environment

- **Python**: 3.12+ via pyenv (`~/.pyenv/versions/3.12.10`). The system Python is 3.9 — always use the pyenv Python.
- **Type hints**: Use `Optional[X]` from `typing` for nullable types — do not use `X | None` syntax (keeps 3.9 import compatibility for the skills layer).
- **Dependencies**: `pip install -r requirements.txt` from the project root.
- **Env vars**: Copy `.env.example` to `.env` and fill in `OPENWEATHER_API_KEY` and `ANTHROPIC_API_KEY`.

## Running the CLI

```bash
python3 cli.py ask "What's the weather in Tokyo this week?"
python3 cli.py now London
python3 cli.py now "New York,US" --units imperial
python3 cli.py forecast Paris --days 5
python3 cli.py alerts Miami
python3 cli.py full Berlin --summarize
python3 cli.py mcp-info   # show MCP server tool list and config snippet
```

## Architecture

The app has three layers that talk to each other in one direction:

```
CLI (cli.py)
  └── WeatherOrchestrator (agents/orchestrator.py)
        ├── CurrentWeatherAgent  (agents/current_agent.py)
        ├── ForecastAgent        (agents/forecast_agent.py)
        └── AlertsAgent          (agents/alerts_agent.py)
              └── weather_tools.py  ← direct sync httpx calls to OpenWeatherMap
                    + skills/       ← pure utility functions, no API calls
```

**MCP server** (`mcp_server/server.py`) is a separate process registered in `.claude/mcp_settings.json`. It mirrors the same 4 OpenWeatherMap endpoints as `weather_tools.py` but exposes them as MCP tools for Claude Code to call directly. The agents use `weather_tools.py` (in-process, sync); the MCP server is for Claude Code's own tool-use context.

### Agent pattern

All agents extend `BaseWeatherAgent` (`agents/base_agent.py`), which runs the Anthropic SDK tool-use loop:
- Send message → collect `tool_use` blocks → call `tool_handler(name, inputs)` → append `tool_result` → repeat until `end_turn`.
- Every agent caches its system prompt with `"cache_control": {"type": "ephemeral"}`.
- Model is `claude-haiku-4-5-20251001` across all agents for cost/speed.

### Orchestrator flow

`WeatherOrchestrator.answer(query)` does two things:
1. **Intent classification** — calls Claude with a forced tool call (`route_weather_query`) to extract `city`, `needs_current`, `needs_forecast`, `needs_alerts`, `forecast_days`, `units`.
2. **Subagent dispatch** — instantiates and calls only the subagents the intent requires, in sequence.

The `on_status` callback is how the orchestrator reports progress to the CLI for display.

### AlertsAgent two-step pattern

`AlertsAgent` is the only agent that chains two tools internally: it calls `geocode_location` first, parses `lat=X, lon=Y` out of the returned string via regex into a `_coords` closure dict, then passes those to `get_weather_alerts`. If you change the geocode return format, update that regex in `alerts_agent.py:54`.

### Skills

`skills/` contains pure functions with no side effects:
- `unit_converter.py` — temperature, wind speed, pressure, UV index conversions
- `location_parser.py` — normalizes city strings, splits `"City, CC"` country codes, detects coordinate pairs
- `summarizer.py` — calls Claude Haiku with a cached system prompt; reports cache hit/miss in its return value

### MCP server

`mcp_server/server.py` requires `mcp>=1.0.0` (Python 3.10+). It uses `stdio_server` transport — Claude Code spawns it as a subprocess. The `get_weather_alerts` tool uses the One Call API 3.0 endpoint which requires a paid OWM subscription; the other three tools use free-tier endpoints.
