# Debate Bots: Philosophy & Religion AI Debate System

## Context

Build two Claude-powered AI agents that debate each other on topics of philosophy and religion. One agent argues from a theistic/religious-apologist position, the other from a secular/naturalist position. Both agents draw on real scholarly sources, apply structured logical argumentation, steelman opponents, and use web search for recent publications. An optional third judge agent scores the debate. All debates are saved as markdown transcripts.

This is a greenfield project at `/Users/brihoch/Projects/debate-bots` (empty directory). Python 3.12 is available at `/opt/homebrew/bin/python3.12`. No existing codebase to reuse.

---

## File Structure

```
debate-bots/
├── .env                          # ANTHROPIC_API_KEY
├── .gitignore
├── requirements.txt              # anthropic>=0.40.0, python-dotenv>=1.0.0
├── agent.py                      # Core debate turn runner (stateful message history)
├── tools.py                      # WEB_SEARCH_TOOL declaration
├── agents/
│   ├── __init__.py
│   ├── theist.py                 # System prompt builder for Theist agent
│   ├── skeptic.py                # System prompt builder for Skeptic agent
│   └── judge.py                  # Judge agent (scores post-debate, returns JSON)
├── knowledge/
│   ├── theist_kb.md              # Curated arguments, quotes, scholars for Theist
│   └── skeptic_kb.md             # Curated arguments, quotes, scholars for Skeptic
├── debate/
│   ├── __init__.py
│   ├── models.py                 # DebateConfig, Turn, Transcript dataclasses
│   ├── phases.py                 # User message builders per debate phase
│   ├── orchestrator.py           # Sequences phases, manages agent state
│   └── transcript.py             # Console output + .md file writer
├── main.py                       # CLI entry point
└── transcripts/                  # Auto-created, gitignored
```

---

## Agent Personas

### Agent A: The Theist Apologist
**Knowledge base** (`knowledge/theist_kb.md`) covers:
- **Scholars**: Alvin Plantinga, William Lane Craig, Richard Swinburne, N.T. Wright, Peter Kreeft, Timothy Keller, G.K. Chesterton, C.S. Lewis, Thomas Aquinas, Anselm, John Polkinghorne, Francis Collins
- **Arguments**: Kalam Cosmological Argument, Fine-Tuning/Teleological, Ontological (Anselm/Plantinga modal version), Moral Argument (Craig), Resurrection historical evidence (N.T. Wright's criteria), Religious Experience (Swinburne), Reformed Epistemology (Plantinga's Warranted Christian Belief), Natural Theology
- **Style**: Evidential apologetics, presuppositionalism, philosophical rigor, willingness to stake precise positions

### Agent B: The Skeptic/Naturalist
**Knowledge base** (`knowledge/skeptic_kb.md`) covers:
- **Scholars/Scientists**: Richard Dawkins, Daniel Dennett, Sam Harris, Christopher Hitchens, Bart Ehrman, Sean Carroll, Graham Oppy, J.L. Mackie, David Hume, Michael Shermer, Lawrence Krauss, Philip Kitcher
- **Arguments**: Problem of Evil (logical/evidential: Mackie, Rowe), Divine Hiddenness (John Schellenberg), Parsimony/Occam's Razor, Historical-Critical biblical scholarship (Ehrman), Evolutionary debunking of moral intuitions, Bayesian skepticism about miracles (Hume), Anthropic principle vs. fine-tuning
- **Style**: Empirical rationalism, Bayesian reasoning, Socratic questioning, explicit probabilistic framing

---

## System Prompt Architecture (per agent)

Four layers injected at debate start:

1. **Identity** (~100 tokens): "You are a committed [theist apologist / secular philosopher]. You genuinely hold these views within this debate. Epistemic cowardice — vague or uncommitted answers — is a failure."
2. **Knowledge Base** (~3,000–5,000 tokens): Contents of respective `knowledge/*.md` file injected verbatim
3. **Format Requirements** (~250 tokens):
   - Steelmanning: "Before rebutting, present the strongest possible version of your opponent's argument in 2–3 sentences"
   - Structure: Numbered premises (P1, P2 → C)
   - Citation: "Ground every empirical claim in a named scholar or publication"
