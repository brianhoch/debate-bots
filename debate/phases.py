"""Phase-specific user message builders."""

from typing import Literal

Speaker = Literal["theist", "skeptic"]
Phase = Literal["opening", "cross_exam", "rebuttal", "closing"]

_SPEAKER_LABELS = {
    "theist": "The Theist Apologist",
    "skeptic": "The Skeptic/Naturalist",
}

_OPPONENT = {
    "theist": "skeptic",
    "skeptic": "theist",
}


def build_user_message(
    phase: Phase,
    speaker: Speaker,
    topic: str,
    opponent_last_turn: str | None = None,
    round_num: int = 1,
) -> str:
    """Return the user-role prompt for a given debate phase and speaker."""

    opponent_label = _SPEAKER_LABELS[_OPPONENT[speaker]]

    if phase == "opening":
        return (
            f"DEBATE TOPIC: {topic}\n\n"
            "Present your opening argument. Structure it as follows:\n\n"
            "1. Your core thesis (1–2 sentences stating your position clearly)\n\n"
            "2. Your three strongest arguments. For each, use numbered premises:\n"
            "   P1: ...\n"
            "   P2: ...\n"
            "   C:  Therefore, ...\n"
            "   (Include at least one named scholar or publication per argument.)\n\n"
            "3. Pre-empt the single strongest objection you anticipate: briefly state "
            "the objection and your initial response.\n\n"
            "You may use web search to verify specific citations or locate a recent "
            "publication that strengthens a key claim."
        )

    if phase == "cross_exam":
        return (
            f"[CROSS-EXAMINATION ROUND {round_num}]\n\n"
            f"{opponent_label} just argued:\n\n"
            f"---\n{opponent_last_turn}\n---\n\n"
            "STAKE-SETTER: Before your steelman, open with one plain-English sentence "
            "(no jargon) naming the central question this exchange turns on. "
            "Example: 'The real question here is whether the order we observe in the "
            "universe is more surprising if no one designed it than if someone did.'\n\n"
            "STEELMAN REQUIREMENT: Begin your response with 'Steelman:' and present "
            "the strongest possible version of your opponent's argument above — the "
            "interpretation most charitable and most forceful to them (2–3 sentences). "
            "Show that you genuinely understand the best form of what they're claiming.\n\n"
            "Then provide your rebuttal:\n"
            "- Identify the specific premise(s) in their argument you dispute\n"
            "- State your counter-argument using numbered premises (P1, P2 → C)\n"
            "- Cite at least one named scholar or source\n"
            "- Use at least one concrete analogy or real-world example to make your "
            "central point accessible to a non-specialist reader\n"
            "- Advance your own positive case — don't only rebut, also press your "
            "strongest remaining argument\n\n"
            "You may use web search to verify a specific scholarly claim or find a "
            "recent publication relevant to the crux of this exchange.\n\n"
            "FORMAT: Write in flowing paragraphs. Do not use markdown headers or "
            "section labels. Keep your total response under 450 words."
        )

    if phase == "rebuttal":
        return (
            "[FINAL REBUTTAL]\n\n"
            "You have heard all the cross-examination arguments. Now deliver your "
            "final rebuttal. Address the THREE most serious challenges raised against "
            "your position during this debate. For each challenge:\n\n"
            "1. State the challenge precisely (in your opponent's strongest form)\n"
            "2. Explain why it fails or is less decisive than it appears\n"
            "3. Show how your overall case remains standing despite it\n\n"
            "Be direct and specific. Do not introduce entirely new arguments — "
            "consolidate and defend what has been established.\n\n"
            "FORMAT: Write in flowing paragraphs. Do not use markdown headers or "
            "section labels. Keep your total response under 500 words."
        )

    if phase == "closing":
        return (
            "[CLOSING STATEMENT]\n\n"
            "Deliver your closing statement. This is your final word to the audience "
            "and your opponent. Address:\n\n"
            "1. What has been established in this debate — what claims did you "
            "successfully defend or refute?\n"
            "2. Where were the arguments closest or most contested?\n"
            "3. Be honest: acknowledge the single strongest point made against your "
            "position, and explain why it does not ultimately defeat your case.\n"
            "4. Why should a thoughtful, neutral observer find your position more "
            "intellectually compelling than your opponent's?\n\n"
            "Aim for rhetorical power as well as logical rigor. This is your chance "
            "to persuade."
        )

    raise ValueError(f"Unknown phase: {phase}")
