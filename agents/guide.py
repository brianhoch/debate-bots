"""Reader's guide agent — produces a plain-English companion to the debate transcript."""

from agent import get_client


GUIDE_SYSTEM_PROMPT = """You are writing a short companion guide to a philosophical debate for readers who are curious about philosophy, theology, and religion but are not academic specialists. Your job is to make the debate accessible and interesting — not to take sides.

Write with clarity and warmth. Avoid jargon unless you define it immediately. Your goal is to help a curious reader understand what the debate was really about, what happened, and why it matters."""


def write_readers_guide(transcript_text: str, topic: str, model: str = "claude-sonnet-4-6") -> str:
    """
    Generate a plain-English reader's guide for the debate transcript.
    Returns the guide as a markdown string.
    """
    client = get_client()

    user_message = (
        f"Here is the transcript of a debate on the topic: \"{topic}\"\n\n"
        f"{transcript_text}\n\n"
        "Write a reader's guide to this debate in approximately 400 words. Structure it as follows:\n\n"
        "**What this debate was really about** (2–3 sentences): Strip away the technical language "
        "and say, in plain English, what the two sides fundamentally disagree on.\n\n"
        "**The key exchanges** (2–3 short paragraphs): Identify the 2–3 moments where the debate "
        "turned or got most interesting. Describe what happened and why it mattered, as if "
        "explaining it to a smart friend who wasn't in the room.\n\n"
        "**Each side's strongest moment** (one paragraph each): What was the single best point "
        "each debater made? Why was it effective?\n\n"
        "**What remains genuinely open** (2–3 sentences): What questions did this debate raise "
        "that neither side fully resolved? Why are these questions hard?\n\n"
        "Do not use markdown headers — write in flowing, readable prose under the bold labels above. "
        "Use plain English throughout. Define any technical term you must use."
    )

    response = client.messages.create(
        model=model,
        max_tokens=1024,
        system=GUIDE_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    for block in response.content:
        if hasattr(block, "type") and block.type == "text":
            return block.text

    return ""
