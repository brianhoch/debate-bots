"""Debate orchestrator — sequences phases and manages agent state."""

import random

from debate.models import DebateConfig, Transcript, Turn
from debate.phases import build_user_message
from debate.transcript import build_transcript_text, print_turn, print_judge_result, save_transcript
from agents.theist import build_system_prompt as theist_prompt
from agents.skeptic import build_system_prompt as skeptic_prompt
from agents.judge import judge_debate
from agents.guide import write_readers_guide
from research import research_topic
from agent import run_debate_turn
from tools import DEBATE_TOOLS, NO_TOOLS


def _run_turn(
    phase: str,
    speaker: str,
    round_num: int,
    topic: str,
    opponent_last_turn: str | None,
    messages: list,
    system_prompt: str,
    model: str,
    max_tokens: int,
    tools: list,
    transcript: Transcript,
) -> str:
    """Execute one agent turn, append to transcript, print, and return content."""
    user_msg = build_user_message(
        phase=phase,
        speaker=speaker,
        topic=topic,
        opponent_last_turn=opponent_last_turn,
        round_num=round_num,
    )

    content = run_debate_turn(
        system_prompt=system_prompt,
        user_message=user_msg,
        messages=messages,
        tools=tools,
        model=model,
        max_tokens=max_tokens,
    )

    turn = Turn(phase=phase, round_num=round_num, speaker=speaker, content=content)
    transcript.turns.append(turn)
    print_turn(turn)
    return content


