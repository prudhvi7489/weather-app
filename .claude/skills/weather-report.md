# Weather Report Skill

A Claude Code skill that runs a full weather analysis for a given city using the weather MCP server.

## Trigger

Use this skill when the user asks for a weather report, current conditions, forecast, or alerts for any city.

## Steps

1. Call `get_current_weather` MCP tool for live conditions
2. Call `get_forecast` MCP tool for the 5-day outlook
3. Call `geocode_location` then `get_weather_alerts` for safety info
4. Synthesize all data into a structured, readable report

## Output Format

```
## Weather Report: {City}

**Current:** {condition}, {temp}°C, humidity {h}%, wind {w} m/s
**Forecast:** {brief day-by-day summary}
**Alerts:** {alert status}
**Recommendation:** {one-line practical tip}
```

## Notes
- Always use metric units unless the user specifies imperial
- Highlight any alerts prominently at the top if they exist
- Keep the report under 200 words
