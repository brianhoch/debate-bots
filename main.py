"""CLI entry point for the debate bots system."""

import argparse
import sys
from debate.models import DebateConfig
from debate.orchestrator import run_debate


def main():
    parser = argparse.ArgumentParser(
        description="Run a philosophy/religion debate between AI agents.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Model strategy:
  Opening statements use opus by default — richer openings raise the quality
  ceiling for the entire debate. Use --opening-model sonnet to save ~$0.28.

  The judge applies a fixed rubric to a transcript (analytical, not creative).
  Sonnet handles this well; --judge-model opus adds ~$0.20 with minimal gain.

Examples:
  python main.py "Does God exist?"
  python main.py "Does God exist?" --opening-model sonnet        # cheaper openings
  python main.py "Does God exist?" --model opus                  # all opus (best quality)
  python main.py "Is there objective morality without God?" --rounds 6
  python main.py "Was Jesus historically resurrected?" --no-judge
  python main.py "The Problem of Evil refutes classical theism" --no-search
        """,
    )

    parser.add_argument(
        "topic",
        type=str,
        help="The debate topic or proposition (e.g. 'Does God exist?')",
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=4,
        metavar="N",
        help="Number of cross-examination rounds (default: 4)",
    )
    parser.add_argument(
        "--model",
        choices=["sonnet", "opus"],
        default="sonnet",
        help="Model for debaters across all phases: sonnet (default) or opus",
    )
    parser.add_argument(
        "--opening-model",
        choices=["sonnet", "opus"],
        default="opus",
        dest="opening_model",
        help="Model for opening statements: opus (default) or sonnet (cheaper)",
    )
    parser.add_argument(
        "--judge-model",
        choices=["sonnet", "opus"],
        default="sonnet",
        dest="judge_model",
        help="Model for the judge: sonnet (default) or opus",
    )
    parser.add_argument(
        "--no-judge",
        action="store_true",
        help="Skip the judge agent (faster, cheaper)",
    )
    parser.add_argument(
        "--no-research",
        action="store_true",
        help="Skip pre-debate topic research (faster, cheaper — uses static knowledge bases only)",
    )
    parser.add_argument(
        "--no-search",
        action="store_true",
        help="Disable web search during debate turns (faster, cheaper — good for testing)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="transcripts",
        metavar="DIR",
        help="Directory to save transcript files (default: transcripts/)",
    )

    args = parser.parse_args()

    model_map = {
        "sonnet": "claude-sonnet-4-6",
        "opus": "claude-opus-4-6",
    }

    config = DebateConfig(
        topic=args.topic,
        cross_exam_rounds=args.rounds,
        model_theist=model_map[args.model],
        model_skeptic=model_map[args.model],
        model_opening=model_map[args.opening_model] if args.opening_model else None,
        model_judge=model_map[args.judge_model],
        enable_judge=not args.no_judge,
        enable_web_search=not args.no_search,
        enable_research=not args.no_research,
        output_dir=args.output,
    )

    try:
        run_debate(config)
    except KeyboardInterrupt:
        print("\n\nDebate interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {e}")
        raise


if __name__ == "__main__":
    main()
