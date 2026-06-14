# Backend — Stock Market Researcher API

FastAPI + LangGraph multi-agent backend. **Run every command below from inside
this `backend/` folder.**

## Layout

Each folder is one task; each module holds one class with a single public method
(helpers are private `__`), per the project rules.

```
config/        Settings (per-agent models, reflection controls)
schemas/       Pydantic models + ResearchState graph state
embeddings/    Gemini embedder (google-genai)
llm/           Gemini client, any variant (google-genai)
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
```

## 1. Create a virtual environment (inside backend/)

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

## 2. Install dependencies

```bash
pip install -r requirements.txt
```

## 3. Configure environment

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

Fill in `GEMINI_API_KEY`, `QDRANT_URL`, `QDRANT_API_KEY`, `TAVILY_API_KEY`.
Settings are loaded from `backend/.env` (the folder you run from).

## 4. Start Postgres (Docker, compose file lives in the project root)

```bash
docker compose -f ../docker-compose.yml up -d
```

Postgres listens on **port 5433** (not 5432) to avoid clashing with a local
PostgreSQL install that may already be running on your machine.

## 5. Verify Qdrant Cloud credentials

```bash
python -m qdrant.check
```

If you see `403 Forbidden`, check:

- `QDRANT_URL` must end with `:6333` (e.g. `https://xxx.aws.cloud.qdrant.io:6333`)
- `QDRANT_API_KEY` must be the **full** key from **Cluster → API Keys → Create**
  (copy it exactly when shown — do not mix cluster ID and API key)
- Regenerate the API key if unsure

On Windows SSL errors, set `QDRANT_VERIFY_SSL=false` in `.env`.

## 6. Build the Qdrant index

Indexes everything in `data/` (drop your own equity research PDFs / CSVs / notes there):

```bash
python ingest.py
```

You can also upload, list, and delete documents at runtime from the frontend, or via
the document API below.

## 7. Run the API

```bash
uvicorn api.main:app --reload --port 8000
```

- Health check: http://localhost:8000/api/health
- Streaming endpoint: `POST http://localhost:8000/api/analyze` with
  `{ "query": "..." }` returns a `text/event-stream`.
- Documents: `GET /api/documents`, `POST /api/documents` (multipart `file`),
  `DELETE /api/documents/{source}`.

CORS is open (`*`) so the separately-served frontend can call it.

## Per-agent Gemini models

Set a different Gemini variant per agent in `.env`: `RESEARCH_MODEL`, `ANALYST_MODEL`,
`TECHNICAL_MODEL`, `SENTIMENT_MODEL`, `CRITIC_MODEL`, `REPORTER_MODEL`. The Analyst's
internal self-reflection is controlled by `ANALYST_REFLECTION_PASSES` (0 disables it).

## RAG configuration

- Collection: `stock_knowledge`
- Vector size: `768` (Gemini `gemini-embedding-001`, `output_dimensionality=768`)
- Distance: Cosine
- Chunking: ~512 tokens with ~64-token overlap
