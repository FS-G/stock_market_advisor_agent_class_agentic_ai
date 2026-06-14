# How the Agents Work

This app uses **six AI agents** that work together like a team of stock analysts.
Each agent has one job, does it, and then hands the work to the next agent.
This is built with **LangGraph**, which decides who works next.

## The Team

| # | Agent | What it does | Gemini model |
|---|-------|--------------|--------------|
| 1 | **Research** | Gathers facts about the stock from your documents (RAG) and the live web (Tavily). Pulls out numbers like price, earnings, and growth. | `RESEARCH_MODEL` |
| 2 | **Analyst** | Calculates the stock's fair value (DCF) and key ratios (P/E, PEG). Then **reflects** on its own work to refine it. | `ANALYST_MODEL` |
| 3 | **Technical** | Reads price trends, momentum, and support/resistance levels. | `TECHNICAL_MODEL` |
| 4 | **Sentiment** | Judges the market mood — is the news positive or negative? What do analysts say? | `SENTIMENT_MODEL` |
| 5 | **Critic** | Checks if there is enough good evidence. Scores it 0–1. | `CRITIC_MODEL` |
| 6 | **Reporter** | Writes the final research note with a clear **BUY / HOLD / SELL** call. | `REPORTER_MODEL` |

> Each agent can use a **different Gemini model**. Heavy thinkers (Research, Analyst,
> Reporter) use stronger models; quick judges (Technical, Sentiment, Critic) use faster ones.
> You set these in `backend/.env`.

## The Flow

```
   You ask a question
          │
          ▼
     Research  ──▶  Analyst  ──▶  Technical  ──▶  Sentiment  ──▶  Critic
          ▲       (fair value                                       │
          │        + reflection)                                    │
          │                                                         │
          └──── "Not enough evidence" (go research more) ◀──────────┤
                                                                    │
                                              "Good enough!" ───────┘
                                                     │
                                                     ▼
                                                 Reporter ──▶ Final Note
```

## Two Kinds of "Reflection" (Thinking Twice)

1. **Analyst self-reflection** — Before passing its work on, the Analyst critiques its
   *own* valuation: "Are my assumptions fair? Did I miss a risk?" and improves the answer.
   Controlled by `ANALYST_REFLECTION_PASSES` in `.env` (set to `0` to turn it off).

2. **Critic loop** — The Critic scores the evidence. If the score is too low, it sends
   the team **back to Research** to find the missing facts. This repeats up to
   `MAX_LOOP_DEPTH` times (default 2), then it moves on no matter what.

## How They Share Information

All agents read and write to a single shared **state** (the case file). Each agent adds
its piece — research facts, valuation, technical read, sentiment, score — and the final
state holds everything the Reporter needs to write the note.

When an agent finishes, it emits a **handoff** that names who works next. The Critic is
the only one that can choose between two paths (back to Research, or forward to Reporter).
