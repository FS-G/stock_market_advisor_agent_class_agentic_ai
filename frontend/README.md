# Frontend — Stock Market Researcher UI

A dependency-free HTML/CSS/JS app that streams live agent activity (reasoning,
handoffs, actions, results), renders the final Markdown research note, and manages
RAG knowledge-base documents (upload / list / delete) in the **Knowledge Base** panel.
**Run every command below from inside this `frontend/` folder.**

## 1. Point it at your backend

Open `index.html` and set the backend URL (defaults to the local backend):

```html
<script>
  window.API_BASE = "http://localhost:8000";
</script>
```

## 2. Serve the folder

The frontend is fully static — serve it with any static file server from inside
this folder.

Python (built-in):

```bash
python -m http.server 5500
```

Node (if you prefer):

```bash
npx serve -l 5500
```

Then open http://localhost:5500 and click **Analyze**.

## Notes

- The backend must be running (see `../backend/README.md`) and reachable at
  `window.API_BASE`. CORS is already enabled on the backend.
- Opening `index.html` directly via `file://` will not work for the streaming
  fetch — use a static server as above.
- Each agent event is rendered as its own timestamped, color-coded card in the
  "Live Agent Activity" panel as it happens.
- The **Knowledge Base** panel lists indexed documents, uploads new ones
  (`.pdf`, `.csv`, `.txt`, `.md`), and deletes them — all backed by the document API.