4. **Competitive Framing** (~100 tokens): "Be precise, bold, and willing to stake exact positions. Your goal is to genuinely persuade."

---

## Core Architecture

### `agent.py` — Stateful Debate Turn Runner

Each agent maintains a **persistent `messages` list** mutated across turns. The Anthropic API requires strict `user`/`assistant` alternation; each agent's history maintains this by treating the opponent's response as a new `user` message.

```python
def run_debate_turn(
    system_prompt: str,
    user_message: str,
    messages: list[dict],   # Mutated in-place — agent's full debate history
    tools: list[dict],
    model: str,
    max_tokens: int = 2048,
    max_tool_iterations: int = 5,
) -> str
```

Tool loop: on `tool_use` stop reason, execute tools and append results; on `end_turn`, append assistant response and return text.

### `tools.py` — Web Search

Uses Anthropic's server-side `web_search_20250305` tool (no external API key needed):

```python
WEB_SEARCH_TOOL = {"type": "web_search_20250305", "name": "web_search"}
DEBATE_TOOLS = [WEB_SEARCH_TOOL]
```

Agents instructed to search for: recent publications by named scholars, specific quote verification, latest papers from arXiv philosophy or Stanford Encyclopedia of Philosophy.

### `debate/phases.py` — Phase-Specific Framing

Each phase constructs a `user_message` that enforces debate structure:

| Phase | Framing |
|-------|---------|
| `opening` | Present thesis + 3 arguments with numbered premises + pre-empt 1 objection |
| `cross_exam` | STEELMAN REQUIREMENT: 2–3 sentences of opponent's best case, then rebuttal with numbered premises |
| `rebuttal` | Address 3 most serious challenges raised against your position |
| `closing` | Synthesize; what was established; where arguments were closest; why a neutral observer should prefer your view |

### `debate/orchestrator.py` — Debate Loop

```
1. Load knowledge bases → build system prompts for each agent
2. Initialize theist_messages=[] and skeptic_messages=[]
3. Opening: theist first, then skeptic (seeing theist's opening)
4. Cross-exam: N rounds alternating (skeptic challenges → theist responds)
5. Rebuttal: both agents address the 3 strongest challenges against them
6. Closing: both agents synthesize
7. Judge (optional): receives full transcript, returns scored JSON
8. Save transcript to transcripts/
```

### `agents/judge.py` — Post-Debate Scoring

Separate Claude invocation (defaults to `claude-opus-4-6` for best analysis). Receives the full transcript and returns structured JSON:

```json
{
  "winner": "theist|skeptic|draw",
  "scores": {
    "theist": {"logical_validity": 8, "evidential_support": 7, "steelmanning": 9, "argumentative_progress": 8},
    "skeptic": {"logical_validity": 7, "evidential_support": 8, "steelmanning": 7, "argumentative_progress": 8}
  },
  "analysis": "...",
  "decisive_exchanges": ["..."]
}
```

---

## CLI Design

```bash
python main.py "Does God exist?"
python main.py "Is there objective morality without God?" --rounds 6
python main.py "Was Jesus historically resurrected?" --no-judge
python main.py "The Problem of Evil refutes classical theism" --no-search  # cheaper for testing
python main.py "Can science explain everything?" --model opus
```

**Flags**: `topic` (positional), `--rounds N` (default 4), `--model sonnet|opus`, `--no-judge`, `--no-search`, `--output DIR`

---

## Knowledge Base Content Strategy

The knowledge bases are the intellectual heart of this system. Each `.md` file should contain:

1. **Canonical argument outlines** with numbered premises for the 4–5 core arguments in that tradition (not summaries — actual logical structures)
2. **Key quotes** with exact work/page citations (e.g., "Plantinga, *Warranted Christian Belief*, p. 350")
3. **Common objections and their established responses** (so agents can quickly draw on prepared counter-moves)
4. **Scholarly vocabulary** specific to each tradition (e.g., "properly basic beliefs," "modal ontological argument," "Bayes factor")

