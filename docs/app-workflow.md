# How the App Works (Overall)

A simple, end-to-end picture of what happens when you use the **Stock Market Researcher**.

## The Big Picture

```
  Browser (Frontend)              Backend (FastAPI)                 Outside Services
 ┌──────────────────┐          ┌────────────────────┐          ┌─────────────────────┐
 │  Type a question │ ───────▶ │  6 AI agents run   │ ───────▶ │  Gemini  (the AI)   │
 │  Watch live cards│ ◀─────── │  (LangGraph)       │ ◀─────── │  Qdrant  (documents)│
 │  Read the report │   live   │                    │          │  Tavily  (web search)│
 │  Manage docs     │  stream  │                    │ ───────▶ │  Postgres (saved)    │
 └──────────────────┘          └────────────────────┘          └─────────────────────┘
```

## The Two Things You Can Do

### 1. Ask a Stock Question
1. You type a question (e.g. *"Is Apple a buy?"*) and click **Analyze**.
2. The browser sends it to the backend at `POST /api/analyze`.
3. The six agents run one after another (see [`agents.md`](agents.md)).
4. As each agent works, the backend **streams** live updates to the screen, so you see
   each step appear as a card in real time.
5. The final research note (with a BUY / HOLD / SELL call) appears on the right and is
   **saved** to the Postgres database.

### 2. Manage the Knowledge Base (RAG)
The agents are smarter when they have good documents to read. In the **Knowledge Base** panel you can:
- **Upload** a file (`.pdf`, `.csv`, `.txt`, `.md`) — the backend splits it into chunks,
  turns them into vectors with Gemini, and stores them in **Qdrant**.
- **See** the list of documents already stored.
- **Delete** any document you no longer want.

## The Pieces (Tech Stack)

| Piece | Job |
|-------|-----|
| **Frontend** (HTML/CSS/JS) | The web page you interact with. |
| **Backend** (FastAPI) | Runs the agents and answers the browser. |
| **LangGraph** | Orchestrates the agents (who runs next). |
| **Gemini** | The AI brain behind each agent. |
| **Qdrant** | Stores your documents as searchable vectors (RAG). |
| **Tavily** | Live web search for up-to-date info. |
| **Postgres** | Saves the final reports. |

## How to Run It (Quick)

```bash
# 1. Start the database (project root)
docker compose up -d

# 2. Start the backend (backend/ folder)
uvicorn api.main:app --reload --port 8000

# 3. Start the frontend (frontend/ folder)
python -m http.server 5500
```

Then open **http://localhost:5500**, upload a document if you like, and click **Analyze**.

> For full setup steps (API keys, indexing), see the main [`README.md`](../README.md).
