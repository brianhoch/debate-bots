"""Console output and markdown file writing for debate transcripts."""

import os
import re
from datetime import datetime
from pathlib import Path

from debate.models import Transcript, Turn


def _normalize_markdown(text: str) -> str:
    """
    Enforce strict CommonMark compliance in agent-generated text.

    Three fixes applied in a single pass:
    1. Demote headings by two levels so agent content sits correctly under
       the structural h2 phase headers the transcript writer produces.
       # → ###, ## → ####, ### → ##### (capped at ######).
    2. Insert a blank line before an unordered list block when the preceding
       line is non-empty and not already a list item or heading — CommonMark
       requires a blank line to separate a paragraph from a following list.
    3. Insert a blank line between adjacent lines that both start with '**'
       (bold-labelled paragraphs) so they render as separate paragraphs
       rather than collapsing into a single run-on line.
    """
    source = text.split('\n')
    out = []
    for i, line in enumerate(source):
        # Rule 1: demote headings.
        if line.startswith('#'):
            level = len(line) - len(line.lstrip('#'))
            new_level = min(level + 2, 6)
            line = '#' * new_level + line[level:]

        if i > 0:
            prev = out[-1]  # use already-processed previous line
            prev_blank = not prev.strip()
            prev_heading = prev.startswith('#')
            prev_list = prev.startswith('- ') or prev.startswith('* ')

            is_list = line.startswith('- ') or line.startswith('* ')
            is_bold_label = line.startswith('**')

            # Rule 2: blank line before the start of a list block.
            if is_list and not prev_list and not prev_blank and not prev_heading:
                out.append('')
            # Rule 3: blank line between adjacent bold-labelled lines.
            elif is_bold_label and prev.startswith('**') and not prev_blank:
                out.append('')

        out.append(line)
    return '\n'.join(out)

def _make_anchor(heading_text: str) -> str:
    """
    Convert heading text to a GitHub-compatible anchor fragment.

    Algorithm (matches GitHub's cmark-gfm heading anchor generation):
      1. Lowercase
      2. Remove every character that is not alphanumeric, underscore, hyphen, or space
      3. Replace each space individually with a hyphen (no collapsing of runs)

    Step 3 is per-character, not per-run, so ' — ' (space em-dash space)
    becomes '--' (the em-dash is stripped in step 2, each space becomes a hyphen).
    """
    text = heading_text.lower()
    text = re.sub(r'[^\w\s-]', '', text)   # keep \w (alphanum + _), spaces, hyphens
    text = text.strip().replace(' ', '-')   # each space → hyphen, preserving runs
    return text


def _build_toc(transcript) -> str:
    """
    Build a grouped, linked table of contents from the transcript structure.
    Groups turns by phase; cross-exam rounds are collapsed to one line each.
    Only links to h2-level structural headers.
    """
    lines = ["## Contents", ""]

    if transcript.topic_brief:
        lines.append("- [Pre-Debate Research Brief](#pre-debate-research-brief)")

    opening = [t for t in transcript.turns if t.phase == "opening"]
    if opening:
        lines.append("- **Opening Statements**")
        for t in opening:
            label = _SPEAKER_DISPLAY[t.speaker]
            anchor = _make_anchor(_phase_header(t).lstrip('#').strip())
            lines.append(f"  - [{label}](#{anchor})")

    cross = [t for t in transcript.turns if t.phase == "cross_exam"]
    if cross:
        by_round: dict = {}
        for t in cross:
            by_round.setdefault(t.round_num, []).append(t)
        n = len(by_round)
        lines.append(f"- **Cross-Examination** ({n} round{'s' if n != 1 else ''})")
        for round_num in sorted(by_round):
            parts = []
            for t in by_round[round_num]:
                label = _SPEAKER_DISPLAY[t.speaker]
                anchor = _make_anchor(_phase_header(t).lstrip('#').strip())
                parts.append(f"[{label}](#{anchor})")
            lines.append(f"  - Round {round_num}: " + " · ".join(parts))

    rebuttal = [t for t in transcript.turns if t.phase == "rebuttal"]
    if rebuttal:
        lines.append("- **Final Rebuttals**")
        for t in rebuttal:
            label = _SPEAKER_DISPLAY[t.speaker]
            anchor = _make_anchor(_phase_header(t).lstrip('#').strip())
            lines.append(f"  - [{label}](#{anchor})")

    closing = [t for t in transcript.turns if t.phase == "closing"]
    if closing:
        lines.append("- **Closing Statements**")
        for t in closing:
            label = _SPEAKER_DISPLAY[t.speaker]
            anchor = _make_anchor(_phase_header(t).lstrip('#').strip())
            lines.append(f"  - [{label}](#{anchor})")

    if transcript.readers_guide:
        lines.append("- [Reader's Guide](#readers-guide)")

    if transcript.judge_result and "error" not in transcript.judge_result:
        lines.append("- [Judge's Verdict](#judges-verdict)")

    return "\n".join(lines)