This content is injected into system prompts at startup — it gives agents genuine material to argue from, not just general instructions to "argue well."

---

## Context Management

Default config (4 cross-exam rounds): ~20,000–30,000 tokens per agent history — well within the 200k window. No compression needed by default.

For `--rounds >= 20`: after each phase boundary, optionally compress phase history to a 600-token summary using a fast Haiku call, replacing the turn-by-turn messages with a single synthetic `user` message containing the summary.

---

## Verification

1. **Setup check**: `python -c "import anthropic; print(anthropic.__version__)"` after venv setup
2. **Dry run** (no search, no judge, 1 round): `python main.py "Does God exist?" --rounds 1 --no-judge --no-search`
3. **Full run** (web search + judge): `python main.py "Does God exist?" --rounds 4`
4. **Transcript check**: Verify `transcripts/` contains a readable `.md` file with proper phase headings, steelmanning sections, and judge scores
5. **Judge JSON**: Verify judge output parses cleanly and all 4 score dimensions are present

---

## Build Order

1. `.env`, `.gitignore`, `requirements.txt`
2. `knowledge/theist_kb.md` + `knowledge/skeptic_kb.md` (content-intensive, do carefully)
3. `agent.py` (stateful turn runner with tool loop)
4. `tools.py`
5. `agents/theist.py` + `agents/skeptic.py` (system prompt builders)
6. `debate/models.py`
7. `debate/phases.py`
8. `debate/transcript.py`
9. `debate/orchestrator.py`
10. `agents/judge.py`
11. `main.py`

---

## Post-Implementation Changes

### 1. Prompt Caching (cost optimization)

**What changed:** In `agent.py`, the `system` parameter was changed from a plain string to a list with a `cache_control: {"type": "ephemeral"}` block:

```python
"system": [{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}]
```

**Why:** The system prompt (identity + full knowledge base, ~5,000 tokens) is identical across all 7 API calls per agent. Without caching, those tokens are billed at full input price on every call. With caching, only the first call per agent pays full price; the remaining 6 calls pay ~10% of normal input cost. This saves approximately $0.15–0.20 per default run at no quality cost.

---

### 2. Model Tiering by Phase (cost/quality optimization)

**What changed:** Added `model_opening` field to `DebateConfig`. The orchestrator now uses this model specifically for the two opening-statement calls, independently of `model_theist`/`model_skeptic` (which apply to cross-exam, rebuttal, and closing). Changed `model_judge` default from `claude-opus-4-6` to `claude-sonnet-4-6`. Added `--opening-model` and updated `--judge-model` in the CLI.

**Why:** Cost/quality analysis of each phase revealed two clear optimizations:

- **Judge → Sonnet:** The judge applies a fixed rubric to a transcript — a well-defined analytical task, not creative philosophical reasoning. Sonnet matches Opus quality here at ~$0.20 less per run.

- **Openings → Opus (default):** Opening statements are the highest-leverage phase. They are generated cold, set the intellectual standard for the entire debate, and all subsequent turns respond to them. Using Opus for just these two calls costs ~$0.28 extra but raises the quality ceiling for the whole debate. Cross-examination and later phases are responsive tasks where Sonnet is adequate — they build on the Opus openings.

- **Cross-exam / Rebuttal / Closing → Sonnet (floor):** Haiku was evaluated and rejected for these phases. Philosophical steelmanning and accurate scholarly citation require genuine reasoning depth that Haiku consistently fails to deliver.

**Net effect on default run cost:** The judge downgrade saves ~$0.20; the opus opening default adds ~$0.28. Net change: +~$0.08 per default run, with meaningfully higher debate quality from the openings.

**Revised default cost:** ~$1.00–1.25 per run (4 rounds, opus openings, sonnet judge, web search enabled).

---

