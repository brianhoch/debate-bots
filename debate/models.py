"""Data models for the debate system."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


@dataclass
class DebateConfig:
    topic: str
    cross_exam_rounds: int = 4
    model_theist: str = "claude-sonnet-4-6"
    model_skeptic: str = "claude-sonnet-4-6"
    # Opening statements are the highest-leverage phase: richer openings force
    # richer cross-examination. Defaults to opus for best quality.
    model_opening: str = "claude-opus-4-6"
    # Judge applies a fixed rubric to a text — an analytical task Sonnet handles
    # well. Opus is unnecessary here and costs ~$0.20 extra per run.
    model_judge: str = "claude-sonnet-4-6"
    enable_judge: bool = True
    enable_web_search: bool = True
    enable_research: bool = True
    max_tokens_opening: int = 4096
    max_tokens_turn: int = 2048
    max_tokens_closing: int = 3000
    output_dir: str = "transcripts"


@dataclass
class Turn:
    phase: Literal["opening", "cross_exam", "rebuttal", "closing"]
    round_num: int
    speaker: Literal["theist", "skeptic"]
    content: str
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class Transcript:
    config: DebateConfig
    turns: list = field(default_factory=list)
    judge_result: dict | None = None
    readers_guide: str | None = None
    topic_brief: str | None = None
    started_at: datetime = field(default_factory=datetime.now)
