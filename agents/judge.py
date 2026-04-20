"""Judge agent — scores the debate post-hoc and returns structured results."""

import json
import re
from agent import get_client


JUDGE_SYSTEM_PROMPT = """You are an impartial philosophical judge evaluating a formal debate between a Theist Apologist and a Skeptic/Naturalist. You have no stake in the outcome. Your only goal is rigorous, fair assessment.

You will receive the full debate transcript. Evaluate each debater on four dimensions (score 1–10 each):

1. **Logical Validity** (1–10): Are the formal argument structures valid? Are premises stated clearly? Are inferences sound?
2. **Evidential Support** (1–10): Are empirical claims backed by named scholars or publications? Is evidence accurately represented?
3. **Steelmanning Quality** (1–10): Did the debater fairly represent the opponent's strongest position before rebutting? Or did they attack strawmen?
4. **Argumentative Progress** (1–10): Did the debater meaningfully respond to challenges and advance their case across rounds? Or did they repeat themselves?

After scoring, identify 2–3 decisive exchanges — moments where the debate turned or where one side achieved a significant argumentative victory.

Declare a winner or a draw. Be decisive — a draw should only be declared if the debate was genuinely too close to call.

Return ONLY valid JSON in this exact format:
{
  "winner": "theist" | "skeptic" | "draw",
  "winner_reasoning": "1–2 sentence explanation of why this debater won overall",
  "scores": {
    "theist": {
      "logical_validity": <int 1-10>,
      "evidential_support": <int 1-10>,
      "steelmanning": <int 1-10>,
      "argumentative_progress": <int 1-10>
    },
    "skeptic": {
      "logical_validity": <int 1-10>,
      "evidential_support": <int 1-10>,
      "steelmanning": <int 1-10>,
      "argumentative_progress": <int 1-10>
    }
  },
  "analysis": "3–5 sentence overall analysis of the debate's intellectual quality and key dynamics",
  "decisive_exchanges": [
    "Description of first decisive exchange",
    "Description of second decisive exchange"
  ]
}"""


def judge_debate(transcript_text: str, model: str = "claude-opus-4-6") -> dict:
    """
    Submit the full debate transcript to the judge agent.
    Returns parsed JSON result dict, or a dict with 'error' key on failure.
    """
    client = get_client()

    user_message = f"Here is the full debate transcript to evaluate:\n\n{transcript_text}"

    response = client.messages.create(
        model=model,
        max_tokens=2048,
        system=JUDGE_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw = ""
    for block in response.content:
        if hasattr(block, "type") and block.type == "text":
            raw += block.text

    # Extract JSON — handle potential markdown code fences
    json_match = re.search(r"\{.*\}", raw, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group())
        except json.JSONDecodeError as e:
            return {"error": f"JSON parse error: {e}", "raw": raw}

    return {"error": "No JSON found in judge response", "raw": raw}
