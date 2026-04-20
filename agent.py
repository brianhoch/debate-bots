"""Core debate turn runner with stateful message history."""

import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

_client = None


def get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    return _client


def _extract_text(content: list) -> str:
    """Extract text from a response content block list."""
    parts = []
    for block in content:
        if hasattr(block, "type") and block.type == "text":
            parts.append(block.text)
    return "\n".join(parts).strip()


def _build_tool_result(tool_use_block) -> dict:
    """Build a tool_result content block from a tool_use block."""
    # For server-side web search, the API handles execution internally.
    # This path is only reached for client-side tools (currently none).
    return {
        "type": "tool_result",
        "tool_use_id": tool_use_block.id,
        "content": "Tool not implemented client-side.",
    }


def run_debate_turn(
    system_prompt: str,
    user_message: str,
    messages: list,
    tools: list,
    model: str,
    max_tokens: int = 2048,
    max_tool_iterations: int = 5,
) -> str:
    """
    Execute one debate turn, mutating `messages` in place.

    Each agent maintains its own persistent `messages` list across the full
    debate. The opponent's last response is passed as `user_message` and
    appended here; the agent's reply is appended as an assistant message.

    Returns the agent's text response.
    """
    client = get_client()

    # Append the incoming user message
    messages.append({"role": "user", "content": user_message})

    for _ in range(max_tool_iterations):
        kwargs = {
            "model": model,
            "max_tokens": max_tokens,
            "system": [
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            "messages": messages,
        }
        if tools:
            kwargs["tools"] = tools

        response = client.messages.create(**kwargs)

        if response.stop_reason == "end_turn":
            messages.append({"role": "assistant", "content": response.content})
            return _extract_text(response.content)

        if response.stop_reason == "tool_use":
            # Append assistant's tool-use message
            messages.append({"role": "assistant", "content": response.content})

            # Build tool results for any client-side tools
            tool_results = []
            for block in response.content:
                if hasattr(block, "type") and block.type == "tool_use":
                    tool_results.append(_build_tool_result(block))

            if tool_results:
                messages.append({"role": "user", "content": tool_results})
            # If no client-side results (server-side search handled by API),
            # the next iteration will continue with the updated messages.
            continue

        # Unexpected stop reason — return whatever text we have
        messages.append({"role": "assistant", "content": response.content})
        return _extract_text(response.content)

    return "[Agent reached maximum tool iterations without producing a response.]"
