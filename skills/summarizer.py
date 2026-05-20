"""
Reusable skill: generate natural-language weather summaries using Claude API
with prompt caching for efficiency.
"""

import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

# Singleton client — reused across calls so the cache stays warm
_client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))

# The system prompt is cached — this block is sent once and reused across calls
# saving tokens on repeated summarization requests.
_SYSTEM_PROMPT = """You are a friendly, concise weather assistant.
When given raw weather data, produce a 2-3 sentence plain-English summary that:
- Leads with the most important condition (extreme heat, storm, clear skies, etc.)
- Mentions temperature, wind, and any notable alerts
- Ends with a brief practical tip (e.g., "Bring an umbrella", "Great day for a run")
Keep it conversational and under 60 words."""


def summarize_weather(raw_weather_text: str, context: str = "") -> str:
    """
    Call Claude with prompt caching on the system prompt.
    `raw_weather_text` is the structured data from the MCP tools.
    `context` is optional extra info (e.g. "user is planning an outdoor event").
    """
    user_content = raw_weather_text
    if context:
        user_content = f"Context: {context}\n\n{raw_weather_text}"

    response = _client.messages.create(
        model="claude-haiku-4-5-20251001",  # Fast, cheap model for summarization
        max_tokens=150,
        system=[
            {
                "type": "text",
                "text": _SYSTEM_PROMPT,
                # Cache the system prompt — reused on repeated calls
                "cache_control": {"type": "ephemeral"},
            }
        ],
        messages=[{"role": "user", "content": user_content}],
    )

    usage = response.usage
    cache_info = ""
    if hasattr(usage, "cache_read_input_tokens") and usage.cache_read_input_tokens:
        cache_info = f" [cache hit: {usage.cache_read_input_tokens} tokens saved]"
    elif hasattr(usage, "cache_creation_input_tokens") and usage.cache_creation_input_tokens:
        cache_info = f" [cache created: {usage.cache_creation_input_tokens} tokens cached]"

    return response.content[0].text + (f"\n\n_{cache_info.strip()}_" if cache_info else "")