### 3. Cost Estimate Correction (post-first-run)

**What happened:** The first real run at default settings cost $5.85 — approximately 5x the initial estimate of ~$1.00–1.25.

**Root causes identified:**

1. **Web search result tokens** (primary driver): The $0.01/query fee was accounted for, but not the token cost of search results. Each search result returns 3,000–6,000 tokens of content appended to the messages array. Those tokens persist in context for every subsequent API call. With agents searching 2–3 times per turn across ~10 turns, this adds an estimated 60,000–180,000 input tokens — far exceeding the direct query fee.

2. **Opus opening response length**: Estimates assumed ~1,200 tokens per opening. With `max_tokens=4096` and a model that uses its allocation on rich philosophical topics, actual openings likely ran 3,000–4,000 tokens. These feed into the skeptic's context and every cross-exam turn.

3. **Compounding**: These factors multiply — longer responses mean larger context on every subsequent call, and search results in the messages array persist and grow.

**Corrected estimates:**

| Configuration | Estimated Cost |
|---------------|---------------|
| Default (web search on) | ~$5–7 |
| Default with `--no-search` | ~$1.50–2.50 |
| All sonnet, no search | ~$0.80–1.20 |
| Quick test (1 round, no judge, no search) | ~$0.30–0.50 |

**Recommendation:** `--no-search` is strongly advised for cost control. The agents' knowledge bases already provide substantial scholarly material; web search adds citations at high token cost. Reserve web search for runs where current/recent publications are specifically needed.

---

### 4. Accessibility Improvements (non-expert readers)

**What changed:** Three changes to make debates readable for people interested in philosophy and religion but not academic specialists:

1. **Technical term glosses** (`agents/theist.py`, `agents/skeptic.py`): Added a FORMAT REQUIREMENT (#5) to both agent system prompts instructing them to define technical terms (e.g., "modal ontological argument," "Bayes factor") in a parenthetical on first use.

2. **Cross-exam readability hooks** (`debate/phases.py`): Added two requirements to cross-examination turns: (a) a plain-English "stake-setter" sentence opening each turn naming the central question in jargon-free terms; (b) at least one concrete analogy or real-world example per turn to give non-specialists a foothold.

3. **Reader's guide agent** (`agents/guide.py`): A new post-debate agent (one Sonnet call, ~$0.01) that reads the full transcript and writes a ~400-word plain-English companion covering: what the debate was really about, the 2–3 key exchanges, each side's strongest moment, and what remains genuinely open. Appended to both the console output and the saved markdown transcript.

### 5. Pre-Debate Topic Research (knowledge parity for any topic)

**What changed:** Added `research.py` and wired it into the orchestrator as a pre-debate step. Before system prompts are built, a neutral researcher agent queries the Stanford Encyclopedia of Philosophy and PhilPapers on the specific debate topic and produces a structured brief (~400–600 words) covering: the core question, key positions and defenders, the strongest arguments on each side, core terminology, and recent scholarship.

The same brief is injected verbatim into both agents' system prompts (between the static knowledge base and the format requirements) and is reproduced at the top of the saved transcript for the reader. The `enable_research` flag on `DebateConfig` (CLI: `--no-research`) allows skipping this step. When skipped, behavior is identical to the original system.

**Why:** The static knowledge bases cover classic philosophy of religion topics well, but agents debating less-covered topics had no access to current scholarship. More importantly, without a symmetric research step, in-turn web search could produce quality asymmetries — one agent might find stronger sources than the other. Fetching one neutral brief and sharing it identically eliminates that risk.

**Cost:** One Sonnet call + 2–4 web searches ≈ ~$0.05–0.10 per run, added to the pre-debate step.

---

**Option 5 — Phase intro annotations** (`debate/transcript.py`): Brief italic context paragraphs inserted once per phase in the saved markdown, explaining what each phase is and what to look for. Pure formatting change, no API cost. The intro fires on phase transitions (not per cross-exam round), so cross-exam gets one intro regardless of the number of rounds.
