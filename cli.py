"""
Weather CLI — powered by Claude agents, MCP tools, and the Anthropic SDK.

Usage:
  python cli.py ask "What's the weather in Tokyo this week?"
  python cli.py now London --units imperial
  python cli.py forecast Paris --days 5
  python cli.py alerts "New York, US"
  python cli.py full "Berlin, DE"
"""

import sys
import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.spinner import Spinner
from rich.live import Live
from rich import box

console = Console()


def _status_panel(msg: str) -> Panel:
    return Panel(f"[cyan]{msg}[/cyan]", box=box.SIMPLE)


def _print_result(result: dict, summarize: bool = False):
    """Render orchestrator result dict using Rich."""
    city = result.get("city", "Unknown")

    console.print()
    console.rule(f"[bold yellow]Weather Report: {city}[/bold yellow]")

    if result.get("current"):
        console.print(Panel(
            Text(result["current"], style="white"),
            title="[bold green]Current Conditions[/bold green]",
            border_style="green",
            padding=(1, 2),
        ))

    if result.get("forecast"):
        console.print(Panel(
            Text(result["forecast"], style="white"),
            title="[bold blue]Forecast[/bold blue]",
            border_style="blue",
            padding=(1, 2),
        ))

    if result.get("alerts"):
        style = "red" if "Active" in result["alerts"] else "dim"
        console.print(Panel(
            Text(result["alerts"], style=style),
            title="[bold red]Alerts & Warnings[/bold red]",
            border_style=style,
            padding=(1, 2),
        ))

    if summarize:
        combined = "\n\n".join(
            v for v in [result.get("current"), result.get("forecast"), result.get("alerts")]
            if v
        )
        if combined:
            try:
                from skills.summarizer import summarize_weather
                console.print("[dim]Generating AI summary (with prompt caching)...[/dim]")
                summary = summarize_weather(combined)
                console.print(Panel(
                    Text(summary, style="italic"),
                    title="[bold magenta]AI Summary[/bold magenta]",
                    border_style="magenta",
                    padding=(1, 2),
                ))
            except Exception as e:
                console.print(f"[dim]Summary unavailable: {e}[/dim]")

    console.print()


def _run_orchestrator(query: str, **kwargs):
    """Run the orchestrator with a live status spinner."""
    from agents.orchestrator import WeatherOrchestrator

    status_msgs = []

    def on_status(msg: str):
        status_msgs.append(msg)
        console.print(f"  [dim cyan]→ {msg}[/dim cyan]")

    orchestrator = WeatherOrchestrator(on_status=on_status)
    return orchestrator.answer(query)


# ── CLI commands ────────────────────────────────────────────────────────────


@click.group()
def cli():
    """Weather CLI powered by Claude agents and MCP tools."""


@cli.command()
@click.argument("query")
@click.option("--summarize", "-s", is_flag=True, help="Add an AI-generated summary")
def ask(query: str, summarize: bool):
    """Ask a natural-language weather question.

    \b
    Examples:
      python cli.py ask "What's the weather in Tokyo?"
      python cli.py ask "Will it rain in Paris this week?" --summarize
      python cli.py ask "Any storm warnings for Miami?"
    """
    console.print(Panel(
        f'[bold]Query:[/bold] "{query}"',
        title="[bold yellow]Weather Assistant[/bold yellow]",
        border_style="yellow",
    ))
    result = _run_orchestrator(query)
    _print_result(result, summarize=summarize)


@cli.command()
@click.argument("city")
@click.option("--units", "-u", default="metric", type=click.Choice(["metric", "imperial"]), show_default=True)
@click.option("--summarize", "-s", is_flag=True)
def now(city: str, units: str, summarize: bool):
    """Get current weather for a city.

    \b
    Examples:
      python cli.py now London
      python cli.py now "New York,US" --units imperial
    """
    result = _run_orchestrator(f"Current weather in {city}", )
    result["forecast"] = None
    result["alerts"] = None
    _print_result(result, summarize=summarize)


