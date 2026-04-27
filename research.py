"""
Pre-debate topic research — fetches a neutral scholarly brief from academic
sources (Stanford Encyclopedia of Philosophy, PhilPapers) and returns it as
a string for injection into both agents' system prompts.

The same brief is given to both agents, guaranteeing equal access to equally
reputable source material regardless of the debate topic.
"""

from agent import get_client
from tools import WEB_SEARCH_TOOL

_RESEARCHER_SYSTEM_PROMPT = """You are a neutral academic research assistant preparing a background brief for a formal philosophical debate. You have no stake in the outcome and no advocacy position. Your only job is to surface the strongest scholarly treatment of both sides of the question.

Use web search to find material from academically reputable sources. Prioritise:
1. Stanford Encyclopedia of Philosophy (plato.stanford.edu) — the gold standard for philosophy reference
2. PhilPapers (philpapers.org) — peer-reviewed philosophy bibliography
3. Internet Encyclopedia of Philosophy (iep.utm.edu)
4. Peer-reviewed journal articles where directly relevant

Do not use popular blogs, news articles, or advocacy sites of any kind."""


def research_topic(topic: str, model: str = "claude-sonnet-4-6") -> str:
    """
    Research the debate topic against scholarly sources and return a structured
    brief suitable for injection into both agents' system prompts.

    Runs 2–4 web searches, synthesises the results, and returns a markdown
    string (~400–600 words) covering key positions, core terminology, and
    the main scholars on each side.
    """
    client = get_client()

    user_message = (
        f'Prepare a scholarly background brief for a philosophical debate on this topic: "{topic}"\n\n'
        "Search for the best academic sources — prioritise the Stanford Encyclopedia of Philosophy "
        "and PhilPapers. Run 2–3 targeted searches, then write the brief.\n\n"
        "Structure your brief as follows (use these exact bold labels, write in prose):\n\n"
        "**The core question** — In one or two sentences, what is the central philosophical "
        "disagreement? What would settling it require?\n\n"
        "**Key positions and their defenders** — Who are the most prominent scholarly advocates "
        "on each side? Name specific philosophers and their primary works or arguments.\n\n"
        "**The strongest arguments on each side** — For each position, what is the single most "
        "compelling argument in the current literature? Summarise each in 2–3 sentences with "
        "numbered premises where possible.\n\n"
        "**Core terminology** — Define 4–6 technical terms that will likely appear in this debate "
        "and that both sides need to use precisely (e.g. modal reasoning, Bayes factor, "
        "a se existence). Keep definitions concise.\n\n"
        "**Recent scholarship** — Note any significant papers, books, or developments from the "
        "last 10 years that a well-prepared debater on either side should know about.\n\n"
        "Be specific: names, titles, years. Do not hedge or editorialize. Do not favour either side."
    )

    messages = [{"role": "user", "content": user_message}]

    for _ in range(6):  # max tool iterations
        response = client.messages.create(
            model=model,
            max_tokens=1500,
            system=_RESEARCHER_SYSTEM_PROMPT,
            tools=[WEB_SEARCH_TOOL],
            messages=messages,
        )

        if response.stop_reason == "end_turn":
            parts = []
            for block in response.content:
                if hasattr(block, "type") and block.type == "text":
                    parts.append(block.text)
            return "\n".join(parts).strip()

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            # Server-side web search is handled by the API automatically;
            # no client-side tool_result needed — just continue the loop.
            continue

        # Unexpected stop — return whatever text is present
        parts = []
        for block in response.content:
            if hasattr(block, "type") and block.type == "text":
                parts.append(block.text)
        return "\n".join(parts).strip()

    return "[Research agent reached maximum iterations without producing a brief.]"