def run_debate(config: DebateConfig) -> Transcript:
    """
    Run a full debate according to config. Returns the completed Transcript.

    Flow:
    1. Build system prompts (injects knowledge bases)
    2. Opening statements (randomized speaker order)
    3. Cross-examination (N rounds: challenger alternates each round, starting side randomized)
    4. Final rebuttals (randomized speaker order)
    5. Closing statements (randomized speaker order)
    6. Judge (optional)
    7. Save transcript
    """
    transcript = Transcript(config=config)
    tools = DEBATE_TOOLS if config.enable_web_search else NO_TOOLS

    print(f"\n{'#' * 70}")
    print(f"# DEBATE: {config.topic}")
    print(f"# Rounds: {config.cross_exam_rounds} | Web search: {config.enable_web_search} | Judge: {config.enable_judge}")
    print(f"{'#' * 70}")

    # Pre-debate research: fetch a neutral scholarly brief for this specific topic.
    # Both agents receive the same brief, guaranteeing equal access to the same sources.
    topic_brief = None
    if config.enable_research:
        print("\n[Pre-debate] Researching topic against scholarly sources (SEP, PhilPapers)...")
        topic_brief = research_topic(config.topic, model=config.model_theist)
        transcript.topic_brief = topic_brief
        print("[Pre-debate] Research complete.\n")

    # Build system prompts
    theist_sys = theist_prompt(enable_web_search=config.enable_web_search, topic_brief=topic_brief)
    skeptic_sys = skeptic_prompt(enable_web_search=config.enable_web_search, topic_brief=topic_brief)

    # Per-agent persistent message histories
    theist_messages: list = []
    skeptic_messages: list = []

    # Randomize speaker order for each phase independently to prevent structural bias
    # favoring whichever side goes second (informational advantage) or last (recency advantage).
    open_first = random.choice(["theist", "skeptic"])
    cross_first = random.choice(["theist", "skeptic"])  # challenger in round 1; alternates each round
    rebuttal_first = random.choice(["theist", "skeptic"])
    close_first = random.choice(["theist", "skeptic"])

    print(f"# Order — opening: {open_first} | cross-exam R1: {cross_first} | rebuttal: {rebuttal_first} | closing: {close_first}")

    # ── Phase 1: Opening Statements ────────────────────────────────────────
    opening_model = config.model_opening

    print("\n[Phase 1/5] Opening Statements"
          + (f" [{opening_model}]" if opening_model != config.model_theist else ""))

    if open_first == "theist":
        theist_opening = _run_turn(
            phase="opening", speaker="theist", round_num=1,
            topic=config.topic, opponent_last_turn=None,
            messages=theist_messages, system_prompt=theist_sys,
            model=opening_model, max_tokens=config.max_tokens_opening,
            tools=tools, transcript=transcript,
        )
        skeptic_opening = _run_turn(
            phase="opening", speaker="skeptic", round_num=1,
            topic=config.topic, opponent_last_turn=theist_opening,
            messages=skeptic_messages, system_prompt=skeptic_sys,
            model=opening_model, max_tokens=config.max_tokens_opening,
            tools=tools, transcript=transcript,
        )
    else:
        skeptic_opening = _run_turn(
            phase="opening", speaker="skeptic", round_num=1,
            topic=config.topic, opponent_last_turn=None,
            messages=skeptic_messages, system_prompt=skeptic_sys,
            model=opening_model, max_tokens=config.max_tokens_opening,
            tools=tools, transcript=transcript,
        )
        theist_opening = _run_turn(
            phase="opening", speaker="theist", round_num=1,
            topic=config.topic, opponent_last_turn=skeptic_opening,
            messages=theist_messages, system_prompt=theist_sys,
            model=opening_model, max_tokens=config.max_tokens_opening,
            tools=tools, transcript=transcript,
        )

    # ── Phase 2: Cross-Examination ─────────────────────────────────────────
    print(f"\n[Phase 2/5] Cross-Examination ({config.cross_exam_rounds} rounds)")

    last_theist = theist_opening
    last_skeptic = skeptic_opening

    for round_num in range(1, config.cross_exam_rounds + 1):
        # Alternate who challenges first each round. cross_first names the challenger in round 1;
        # subsequent rounds flip so neither side holds a persistent agenda-setting advantage.
        challenger = cross_first if round_num % 2 == 1 else ("skeptic" if cross_first == "theist" else "theist")
        print(f"  Round {round_num}/{config.cross_exam_rounds} (challenger: {challenger})...")

        if challenger == "skeptic":
            last_skeptic = _run_turn(
                phase="cross_exam", speaker="skeptic", round_num=round_num,
                topic=config.topic, opponent_last_turn=last_theist,
                messages=skeptic_messages, system_prompt=skeptic_sys,
                model=config.model_skeptic, max_tokens=config.max_tokens_turn,
                tools=tools, transcript=transcript,
            )
            last_theist = _run_turn(
                phase="cross_exam", speaker="theist", round_num=round_num,
                topic=config.topic, opponent_last_turn=last_skeptic,
                messages=theist_messages, system_prompt=theist_sys,
                model=config.model_theist, max_tokens=config.max_tokens_turn,
                tools=tools, transcript=transcript,
            )
        else:
            last_theist = _run_turn(
                phase="cross_exam", speaker="theist", round_num=round_num,
                topic=config.topic, opponent_last_turn=last_skeptic,
                messages=theist_messages, system_prompt=theist_sys,
                model=config.model_theist, max_tokens=config.max_tokens_turn,
                tools=tools, transcript=transcript,
            )
            last_skeptic = _run_turn(
                phase="cross_exam", speaker="skeptic", round_num=round_num,
                topic=config.topic, opponent_last_turn=last_theist,
                messages=skeptic_messages, system_prompt=skeptic_sys,
                model=config.model_skeptic, max_tokens=config.max_tokens_turn,
                tools=tools, transcript=transcript,
            )

    # ── Phase 3: Final Rebuttals ───────────────────────────────────────────
    print("\n[Phase 3/5] Final Rebuttals")

    if rebuttal_first == "theist":
        _run_turn(
            phase="rebuttal", speaker="theist", round_num=1,
            topic=config.topic, opponent_last_turn=last_skeptic,
            messages=theist_messages, system_prompt=theist_sys,
            model=config.model_theist, max_tokens=config.max_tokens_turn,
            tools=NO_TOOLS, transcript=transcript,
        )
        _run_turn(
            phase="rebuttal", speaker="skeptic", round_num=1,
            topic=config.topic, opponent_last_turn=last_theist,
            messages=skeptic_messages, system_prompt=skeptic_sys,
            model=config.model_skeptic, max_tokens=config.max_tokens_turn,
            tools=NO_TOOLS, transcript=transcript,
        )
    else:
        _run_turn(
            phase="rebuttal", speaker="skeptic", round_num=1,
            topic=config.topic, opponent_last_turn=last_theist,
            messages=skeptic_messages, system_prompt=skeptic_sys,
            model=config.model_skeptic, max_tokens=config.max_tokens_turn,
            tools=NO_TOOLS, transcript=transcript,
        )
        _run_turn(
            phase="rebuttal", speaker="theist", round_num=1,
            topic=config.topic, opponent_last_turn=last_skeptic,
            messages=theist_messages, system_prompt=theist_sys,
            model=config.model_theist, max_tokens=config.max_tokens_turn,
            tools=NO_TOOLS, transcript=transcript,
        )

    # ── Phase 4: Closing Statements ────────────────────────────────────────
    print("\n[Phase 4/5] Closing Statements")

    if close_first == "theist":
        _run_turn(
            phase="closing", speaker="theist", round_num=1,
            topic=config.topic, opponent_last_turn=None,
            messages=theist_messages, system_prompt=theist_sys,
            model=config.model_theist, max_tokens=config.max_tokens_closing,
            tools=NO_TOOLS, transcript=transcript,
        )
        _run_turn(
            phase="closing", speaker="skeptic", round_num=1,
            topic=config.topic, opponent_last_turn=None,
            messages=skeptic_messages, system_prompt=skeptic_sys,
            model=config.model_skeptic, max_tokens=config.max_tokens_closing,
            tools=NO_TOOLS, transcript=transcript,
        )
    else:
        _run_turn(
            phase="closing", speaker="skeptic", round_num=1,
            topic=config.topic, opponent_last_turn=None,
            messages=skeptic_messages, system_prompt=skeptic_sys,
            model=config.model_skeptic, max_tokens=config.max_tokens_closing,
            tools=NO_TOOLS, transcript=transcript,
        )
        _run_turn(
            phase="closing", speaker="theist", round_num=1,
            topic=config.topic, opponent_last_turn=None,
            messages=theist_messages, system_prompt=theist_sys,
            model=config.model_theist, max_tokens=config.max_tokens_closing,
            tools=NO_TOOLS, transcript=transcript,
        )

    # ── Phase 5: Judge ──────────────────────────────────────────────────────
    transcript_text = build_transcript_text(transcript)

    if config.enable_judge:
        print("\n[Phase 5/5] Judging...")
        result = judge_debate(transcript_text, model=config.model_judge)
        transcript.judge_result = result
        print_judge_result(result)
    else:
        print("\n[Phase 5/5] Judge disabled — skipping.")

    # ── Reader's Guide ──────────────────────────────────────────────────────
    print("\n[Reader's Guide] Generating plain-English summary...")
    guide = write_readers_guide(transcript_text, topic=config.topic, model=config.model_judge)
    transcript.readers_guide = guide
    print("\n" + "=" * 70)
    print("READER'S GUIDE")
    print("=" * 70)
    print(guide)

    # ── Save ────────────────────────────────────────────────────────────────
    filepath = save_transcript(transcript)
    print(f"\nTranscript saved to: {filepath}")

    return transcript
