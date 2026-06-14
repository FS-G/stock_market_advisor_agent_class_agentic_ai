const API_BASE = window.API_BASE || "";

const timeline = document.getElementById("timeline");
const reportEl = document.getElementById("report");
const statusPill = document.getElementById("status-pill");
const runBtn = document.getElementById("run");
const queryEl = document.getElementById("query");

const kbList = document.getElementById("kb-list");
const kbStatus = document.getElementById("kb-status");
const kbMessage = document.getElementById("kb-message");
const kbFile = document.getElementById("kb-file");
const kbUploadBtn = document.getElementById("kb-upload-btn");
const kbRefreshBtn = document.getElementById("kb-refresh-btn");

const usd = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });

const setStatus = (label, cls) => {
  statusPill.textContent = label;
  statusPill.className = `pill ${cls}`;
};

const fmtMoney = (value) =>
  value === null || value === undefined ? null : `$${usd.format(value)}`;
const fmtPct = (value) =>
  value === null || value === undefined ? null : `${(value * 100).toFixed(1)}%`;
const fmtNum = (value) =>
  value === null || value === undefined ? null : usd.format(value);

const kvBlock = (pairs) => {
  const cells = pairs
    .filter(([, value]) => value !== null && value !== undefined)
    .map(([label, value]) => `<div><span>${label}</span><b>${value}</b></div>`)
    .join("");
  return cells && `<div class="kv">${cells}</div>`;
};

const chips = (items) =>
  (items || []).map((item) => `<span class="chip">${item}</span>`).join("");

const sourcesBlock = (sources) => {
  const list = chips((sources || []).slice(0, 8));
  return list && `<div class="chips">${list}</div>`;
};

const detailBlock = (title, body) =>
  body && `<details><summary>${title}</summary>${body}</details>`;

const noteBlock = (label, text) =>
  text ? `<p class="event-note"><b>${label}:</b> ${text}</p>` : "";

const payloadRenderers = {
  research: (p) =>
    [
      `<p class="event-reason">${p.summary || ""}</p>`,
      sourcesBlock(p.sources),
      detailBlock(
        "View extracted assumptions",
        `<pre>${JSON.stringify(p.assumptions || {}, null, 2)}</pre>`
      ),
    ]
      .filter(Boolean)
      .join(""),
  analyst: (p) =>
    [
      kvBlock([
        ["Intrinsic value", fmtMoney(p.intrinsic_value)],
        ["Current price", fmtMoney(p.current_price)],
        ["Upside", fmtPct(p.upside_pct)],
        ["P/E", fmtNum(p.pe_ratio)],
        ["PEG", fmtNum(p.peg_ratio)],
        ["Div. yield", fmtPct(p.dividend_yield)],
        ["P/B", fmtNum(p.price_to_book)],
        ["Verdict", p.valuation_verdict],
      ]),
      noteBlock("Reflection", p.reflection_note),
      detailBlock(
        "View risk matrix",
        `<pre>${JSON.stringify(p.risks || [], null, 2)}</pre>`
      ),
    ]
      .filter(Boolean)
      .join(""),
  technical: (p) =>
    [
      kvBlock([
        ["Trend", p.trend],
        ["Momentum", fmtNum(p.momentum_score)],
        ["Support", fmtMoney(p.support_level)],
        ["Resistance", fmtMoney(p.resistance_level)],
      ]),
      noteBlock("Read", p.note),
      detailBlock(
        "View signals",
        `<pre>${JSON.stringify(p.signals || [], null, 2)}</pre>`
      ),
    ]
      .filter(Boolean)
      .join(""),
  sentiment: (p) =>
    [
      kvBlock([
        ["Sentiment", p.sentiment_label],
        ["Score", fmtNum(p.sentiment_score)],
        ["Analyst consensus", p.analyst_consensus],
      ]),
      noteBlock("Read", p.note),
      chips(p.news_drivers) && `<div class="chips">${chips(p.news_drivers)}</div>`,
    ]
      .filter(Boolean)
      .join(""),
  critic: (p) => {
    const score = `<div class="kv"><div><span>Evidence score</span><b>${(
      p.score ?? 0
    ).toFixed(2)}</b></div></div>`;
    const missing = chips(p.missing_facts);
    return score + (missing && `<div class="chips">${missing}</div>`);
  },
  default: () => "",
};

const handoffBlock = (target) =>
  target && target !== "end"
    ? `<div class="handoff">handoff &rarr; ${target}</div>`
    : "";

const addEvent = (event) => {
  const renderer = payloadRenderers[event.type] || payloadRenderers.default;
  const time = new Date(event.timestamp || Date.now()).toLocaleTimeString();
  const running = event.phase === "running";
  const icon = running ? '<span class="spinner"></span> ' : "";
  const card = document.createElement("div");
  card.className = `event ${running ? "event-running" : ""}`;
  card.dataset.node = event.type;
  card.innerHTML = [
    `<div class="event-head">`,
    `<span class="event-title">${icon}${event.label || event.type}</span>`,
    `<span class="event-time">${time}</span>`,
    `</div>`,
    event.reason ? `<p class="event-reason">${event.reason}</p>` : "",
    renderer(event.payload || {}),
    handoffBlock(event.handoff_to),
  ].join("");
  timeline.appendChild(card);
  timeline.scrollTop = timeline.scrollHeight;
};

