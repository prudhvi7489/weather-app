# Weather App — Claude Code Concepts Demo

A CLI weather app that demonstrates every major Claude Code concept:

| Concept | Where |
|---|---|
| **Custom MCP Server** | `mcp_server/server.py` — exposes 4 weather tools |
| **Orchestrator Agent** | `agents/orchestrator.py` — routes queries to subagents |
| **Subagents** | `agents/current_agent.py`, `forecast_agent.py`, `alerts_agent.py` |
| **Reusable Skills** | `skills/` — unit converter, location parser, AI summarizer |
| **Prompt Caching** | `skills/summarizer.py`, `agents/base_agent.py` — cached system prompts |
| **Claude API (Tool Use)** | Every agent uses the Anthropic SDK with structured tool calls |
| **Claude Code Skill** | `.claude/skills/weather-report.md` |

## Architecture

```
User Query
    │
    ▼
WeatherOrchestrator  ← intent classification (Claude + cached prompt)
    │
    ├──► CurrentWeatherAgent  ──► get_current_weather MCP tool
    ├──► ForecastAgent        ──► get_forecast MCP tool
    └──► AlertsAgent          ──► geocode_location + get_weather_alerts MCP tools
                                          │
                                          ▼
                               skills/summarizer.py  (Claude Haiku + prompt cache)
                                          │
                                          ▼
                                    Rich CLI Output
```

## Setup

### 1. Install dependencies
```bash
cd weather-app
pip install -r requirements.txt
```

### 2. Set environment variables
```bash
cp .env.example .env
# Edit .env and add your API keys:
#   OPENWEATHER_API_KEY — get free key at openweathermap.org
#   ANTHROPIC_API_KEY   — get at console.anthropic.com
```

### 3. Run the CLI
```bash
# Natural language query
python cli.py ask "What's the weather in Tokyo this week?"

# Current conditions
python cli.py now London
python cli.py now "New York,US" --units imperial

# Forecast
python cli.py forecast Paris --days 5

# Weather alerts
python cli.py alerts Miami

# Full report (current + forecast + alerts + AI summary)
python cli.py full Berlin --summarize
python cli.py full "Sydney, AU" --days 5 --units imperial

# Show MCP configuration info
python cli.py mcp-info
```

## MCP Server

The MCP server (`mcp_server/server.py`) exposes 4 tools Claude can call:

| Tool | Description |
|---|---|
| `get_current_weather(city, units)` | Live conditions |
| `get_forecast(city, days, units)` | Up to 5-day forecast |
| `get_weather_alerts(lat, lon)` | Active safety alerts |
| `geocode_location(query)` | City → coordinates |

To use the MCP server with Claude Code, the config is already in `.claude/mcp_settings.json`.

## Prompt Caching

Every agent caches its system prompt with `"cache_control": {"type": "ephemeral"}`.
The summarizer reports cache hits/misses in its output so you can see it working.

## Key Files

```
weather-app/
├── cli.py                      # Entry point — Rich terminal UI
├── mcp_server/server.py        # MCP server with 4 weather tools
├── agents/
│   ├── base_agent.py           # Shared agentic tool-use loop
│   ├── orchestrator.py         # Routes queries to subagents
│   ├── current_agent.py        # Subagent: live conditions
│   ├── forecast_agent.py       # Subagent: forecasts
│   ├── alerts_agent.py         # Subagent: warnings
│   └── weather_tools.py        # Direct API calls (in-process)
├── skills/
│   ├── unit_converter.py       # Temperature, wind, pressure conversions
│   ├── location_parser.py      # City name normalization
│   └── summarizer.py           # Claude Haiku + prompt caching
└── .claude/
    ├── mcp_settings.json       # MCP server registration
    └── skills/weather-report.md  # Claude Code custom skill
```
