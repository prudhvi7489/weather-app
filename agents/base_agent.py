"""Base class shared by all weather agents."""

import os
import anthropic
from dotenv import load_dotenv

load_dotenv()


class BaseWeatherAgent:
    """
    Wraps the Anthropic client with an agentic tool-use loop.
    Subclasses define their system_prompt and available tools.
    """

    model = "claude-haiku-4-5-20251001"
    max_tokens = 1024

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY", ""))
        self.tools: list[dict] = []
        self.system_prompt: str = "You are a helpful weather assistant."

    def _build_system_block(self) -> list[dict]:
        """Return system prompt as a cached content block."""
        return [
            {
                "type": "text",
                "text": self.system_prompt,
                "cache_control": {"type": "ephemeral"},
            }
        ]

    def run(self, user_message: str, tool_handler=None) -> str:
        """
        Agentic loop: send message → if Claude calls a tool, execute it and
        continue → repeat until Claude returns a final text response.

        `tool_handler(tool_name, tool_input) -> str` must be supplied by subclass.
        """
        messages = [{"role": "user", "content": user_message}]

        while True:
            kwargs = dict(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self._build_system_block(),
                messages=messages,
            )
            if self.tools:
                kwargs["tools"] = self.tools

            response = self.client.messages.create(**kwargs)

            # Collect any tool calls in this response
            tool_uses = [b for b in response.content if b.type == "tool_use"]

            if not tool_uses or response.stop_reason == "end_turn":
                # Final answer — extract all text blocks
                texts = [b.text for b in response.content if b.type == "text"]
                return "\n".join(texts).strip()

            # Append assistant message with tool calls
            messages.append({"role": "assistant", "content": response.content})

            # Execute each tool and collect results
            tool_results = []
            for tu in tool_uses:
                if tool_handler:
                    result = tool_handler(tu.name, tu.input)
                else:
                    result = f"[No tool handler for {tu.name}]"
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": tu.id,
                        "content": result,
                    }
                )

            messages.append({"role": "user", "content": tool_results})