@cli.command()
@click.argument("city")
@click.option("--days", "-d", default=3, type=click.IntRange(1, 5), show_default=True)
@click.option("--units", "-u", default="metric", type=click.Choice(["metric", "imperial"]), show_default=True)
@click.option("--summarize", "-s", is_flag=True)
def forecast(city: str, days: int, units: str, summarize: bool):
    """Get a multi-day forecast for a city.

    \b
    Examples:
      python cli.py forecast Paris --days 5
      python cli.py forecast Tokyo --units imperial --summarize
    """
    from agents.forecast_agent import ForecastAgent
    console.print(f"[dim cyan]→ Fetching {days}-day forecast for {city}...[/dim cyan]")
    agent = ForecastAgent()
    text = agent.fetch(city, days, units)
    result = {"city": city, "intent": {}, "current": None, "forecast": text, "alerts": None}
    _print_result(result, summarize=summarize)


@cli.command()
@click.argument("city")
def alerts(city: str):
    """Check for active weather alerts in a city.

    \b
    Examples:
      python cli.py alerts Miami
      python cli.py alerts "Houston, US"
    """
    from agents.alerts_agent import AlertsAgent
    console.print(f"[dim cyan]→ Checking alerts for {city}...[/dim cyan]")
    agent = AlertsAgent()
    text = agent.fetch(city)
    result = {"city": city, "intent": {}, "current": None, "forecast": None, "alerts": text}
    _print_result(result)


@cli.command()
@click.argument("city")
@click.option("--days", "-d", default=3, type=click.IntRange(1, 5), show_default=True)
@click.option("--units", "-u", default="metric", type=click.Choice(["metric", "imperial"]), show_default=True)
@click.option("--summarize", "-s", is_flag=True, default=True, show_default=True)
def full(city: str, days: int, units: str, summarize: bool):
    """Full weather report: current + forecast + alerts + AI summary.

    \b
    Examples:
      python cli.py full Berlin
      python cli.py full "Sydney, AU" --days 5 --units imperial
    """
    from agents.current_agent import CurrentWeatherAgent
    from agents.forecast_agent import ForecastAgent
    from agents.alerts_agent import AlertsAgent

    console.print(Panel(
        f"[bold]Full report for:[/bold] {city}",
        title="[bold yellow]Weather Assistant[/bold yellow]",
        border_style="yellow",
    ))

    console.print("[dim cyan]→ Fetching current conditions...[/dim cyan]")
    current = CurrentWeatherAgent().fetch(city, units)

    console.print(f"[dim cyan]→ Fetching {days}-day forecast...[/dim cyan]")
    fc = ForecastAgent().fetch(city, days, units)

    console.print("[dim cyan]→ Checking alerts...[/dim cyan]")
    al = AlertsAgent().fetch(city)

    result = {"city": city, "intent": {}, "current": current, "forecast": fc, "alerts": al}
    _print_result(result, summarize=summarize)


@cli.command()
def mcp_info():
    """Show MCP server configuration for Claude Code."""
    table = Table(title="MCP Server: weather-mcp-server", box=box.ROUNDED)
    table.add_column("Tool", style="cyan")
    table.add_column("Description", style="white")
    table.add_row("get_current_weather", "Live weather conditions for a city")
    table.add_row("get_forecast", "Multi-day forecast (up to 5 days)")
    table.add_row("get_weather_alerts", "Active warnings by lat/lon")
    table.add_row("geocode_location", "Convert city name to coordinates")
    console.print(table)
    console.print(
        Panel(
            "Add to [bold].claude/mcp_settings.json[/bold]:\n\n"
            '{\n  "weather": {\n    "command": "python",\n'
            '    "args": ["mcp_server/server.py"],\n'
            '    "env": {"OPENWEATHER_API_KEY": "your_key"}\n  }\n}',
            title="[bold]Claude Code MCP Config[/bold]",
            border_style="yellow",
        )
    )


if __name__ == "__main__":
    cli()
