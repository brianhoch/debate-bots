# Debate Bots

Two Claude-powered AI agents debate each other on topics of philosophy and religion. One agent argues from a classical theist / religious-apologist position; the other from a secular naturalist / philosophical skeptic position. Both draw on real scholarly sources, apply structured logical argumentation, steelman their opponent before rebutting, and use live web search to cite recent publications. An optional judge agent scores the debate and declares a winner.

---

## Requirements

- Python 3.12+
- An [Anthropic API key](https://console.anthropic.com/)

---

## Setup

```bash
# 1. Clone / enter the project directory
cd debate-bots

# 2. Create a virtual environment
python3.12 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API key
echo "ANTHROPIC_API_KEY=sk-ant-..." > .env
```

---

## Usage

```bash
python main.py "Does God exist?"
```

The debate runs through five phases automatically:
1. **Opening statements** — each agent presents their core thesis and top arguments
2. **Cross-examination** — alternating rounds of challenge and response
3. **Final rebuttals** — each agent addresses the three strongest challenges raised against them
4. **Closing statements** — synthesis and final appeal to a neutral observer
5. **Judge** — a separate agent scores both debaters and declares a winner

A markdown transcript is saved to `transcripts/` when the debate finishes. Each transcript includes:

- **Pre-debate research brief** — a neutral scholarly summary (from Stanford Encyclopedia of Philosophy and PhilPapers) on the specific debate topic, provided identically to both agents before the debate starts and reproduced at the top of the transcript for the reader's reference
- **Phase introductions** — a brief plain-English description of what each phase is and what to look for, so the structure is clear to first-time readers
- **Reader's guide** — a ~400-word plain-English companion generated after the debate, covering what the debate was really about, the key exchanges, each side's strongest moment, and what remains genuinely open

### Options

```
python main.py TOPIC [--rounds N] [--model sonnet|opus]
               [--opening-model sonnet|opus] [--judge-model sonnet|opus]
               [--no-judge] [--no-search] [--output DIR]
```

| Flag | Default | Description |
|------|---------|-------------|
| `--rounds N` | `4` | Number of cross-examination rounds |
| `--model` | `sonnet` | Model for cross-exam, rebuttal, and closing phases |
| `--opening-model` | `opus` | Model for opening statements only |
| `--judge-model` | `sonnet` | Model for the judge |
| `--no-judge` | off | Skip the judge agent |
| `--no-research` | off | Skip pre-debate topic research (uses static knowledge bases only) |
| `--no-search` | off | Disable web search during debate turns (faster, cheaper) |
| `--output DIR` | `transcripts/` | Directory for saved transcripts |

### Example Commands

```bash
# Default run — opus openings, sonnet for everything else
python main.py "Does God exist?"

# Extended debate
python main.py "Is there objective morality without God?" --rounds 6

# Maximum quality — all opus
python main.py "Was Jesus historically resurrected?" --model opus --judge-model opus

# Budget run — all sonnet, no judge, no search
python main.py "The Problem of Evil refutes classical theism" --opening-model sonnet --no-judge --no-search

# Quick test (fast and cheap)
python main.py "Does God exist?" --rounds 1 --no-judge --no-search
```

---

## Debate Topics

The agents are equipped for any topic at the intersection of philosophy and religion. Strong topics include:

- "Does God exist?"
- "The Problem of Evil refutes classical theism"
- "Is there objective morality without God?"
- "Was Jesus historically resurrected?"
- "Can science explain everything?"
- "Is religious faith rational?"
- "Does divine hiddenness disprove a loving God?"
- "Is the universe fine-tuned for life, and does that imply a designer?"

---

## Model Strategy

Different phases of the debate have different cognitive demands. The system uses models accordingly:

| Phase | Default Model | Reasoning |
|-------|--------------|-----------|
| Opening statements | `claude-opus-4-6` | Highest-leverage phase — richer openings raise the quality ceiling for the entire debate |
| Cross-exam, rebuttal, closing | `claude-sonnet-4-6` | Responsive tasks; Sonnet handles structured argumentation well |
| Judge | `claude-sonnet-4-6` | Applies a fixed rubric to text — an analytical task, not a creative one |

---

## Cost Estimates

Prices assume claude-sonnet-4-6 at $3/M input · $15/M output and claude-opus-4-6 at $15/M input · $75/M output. Web search costs $0.01/query. Verify current pricing at [anthropic.com/pricing](https://anthropic.com/pricing).

Prompt caching is enabled by default — the ~5,000-token knowledge-base system prompt is cached after the first API call per agent, reducing input costs by ~90% on subsequent calls (6 of 7 calls per agent).

**Note on web search costs:** The $0.01/query fee is only part of the story. Each search result returns 3,000–6,000 tokens of content that are appended to the messages array and carried forward in the context of every subsequent call. With agents searching 2–3 times per turn, web search can add 60,000–180,000 input tokens across the debate — the dominant cost driver. `--no-search` is strongly recommended for cost control.

| Configuration | Estimated Cost | Notes |
|---------------|---------------|-------|
| Default (4 rounds, opus openings, sonnet judge, web search on) | ~$5–7 | Web search context is the main cost driver |
| Default with `--no-search` | ~$1.50–2.50 | Recommended baseline |
| `--opening-model sonnet --no-search` (all sonnet, no search) | ~$0.80–1.20 | Budget option |
| `--rounds 1 --no-judge --no-search` (quick test) | ~$0.30–0.50 | Cheapest valid run |
| `--rounds 6 --no-search` | ~$2.00–3.50 | |
| `--rounds 8 --no-search` | ~$2.50–4.50 | |
| `--model opus --judge-model opus --no-search` (all opus) | ~$8–12 | Maximum quality |

Costs vary significantly by topic. Philosophically dense topics produce longer responses (Opus openings can reach 3,000–4,000 tokens), which compound through the context of all subsequent calls.

---

## Project Structure

```
debate-bots/
├── main.py                  # CLI entry point
├── agent.py                 # Core debate turn runner (stateful message history + tool loop)
├── tools.py                 # Tool declarations (web search)
│
├── research.py              # Pre-debate topic research (SEP, PhilPapers — equal brief for both agents)
├── agents/
│   ├── theist.py            # System prompt builder for the Theist Apologist
│   ├── skeptic.py           # System prompt builder for the Skeptic/Naturalist
│   ├── judge.py             # Post-debate judge (scores on 4 criteria, returns JSON)
│   └── guide.py             # Reader's guide agent (plain-English companion, ~400 words)
│
├── debate/
│   ├── models.py            # DebateConfig, Turn, Transcript dataclasses
│   ├── phases.py            # Phase-specific user message builders
│   ├── orchestrator.py      # Sequences phases, manages per-agent state
│   └── transcript.py        # Console output and markdown file writer
│
├── knowledge/
│   ├── theist_kb.md         # Curated arguments, quotes, and scholars for the Theist
│   └── skeptic_kb.md        # Curated arguments, quotes, and scholars for the Skeptic
│
├── transcripts/             # Saved debate transcripts (auto-created, gitignored)
├── requirements.txt
├── .env.example
└── PLAN.md                  # Architecture decisions and implementation history
```

### Key Design Decisions

**Randomized turn order.** Early runs showed the skeptic winning by a consistent 2–3 points regardless of topic. Investigation identified three compounding structural biases: (1) the skeptic always opened second in opening statements, giving it full knowledge of the theist's committed positions before speaking; (2) the skeptic was always the first challenger in every cross-examination round, letting it set the agenda while the theist stayed reactive; (3) the skeptic always spoke last in rebuttals and closings, exploiting recency effects in the judge's scoring. These are not argument-quality differences — they are positional advantages that inflate the skeptic's score independent of the actual debate. The fix: speaker order is now randomized independently for each phase at the start of every run, and the cross-examination challenger alternates each round so neither side holds a persistent agenda-setting position. The randomly chosen orders are printed in the run header so transcripts remain reproducible if needed.

**Stateful message history per agent.** The Anthropic API requires strict `user`/`assistant` alternation. Each agent maintains its own independent `messages` list across all turns, treating the opponent's responses as incoming `user` messages. This preserves the API's role alternation while giving each agent the full debate context.

**Knowledge bases injected into system prompts.** The `knowledge/` files contain structured argument outlines with numbered premises, exact scholar citations, and prepared counter-moves. They are loaded at startup and injected verbatim into each agent's system prompt, giving agents real material to argue from rather than relying solely on parametric knowledge.

**Knowledge base parity.** The same analysis that uncovered turn-order bias also found structural advantages in the skeptic's knowledge base: one extra argument, a meta-argument (parsimony/burden of proof) applicable to every theist move, pre-built rebuttals to three specific theist arguments, and a richer set of evaluative vocabulary tools. The theist KB was rebalanced to match: (1) Argument VIII (Argument from Reason + Plantinga's EAAN) was added, giving the theist a meta-argument that turns evolutionary debunking back on naturalism itself — if natural selection produces unreliable faculties, the reasoning that leads to naturalism is equally suspect; (2) three targeted Common Objections entries were added responding to the skeptic's CSR/evolutionary debunking, historical-critical resurrection challenges, and Street's Darwinian moral dilemma; (3) six evaluative vocabulary entries were added (cumulative case, genetic fallacy, self-defeat, offensive burden-shifting, undercutting vs. rebutting defeater) to match the analytical tools already present in the skeptic vocabulary. Search query examples in `agents/theist.py` were also equalized from three to four, adding one offensive query (Paul Moser on divine hiddenness) to match the pattern of the skeptic's Oppy query against the Kalam.

**Phase-specific framing.** Each debate phase uses a different user-message template (`debate/phases.py`) that enforces the steelmanning requirement, numbered-premise structure, and citation obligations. The format is enforced through instruction, not post-processing.

**Prompt caching.** The system prompt (identity + knowledge base, ~5,000 tokens) is marked with `cache_control: ephemeral`. Since it is identical across all 7 calls per agent, it is cached after the first call and charged at ~10% of normal input price on subsequent calls.

**Pre-debate topic research.** Before the debate starts, a neutral researcher agent queries the Stanford Encyclopedia of Philosophy and PhilPapers for the specific debate topic and produces a structured brief covering the core question, key positions and their defenders, the strongest arguments on each side, core terminology, and recent scholarship. The same brief is injected verbatim into both agents' system prompts alongside their static knowledge bases, guaranteeing equal access to equally reputable sources regardless of the topic. This is particularly valuable for topics not well-covered by the static knowledge bases. The brief is also reproduced at the top of the saved transcript. Use `--no-research` to skip this step and rely on the static knowledge bases only.

**Accessibility for non-specialist readers.** The system is designed so debates are readable by people who are curious about philosophy and religion but are not academic scholars. Four measures work together: (1) agents are instructed to define technical terms (e.g., "modal ontological argument," "Bayes factor") in a parenthetical on first use; (2) each cross-examination turn opens with a plain-English sentence naming the central question at stake; (3) each cross-examination turn must include at least one concrete analogy or real-world example; (4) a reader's guide agent runs after the debate and produces a ~400-word plain-English companion covering what the debate was about, the key exchanges, each side's strongest moment, and what remains open. The saved markdown transcript also includes brief italic phase introductions explaining what each phase is before it begins.

---

## Agent Personas

### The Theist Apologist
Argues from classical Christian theism, drawing on natural theology, evidential apologetics, and Reformed epistemology. Core arguments: Kalam Cosmological Argument (Craig), Fine-Tuning (Collins, Swinburne), Ontological Argument (Plantinga's modal version), Moral Argument (Craig, Lewis), Resurrection historical evidence (N.T. Wright), Religious Experience (Alston, Swinburne), Reformed Epistemology (Plantinga), Argument from Reason / EAAN (Lewis, Reppert, Plantinga).

### The Skeptic / Naturalist
Argues from philosophical naturalism and empirical skepticism. Core arguments: Problem of Evil (Mackie, Rowe, Draper), Divine Hiddenness (Schellenberg), Parsimony/Occam's Razor (Hume, Dawkins, Oppy), Historical-Critical biblical scholarship (Ehrman), Evolutionary debunking of religion (Dennett, Boyer), Anti-Kalam (Oppy, Krauss), Anti-Fine-Tuning (Stenger, Carroll, Sober).

### The Judge
A separate agent invoked once after the debate completes. Receives the full transcript and scores each debater on: logical validity, evidential support, steelmanning quality, and argumentative progress (1–10 each). Declares a winner and identifies the debate's decisive exchanges.

---

## Extending the System

**Add a new debate persona.** Create `agents/my_agent.py` following the pattern of `agents/theist.py`, write a `knowledge/my_agent_kb.md`, and wire it into `debate/orchestrator.py`.

**Add new debate topics as presets.** The system works with any topic string; no code changes needed.

**Customize the knowledge bases.** `knowledge/theist_kb.md` and `knowledge/skeptic_kb.md` are plain markdown — edit them to add new arguments, update citations, or incorporate recently published work.

**Enable context compression for very long debates.** For `--rounds >= 20`, the message history grows large. A compression step using a fast Haiku call to summarize completed phases is planned but not yet implemented.
