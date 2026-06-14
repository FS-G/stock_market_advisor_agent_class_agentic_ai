# Stock Market Researcher — Multi-Agent System

A LangGraph multi-agent system that answers questions like:

> "Is Apple (AAPL) a buy for a 3-year hold at its current price in 2026?"

Six specialized agents collaborate with shared state, conditional routing, and two
layers of reflection (an internal self-critique inside the Analyst plus a Critic-driven
loop). Everything the agents do (reasoning, handoffs, actions, results) is streamed
live to the frontend. Knowledge-base documents can be uploaded, listed, and deleted at
runtime from the UI.

## Architecture

```
User Query
    │
 Research ─▶ Analyst ─▶ Technical ─▶ Sentiment ─▶ Critic
    ▲        (DCF +                                  │
    │      reflection)                               │
    └──────── GapRequest (score < 0.75, loop ≤ 2) ◀──┤
                                                     │ (score ≥ 0.75)
                                                     ▼
                                                  Reporter ──▶ Research Note
```

| Agent | Model role | Tools | Output |
|-------|-----------|-------|--------|
| Research | `RESEARCH_MODEL` | Qdrant RAG, Tavily web search | `ResearchResult` (assumptions, sources) |
| Analyst | `ANALYST_MODEL` | math + LLM self-reflection | `FundamentalResult` (DCF intrinsic value, P/E, PEG, risks) |
| Technical | `TECHNICAL_MODEL` | LLM | `TechnicalResult` (trend, momentum, support/resistance) |
| Sentiment | `SENTIMENT_MODEL` | LLM | `SentimentResult` (sentiment, analyst consensus, drivers) |
| Critic | `CRITIC_MODEL` | LLM | evidence score + `GapRequest` or approval |
| Reporter | `REPORTER_MODEL` | Postgres persistence | Markdown research note with BUY/HOLD/SELL |

Each agent can use a **different Gemini variant** — set per-agent models in `backend/.env`.

## Tech Stack

FastAPI · LangGraph · Gemini (per-agent variants) · Gemini embedding-001 · Qdrant
Cloud · Tavily · Postgres (Docker) · HTML/CSS/JS frontend.

## Project Layout

```
backend/
  config/        Settings (per-agent models, reflection controls)
  schemas/       Pydantic models + ResearchState graph state
  embeddings/    Gemini embedder
  llm/           Gemini client (any variant)
  ingestion/     loader, chunker, indexer
  retrieval/     Qdrant retriever (RAG)
  documents/     runtime RAG upload / list / delete service + store
  websearch/     Tavily searcher
  agents/        research, analyst, technical, sentiment, critic, reporter
  graph/         LangGraph builder + router
  persistence/   Postgres report store
  api/           FastAPI server + SSE event stream + document routes
  data/          sample knowledge-base documents (+ data/uploads at runtime)
  ingest.py      one-shot indexing pipeline
frontend/        streamed real-time UI + knowledge-base manager
docker-compose.yml
```

## Running (two separate processes)

```bash
# 1. Database (from the project root)
docker compose up -d

# 2. Backend (from the backend/ folder)
cd backend
python -m venv .venv && .venv\Scripts\Activate.ps1   # Windows
pip install -r requirements.txt
copy .env.example .env                                # fill in API keys + models
python ingest.py                                      # build Qdrant index
uvicorn api.main:app --reload --port 8000

# 3. Frontend (from the frontend/ folder, in a second terminal)
cd frontend
python -m http.server 5500
```

Then open http://localhost:5500, manage knowledge-base documents in the **Knowledge
Base** panel, and click **Analyze**.

## RAG Configuration

- Collection: `stock_knowledge`
- Vector size: `768` (Gemini embedding-001)
- Distance: Cosine
- Chunking: ~512 tokens with ~64-token overlap
- Upload/list/delete documents from the UI, or bulk-index `data/` via `python ingest.py`.

## Notes

- **Per-agent models:** `RESEARCH_MODEL`, `ANALYST_MODEL`, `TECHNICAL_MODEL`,
  `SENTIMENT_MODEL`, `CRITIC_MODEL`, `REPORTER_MODEL` in `backend/.env`.
- **Analyst reflection:** `ANALYST_REFLECTION_PASSES` (default 1, 0 disables) controls
  how many times the Analyst critiques and refines its own valuation.
- **Critic loop:** capped at `MAX_LOOP_DEPTH` (default 2); the Critic force-approves
  at the cap.
- Reports are persisted to the `reports` table in Postgres.
- After changing the theme, recreate the DB volume if needed: `docker compose down -v && docker compose up -d`.