const renderReport = (markdown) => {
  reportEl.classList.remove("report-empty");
  reportEl.innerHTML = window.marked.parse(markdown);
};

const addError = (event) => {
  setStatus("failed", "failed");
  reportEl.classList.add("report-empty");
  reportEl.textContent = "No report — the run failed. See the error on the left.";
  const time = new Date(event.timestamp || Date.now()).toLocaleTimeString();
  const detail = event.payload?.detail
    ? `<details><summary>Stack trace</summary><pre>${event.payload.detail}</pre></details>`
    : "";
  const card = document.createElement("div");
  card.className = "event";
  card.dataset.node = "error";
  card.innerHTML = [
    `<div class="event-head">`,
    `<span class="event-title">${event.label || "Error"}</span>`,
    `<span class="event-time">${time}</span>`,
    `</div>`,
    `<p class="event-reason">${event.reason || "The agent run failed."}</p>`,
    detail,
  ].join("");
  timeline.appendChild(card);
  timeline.scrollTop = timeline.scrollHeight;
};

const eventHandlers = {
  start: () => setStatus("running", "running"),
  done: () => setStatus("done", "done"),
  error: (event) => addError(event),
};

const handleEvent = (event) => {
  (eventHandlers[event.type] || (() => addEvent(event)))(event);
  event.report && renderReport(event.report);
};

const parseChunk = (buffer) => {
  const parts = buffer.split("\n\n");
  const rest = parts.pop();
  parts
    .map((block) => block.replace(/^data: /, "").trim())
    .filter(Boolean)
    .map((json) => JSON.parse(json))
    .forEach(handleEvent);
  return rest;
};

const streamResponse = async (response) => {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let chunk = await reader.read();
  while (!chunk.done) {
    buffer = parseChunk(buffer + decoder.decode(chunk.value, { stream: true }));
    chunk = await reader.read();
  }
};

const analyze = async () => {
  timeline.innerHTML = "";
  reportEl.classList.add("report-empty");
  reportEl.textContent = "Agents are working...";
  runBtn.disabled = true;
  setStatus("running", "running");

  const response = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: queryEl.value }),
  }).catch((err) => ({ ok: false, error: err }));

  const ok = Boolean(response.ok && response.body);
  const fail = () =>
    addError({
      label: "Request failed",
      reason: `Could not reach the backend at ${API_BASE}. Is it running? (${
        response.error?.message || response.status
      })`,
    });
  await { true: () => streamResponse(response), false: fail }[ok]();

  statusPill.textContent === "running" && setStatus("done", "done");
  runBtn.disabled = false;
};

// ---- Knowledge base (RAG document management) ----

const setKbMessage = (text, isError = false) => {
  kbMessage.textContent = text || "";
  kbMessage.className = `kb-message ${isError ? "kb-error" : ""}`;
};

const renderDocuments = (documents) => {
  kbStatus.textContent = `${documents.length} document${documents.length === 1 ? "" : "s"}`;
  if (!documents.length) {
    kbList.innerHTML = `<li class="kb-empty">No documents indexed yet. Upload one above.</li>`;
    return;
  }
  kbList.innerHTML = documents
    .map(
      (doc) => `
      <li class="kb-item">
        <div class="kb-item-info">
          <span class="kb-item-name">${doc.source}</span>
          <span class="kb-item-meta">${doc.chunks} chunk${doc.chunks === 1 ? "" : "s"}</span>
        </div>
        <button class="kb-delete" data-source="${encodeURIComponent(doc.source)}">Delete</button>
      </li>`
    )
    .join("");
};

const loadDocuments = async () => {
  try {
    const response = await fetch(`${API_BASE}/api/documents`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    renderDocuments(data.documents || []);
  } catch (err) {
    kbStatus.textContent = "unavailable";
    setKbMessage(`Could not load documents: ${err.message}`, true);
  }
};

const uploadDocument = async () => {
  const file = kbFile.files[0];
  if (!file) {
    setKbMessage("Choose a file first (.pdf, .csv, .txt, .md).", true);
    return;
  }
  kbUploadBtn.disabled = true;
  setKbMessage(`Uploading and indexing "${file.name}"...`);
  const form = new FormData();
  form.append("file", file);
  try {
    const response = await fetch(`${API_BASE}/api/documents`, {
      method: "POST",
      body: form,
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || `HTTP ${response.status}`);
    setKbMessage(`Indexed "${data.source}" into ${data.chunks} chunk(s).`);
    kbFile.value = "";
    await loadDocuments();
  } catch (err) {
    setKbMessage(`Upload failed: ${err.message}`, true);
  } finally {
    kbUploadBtn.disabled = false;
  }
};

const deleteDocument = async (source) => {
  setKbMessage(`Deleting "${decodeURIComponent(source)}"...`);
  try {
    const response = await fetch(`${API_BASE}/api/documents/${source}`, {
      method: "DELETE",
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    setKbMessage(`Deleted "${decodeURIComponent(source)}".`);
    await loadDocuments();
  } catch (err) {
    setKbMessage(`Delete failed: ${err.message}`, true);
  }
};

kbList.addEventListener("click", (event) => {
  const btn = event.target.closest(".kb-delete");
  btn && deleteDocument(btn.dataset.source);
});

runBtn.addEventListener("click", analyze);
kbUploadBtn.addEventListener("click", uploadDocument);
kbRefreshBtn.addEventListener("click", loadDocuments);

loadDocuments();