_SPEAKER_DISPLAY = {
    "theist": "The Theist Apologist",
    "skeptic": "The Skeptic / Naturalist",
}

_PHASE_DISPLAY = {
    "opening": "Opening Statement",
    "cross_exam": "Cross-Examination",
    "rebuttal": "Final Rebuttal",
    "closing": "Closing Statement",
}


def _phase_header(turn: Turn) -> str:
    phase_label = _PHASE_DISPLAY[turn.phase]
    speaker_label = _SPEAKER_DISPLAY[turn.speaker]
    if turn.phase == "cross_exam":
        return f"## {phase_label} Round {turn.round_num} — {speaker_label}"
    return f"## {phase_label} — {speaker_label}"


def print_turn(turn: Turn) -> None:
    """Print a single turn to the console with clear formatting."""
    header = _phase_header(turn)
    timestamp = turn.timestamp.strftime("%H:%M:%S")
    separator = "=" * 70
    print(f"\n{separator}")
    print(f"{header}")
    print(f"[{timestamp}]")
    print(separator)
    print(turn.content)


def print_judge_result(result: dict) -> None:
    """Print judge results to the console."""
    separator = "=" * 70
    print(f"\n{separator}")
    print("## JUDGE'S VERDICT")
    print(separator)

    if "error" in result:
        print(f"Judge error: {result['error']}")
        if "raw" in result:
            print(f"Raw output:\n{result['raw']}")
        return

    winner = result.get("winner", "unknown").upper()
    print(f"\nWINNER: {winner}")
    print(f"\n{result.get('winner_reasoning', '')}")

    scores = result.get("scores", {})
    if scores:
        print("\nSCORES:")
        print(f"{'Criterion':<25} {'Theist':>8} {'Skeptic':>8}")
        print("-" * 45)
        criteria = ["logical_validity", "evidential_support", "steelmanning", "argumentative_progress"]
        labels = ["Logical Validity", "Evidential Support", "Steelmanning", "Argumentative Progress"]
        for criterion, label in zip(criteria, labels):
            t = scores.get("theist", {}).get(criterion, "?")
            s = scores.get("skeptic", {}).get(criterion, "?")
            print(f"{label:<25} {str(t):>8} {str(s):>8}")

        t_total = sum(scores.get("theist", {}).get(c, 0) for c in criteria)
        s_total = sum(scores.get("skeptic", {}).get(c, 0) for c in criteria)
        print("-" * 45)
        print(f"{'TOTAL':<25} {str(t_total):>8} {str(s_total):>8}")

    print(f"\nANALYSIS:\n{result.get('analysis', '')}")

    exchanges = result.get("decisive_exchanges", [])
    if exchanges:
        print("\nDECISIVE EXCHANGES:")
        for i, exchange in enumerate(exchanges, 1):
            print(f"  {i}. {exchange}")


def save_transcript(transcript: Transcript) -> Path:
    """Save the full debate transcript to a markdown file. Returns the file path."""
    output_dir = Path(transcript.config.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Sanitize topic for filename
    safe_topic = re.sub(r"[^\w\s-]", "", transcript.config.topic.lower())
    safe_topic = re.sub(r"[\s]+", "-", safe_topic.strip())[:50]
    timestamp = transcript.started_at.strftime("%Y%m%d-%H%M%S")
    filename = f"debate-{safe_topic}-{timestamp}.md"
    filepath = output_dir / filename

    lines = []
    lines.append(f"# Debate: {transcript.config.topic}")
    lines.append("")
    # Two trailing spaces on each line = CommonMark hard line break (<br>),
    # keeping all metadata in one visual block without merging into one paragraph.
    meta = [
        f"**Date:** {transcript.started_at.strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Rounds:** {transcript.config.cross_exam_rounds}",
        (
            f"**Models:** Theist: `{transcript.config.model_theist}` | "
            f"Skeptic: `{transcript.config.model_skeptic}` | "
            f"Judge: `{transcript.config.model_judge}`"
        ),
        f"**Web search:** {'enabled' if transcript.config.enable_web_search else 'disabled'}",
        f"**Pre-debate research:** {'enabled' if transcript.config.enable_research else 'disabled'}",
    ]
    lines.append("  \n".join(meta))
    lines.append("")
    lines.append(_build_toc(transcript))
    lines.append("")
    lines.append("---")
    lines.append("")

    # Topic brief section — placed before the debate begins
    if transcript.topic_brief:
        lines.append("## Pre-Debate Research Brief")
        lines.append("")
        lines.append(
            "*The following neutral scholarly brief was prepared before the debate and "
            "provided verbatim to both agents. It is reproduced here for the reader's reference.*"
        )
        lines.append("")
        lines.append(_normalize_markdown(transcript.topic_brief))
        lines.append("")
        lines.append("---")
        lines.append("")

    _PHASE_INTROS = {
        "opening": (
            "*Each debater presents their core case from scratch — no response to the "
            "opponent yet. This is where each side lays out the arguments they'll defend "
            "for the rest of the debate.*"
        ),
        "cross_exam": (
            "*The debaters now take turns challenging and responding to each other. "
            "Each response begins with a steelman — a fair summary of the opponent's "
            "strongest point — before pushing back.*"
        ),
        "rebuttal": (
            "*Each debater addresses the three most serious challenges raised against "
            "their position during cross-examination. No new arguments — just a direct "
            "reckoning with what the opponent landed.*"
        ),
        "closing": (
            "*Each debater makes their final appeal. They assess what was established, "
            "acknowledge the strongest point made against them, and explain why a "
            "thoughtful observer should find their side more compelling.*"
        ),
    }

    prev_phase = None
    prev_round = None
    for turn in transcript.turns:
        # Add section break and phase intro between phases
        if turn.phase != prev_phase or (turn.phase == "cross_exam" and turn.round_num != prev_round):
            if prev_phase is not None:
                lines.append("")
                lines.append("---")
                lines.append("")
            # Print phase intro once per phase (not per cross-exam round)
            if turn.phase != prev_phase:
                lines.append(_PHASE_INTROS[turn.phase])
                lines.append("")
            prev_phase = turn.phase
            prev_round = turn.round_num

        header = _phase_header(turn)
        lines.append(header)
        lines.append(f"*{turn.timestamp.strftime('%H:%M:%S')}*")
        lines.append("")
        lines.append(_normalize_markdown(turn.content))
        lines.append("")

    # Reader's guide section
    if transcript.readers_guide:
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## Reader's Guide")
        lines.append("")
        lines.append("*A plain-English companion for readers who are curious about philosophy "
                     "and religion but aren't specialists.*")
        lines.append("")
        lines.append(_normalize_markdown(transcript.readers_guide))
        lines.append("")

    # Judge section
    if transcript.judge_result:
        result = transcript.judge_result
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## Judge's Verdict")
        lines.append("")

        if "error" in result:
            lines.append(f"*Judge error: {result['error']}*")
        else:
            winner = result.get("winner", "unknown").capitalize()
            lines.append(f"**Overall Winner:** {winner}")
            lines.append("")
            lines.append(result.get("winner_reasoning", ""))
            lines.append("")

            scores = result.get("scores", {})
            if scores:
                lines.append("**Scores:**")
                lines.append("")
                lines.append("| Criterion | Theist | Skeptic |")
                lines.append("|-----------|--------|---------|")
                criteria = [
                    ("logical_validity", "Logical Validity"),
                    ("evidential_support", "Evidential Support"),
                    ("steelmanning", "Steelmanning Quality"),
                    ("argumentative_progress", "Argumentative Progress"),
                ]
                for key, label in criteria:
                    t = scores.get("theist", {}).get(key, "?")
                    s = scores.get("skeptic", {}).get(key, "?")
                    lines.append(f"| {label} | {t} | {s} |")
                lines.append("")

            lines.append(f"**Analysis:** {result.get('analysis', '')}")
            lines.append("")

            exchanges = result.get("decisive_exchanges", [])
            if exchanges:
                lines.append("**Decisive Exchanges:**")
                lines.append("")
                for exchange in exchanges:
                    lines.append(f"- {exchange}")
                lines.append("")

    filepath.write_text("\n".join(lines), encoding="utf-8")
    return filepath


def build_transcript_text(transcript: Transcript) -> str:
    """Build a plain-text version of the transcript for the judge."""
    lines = [f"DEBATE TOPIC: {transcript.config.topic}", ""]
    for turn in transcript.turns:
        speaker = _SPEAKER_DISPLAY[turn.speaker]
        phase = _PHASE_DISPLAY[turn.phase]
        round_info = f" Round {turn.round_num}" if turn.phase == "cross_exam" else ""
        lines.append(f"[{phase}{round_info} — {speaker}]")
        lines.append(_normalize_markdown(turn.content))
        lines.append("")
    return "\n".join(lines)
