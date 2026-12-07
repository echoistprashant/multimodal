const SAMPLE_TOKENS = [
  { id: "t1", text: "TAX INVOICE #INV-2026-881", bbox: [0.08, 0.06, 0.88, 0.11] },
  { id: "t2", text: "Vendor: Acme Cloud Systems", bbox: [0.08, 0.14, 0.58, 0.18] },
  { id: "t3", text: "Service Item", bbox: [0.08, 0.28, 0.45, 0.32] },
  { id: "t4", text: "Amount", bbox: [0.70, 0.28, 0.90, 0.32] },
  { id: "t5", text: "Enterprise Support", bbox: [0.08, 0.36, 0.45, 0.40] },
  { id: "t6", text: "$1,200.00", bbox: [0.70, 0.36, 0.90, 0.40] },
  { id: "t7", text: "Total Amount: $1,200.00", bbox: [0.48, 0.62, 0.90, 0.67] }
];

const SAMPLES = {
  invoice: {
    docId: "demo-invoice-001",
    query: "What is the Enterprise Support cost?",
    tokens: SAMPLE_TOKENS
  },
  receipt: {
    docId: "demo-receipt-002",
    query: "What was the total paid at Whole Foods?",
    tokens: [
      { id: "r1", text: "WHOLE FOODS MARKET", bbox: [0.18, 0.06, 0.82, 0.11] },
      { id: "r2", text: "STORE #2819 CASHIER: SARAH", bbox: [0.15, 0.14, 0.85, 0.18] },
      { id: "r3", text: "Organic Almond Milk", bbox: [0.10, 0.28, 0.55, 0.32] },
      { id: "r4", text: "$4.50", bbox: [0.72, 0.28, 0.90, 0.32] },
      { id: "r5", text: "RECEIPT TOTAL: $48.75", bbox: [0.20, 0.52, 0.85, 0.57] },
      { id: "r6", text: "VISA TENDER PAID", bbox: [0.25, 0.62, 0.75, 0.66] }
    ]
  },
  medical_bill: {
    docId: "demo-medical-003",
    query: "What is the patient copayment and hospital name?",
    tokens: [
      { id: "m1", text: "ST. JUDE MEMORIAL HOSPITAL", bbox: [0.10, 0.06, 0.88, 0.11] },
      { id: "m2", text: "PATIENT NAME: John Doe", bbox: [0.10, 0.15, 0.60, 0.19] },
      { id: "m3", text: "ADMISSION DATE: 2026-10-01", bbox: [0.10, 0.23, 0.58, 0.27] },
      { id: "m4", text: "COPAYMENT: $250.00", bbox: [0.10, 0.38, 0.52, 0.42] },
      { id: "m5", text: "TOTAL BILLED: $15,400.00", bbox: [0.45, 0.60, 0.90, 0.65] }
    ]
  },
  financial_report: {
    docId: "demo-finrep-004",
    query: "What was EBITDA in Fiscal Year 2025?",
    tokens: [
      { id: "f1", text: "CONSOLIDATED INCOME STATEMENT", bbox: [0.10, 0.06, 0.90, 0.11] },
      { id: "f2", text: "FISCAL YEAR ENDED DEC 31, 2025", bbox: [0.10, 0.14, 0.72, 0.18] },
      { id: "f3", text: "BALANCE SHEET & CASH FLOWS", bbox: [0.10, 0.26, 0.68, 0.30] },
      { id: "f4", text: "EBITDA: $4,250,000", bbox: [0.10, 0.42, 0.55, 0.47] },
      { id: "f5", text: "SHAREHOLDERS EQUITY: $18,900,000", bbox: [0.10, 0.54, 0.78, 0.59] }
    ]
  },
  table: {
    docId: "demo-table-005",
    query: "How much does Block Storage SSD cost?",
    tokens: [
      { id: "tb1", text: "INVOICE #INV-TBL-900", bbox: [0.08, 0.05, 0.65, 0.10] },
      { id: "tb2", text: "Description", bbox: [0.08, 0.20, 0.36, 0.24] },
      { id: "tb3", text: "Qty", bbox: [0.45, 0.20, 0.55, 0.24] },
      { id: "tb4", text: "Amount", bbox: [0.72, 0.20, 0.90, 0.24] },
      { id: "tb5", text: "Cloud Server VM", bbox: [0.08, 0.28, 0.38, 0.32] },
      { id: "tb6", text: "2", bbox: [0.45, 0.28, 0.52, 0.32] },
      { id: "tb7", text: "$120.00", bbox: [0.72, 0.28, 0.90, 0.32] },
      { id: "tb8", text: "Block Storage SSD", bbox: [0.08, 0.36, 0.40, 0.40] },
      { id: "tb9", text: "5", bbox: [0.45, 0.36, 0.52, 0.40] },
      { id: "tb10", text: "$75.00", bbox: [0.72, 0.36, 0.90, 0.40] },
      { id: "tb11", text: "Total Amount: $195.00", bbox: [0.48, 0.56, 0.90, 0.61] }
    ]
  }
};

let currentTokens = [...SAMPLE_TOKENS];
let currentFields = [];
let activeBbox = null;
let docsProcessedCount = 0;

const tokensInput = document.getElementById("tokens-input");
const docIdInput = document.getElementById("doc-id");
const tenantIdInput = document.getElementById("tenant-id");
const ragQueryInput = document.getElementById("rag-query");
const canvas = document.getElementById("bbox-canvas");
const scanline = document.getElementById("scanline");

tokensInput.value = JSON.stringify(currentTokens, null, 2);

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function syntaxHighlightJson(obj) {
  const json = JSON.stringify(obj, null, 2);
  return escapeHtml(json).replace(
    /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)/g,
    (match) => {
      let cls = "json-num";
      if (/^"/.test(match)) {
        cls = /:$/.test(match) ? "json-key" : "json-str";
      } else if (/true|false|null/.test(match)) {
        cls = "json-bool";
      }
      return `<span class="${cls}">${match}</span>`;
    }
  );
}

function animateCounter(el, target, suffix = "", decimals = 0) {
  const start = parseFloat(el.textContent) || 0;
  const duration = 350;
  const startTime = performance.now();

  function tick(now) {
    const progress = Math.min((now - startTime) / duration, 1);
    const val = start + (target - start) * progress;
    el.textContent = val.toFixed(decimals) + suffix;
    if (progress < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

async function checkSystemInfo() {
  try {
    const res = await fetch("/api/v1/system/info");
    const data = await res.json();
    document.getElementById("system-status-text").textContent =
      `Online · Phases 1–${data.completed_phases}`;
  } catch {
    document.getElementById("system-status-text").textContent = "API Offline";
  }
}

function bboxEqual(a, b) {
  if (!a || !b || a.length !== 4 || b.length !== 4) return false;
  return a.every((v, idx) => Math.abs(v - b[idx]) < 0.002);
}

function drawBoundingBoxes(tokens, groundedFields = [], highlightedBox = null) {
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;

  // Dark paper sheet
  ctx.fillStyle = "#111613";
  ctx.fillRect(0, 0, w, h);

  // Subtle sheet border grid
  ctx.strokeStyle = "#1c241f";
  ctx.lineWidth = 1;
  ctx.strokeRect(12, 12, w - 24, h - 24);

  // Raw OCR/PDF tokens
  tokens.forEach((tok) => {
    if (!tok.bbox || tok.bbox.length !== 4) return;
    const [x0, y0, x1, y1] = tok.bbox;
    ctx.strokeStyle = "rgba(176, 186, 179, 0.28)";
    ctx.lineWidth = 1;
    ctx.strokeRect(x0 * w, y0 * h, (x1 - x0) * w, (y1 - y0) * h);
    ctx.fillStyle = "#e2eae4";
    ctx.font = "11px 'JetBrains Mono', monospace";
    ctx.fillText(tok.text, x0 * w + 4, y0 * h + 15);
  });

  // Grounded fields in electric lime (#C8F169) or danger (#f87171)
  groundedFields.forEach((f) => {
    if (!f.bbox || f.bbox.length !== 4) return;
    const [x0, y0, x1, y1] = f.bbox;
    const isHighlighted = highlightedBox && bboxEqual(f.bbox, highlightedBox);
    const strokeCol = isHighlighted ? "#7FB8F0" : f.grounded ? "#C8F169" : "#f87171";
    const fillCol = isHighlighted
      ? "rgba(127, 184, 240, 0.22)"
      : f.grounded
      ? "rgba(200, 241, 105, 0.12)"
      : "rgba(248, 113, 113, 0.12)";

    ctx.strokeStyle = strokeCol;
    ctx.lineWidth = isHighlighted ? 2.5 : 1.5;
    ctx.fillStyle = fillCol;
    ctx.fillRect(x0 * w, y0 * h, (x1 - x0) * w, (y1 - y0) * h);
    ctx.strokeRect(x0 * w, y0 * h, (x1 - x0) * w, (y1 - y0) * h);

    // Small mono field label chip
    const label = f.field_path;
    ctx.font = "9px 'JetBrains Mono', monospace";
    const tw = ctx.measureText(label).width + 6;
    ctx.fillStyle = strokeCol;
    ctx.fillRect(x0 * w, Math.max(2, y0 * h - 13), tw, 12);
    ctx.fillStyle = "#0B0E0C";
    ctx.fillText(label, x0 * w + 3, Math.max(11, y0 * h - 4));
  });

  // Explicit citation highlight if not matched to a field
  if (highlightedBox && !groundedFields.some((f) => bboxEqual(f.bbox, highlightedBox))) {
    const [x0, y0, x1, y1] = highlightedBox;
    ctx.strokeStyle = "#7FB8F0";
    ctx.lineWidth = 2.5;
    ctx.fillStyle = "rgba(127, 184, 240, 0.22)";
    ctx.fillRect(x0 * w, y0 * h, (x1 - x0) * w, (y1 - y0) * h);
    ctx.strokeRect(x0 * w, y0 * h, (x1 - x0) * w, (y1 - y0) * h);
  }
}

// Click on canvas to highlight corresponding field row
canvas.addEventListener("click", (e) => {
  if (!currentFields.length) return;
  const rect = canvas.getBoundingClientRect();
  const nx = (e.clientX - rect.left) / rect.width;
  const ny = (e.clientY - rect.top) / rect.height;

  const hit = currentFields.find(
    (f) => f.bbox && f.bbox.length === 4 && nx >= f.bbox[0] && nx <= f.bbox[2] && ny >= f.bbox[1] && ny <= f.bbox[3]
  );
  if (hit) {
    selectFieldHighlight(hit.bbox, hit.field_path);
  }
});

function selectFieldHighlight(bbox, fieldPath = null) {
  activeBbox = bbox;
  drawBoundingBoxes(currentTokens, currentFields, activeBbox);

  document.querySelectorAll(".field-row").forEach((row) => {
    const match = fieldPath
      ? row.dataset.fieldPath === fieldPath
      : row.dataset.bbox === JSON.stringify(bbox);
    row.classList.toggle("active", match);
    if (match) row.scrollIntoView({ block: "nearest", behavior: "smooth" });
  });
}

function renderFieldsList(fields) {
  const container = document.getElementById("fields-view");
  if (!fields.length) {
    container.innerHTML = `
      <div class="review-empty">
        <strong>No grounded fields returned</strong>
        <span>Try running the pipeline with structured tokens.</span>
      </div>`;
    return;
  }

  container.innerHTML = fields
    .map((f) => {
      const boxStr = JSON.stringify(f.bbox || []);
      const statusCls = f.grounded ? "sky" : "";
      const statusTxt = f.grounded ? `grounded ${(f.confidence * 100).toFixed(0)}%` : "ungrounded";
      return `
        <div class="field-row" data-field-path="${escapeHtml(f.field_path)}" data-bbox='${boxStr}'>
          <div>
            <div class="field-name">${escapeHtml(f.field_path)}</div>
            <div class="field-val">${escapeHtml(typeof f.value === "object" ? JSON.stringify(f.value) : f.value)}</div>
          </div>
          <div class="field-meta">
            <span class="mono-tag ${statusCls}">${statusTxt}</span>
          </div>
        </div>`;
    })
    .join("");

  container.querySelectorAll(".field-row").forEach((row) => {
    const path = row.dataset.fieldPath;
    const bbox = JSON.parse(row.dataset.bbox || "[]");
    row.addEventListener("mouseenter", () => drawBoundingBoxes(currentTokens, currentFields, bbox));
    row.addEventListener("mouseleave", () => drawBoundingBoxes(currentTokens, currentFields, activeBbox));
    row.addEventListener("click", () => selectFieldHighlight(bbox, path));
  });
}

function setSample(key) {
  const sample = SAMPLES[key] || SAMPLES.invoice;
  currentTokens = [...sample.tokens];
  currentFields = [];
  activeBbox = null;
  docIdInput.value = sample.docId;
  ragQueryInput.value = sample.query;
  tokensInput.value = JSON.stringify(currentTokens, null, 2);
  drawBoundingBoxes(currentTokens);

  document.querySelectorAll(".tab-btn").forEach((b) => {
    const isMatch = b.dataset.sample === key;
    b.classList.toggle("active", isMatch);
    b.setAttribute("aria-selected", String(isMatch));
  });
}

document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => setSample(btn.dataset.sample));
});

document.getElementById("btn-load-sample").addEventListener("click", () => setSample("invoice"));

document.getElementById("file-upload-input").addEventListener("change", async (e) => {
  const file = e.target.files?.[0];
  if (!file) return;
  const text = await file.text();
  try {
    const parsed = JSON.parse(text);
    if (Array.isArray(parsed)) {
      currentTokens = parsed;
    }
  } catch {
    const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean).slice(0, 15);
    currentTokens = lines.map((line, idx) => ({
      id: `u${idx + 1}`,
      text: line,
      bbox: [0.08, Number((0.06 + idx * 0.055).toFixed(3)), 0.88, Number((0.10 + idx * 0.055).toFixed(3))]
    }));
  }
  docIdInput.value = file.name.replace(/\.[^.]+$/, "");
  tokensInput.value = JSON.stringify(currentTokens, null, 2);
  drawBoundingBoxes(currentTokens);
});

// Expandable 13 phases drawer
document.getElementById("btn-toggle-phases").addEventListener("click", (e) => {
  const drawer = document.getElementById("phases-drawer");
  const open = drawer.classList.toggle("open");
  e.target.setAttribute("aria-expanded", String(open));
  e.target.textContent = open ? "− Hide 13 phases breakdown" : "+ Show all 13 phases breakdown";
});

// Fields / JSON Toggle
const btnFields = document.getElementById("toggle-fields");
const btnJson = document.getElementById("toggle-json");
const fieldsView = document.getElementById("fields-view");
const jsonPre = document.getElementById("pipeline-output");

btnFields.addEventListener("click", () => {
  btnFields.classList.add("active");
  btnJson.classList.remove("active");
  fieldsView.hidden = false;
  jsonPre.hidden = true;
});

btnJson.addEventListener("click", () => {
  btnJson.classList.add("active");
  btnFields.classList.remove("active");
  fieldsView.hidden = true;
  jsonPre.hidden = false;
});

function setStepperRunning() {
  document.querySelectorAll(".step-node").forEach((node, idx) => {
    node.classList.remove("done", "active");
    node.querySelector(".step-latency").textContent = "…";
    if (idx === 0) node.classList.add("active");
  });
}

function updateStepperFromTraces(traces = []) {
  const byStage = {};
  traces.forEach((t) => { byStage[t.stage_name] = t.latency_ms; });

  document.querySelectorAll(".step-node").forEach((node) => {
    const st = node.dataset.stage;
    node.classList.remove("active");
    if (st in byStage) {
      node.classList.add("done");
      node.querySelector(".step-latency").textContent = `${byStage[st]}ms`;
    }
  });
}

document.getElementById("btn-run-pipeline").addEventListener("click", async () => {
  const docId = docIdInput.value.trim() || "demo-invoice-001";
  const tenantId = tenantIdInput.value.trim() || "default-tenant";
  const runBtn = document.getElementById("btn-run-pipeline");
  const progressChip = document.getElementById("progress-chip");
  const groundingBadge = document.getElementById("grounding-indicator");

  let tokens = [];
  try {
    tokens = JSON.parse(tokensInput.value);
    currentTokens = tokens;
  } catch (err) {
    jsonPre.innerHTML = escapeHtml("Invalid JSON in tokens: " + err.message);
    btnJson.click();
    return;
  }

  runBtn.disabled = true;
  runBtn.textContent = "Running Pipeline…";
  scanline.classList.add("running");
  progressChip.hidden = false;
  progressChip.textContent = `Extracting… 0/${tokens.length} tokens`;
  groundingBadge.hidden = true;
  setStepperRunning();

  // Skeleton shimmer in fields view
  fieldsView.innerHTML = `
    <div class="skeleton">
      <div class="shimmer-line" style="width: 85%;"></div>
      <div class="shimmer-line" style="width: 70%;"></div>
      <div class="shimmer-line" style="width: 92%;"></div>
      <div class="shimmer-line" style="width: 60%;"></div>
    </div>`;

  try {
    const res = await fetch(`/api/v1/documents/${encodeURIComponent(docId)}/process`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        pages: [{ page_no: 1, tokens }],
        config: { tenant_id: tenantId, enable_rag_indexing: true }
      })
    });
    const data = await res.json();

    jsonPre.innerHTML = syntaxHighlightJson(data);
    document.getElementById("pipeline-verdict").textContent =
      `${data.doc_type.toUpperCase()} · ${data.approval_decision}`;
    updateStepperFromTraces(data.stage_traces || []);

    if (data.routing_report) {
      const saved = data.routing_report.estimated_savings_usd || 0;
      document.getElementById("routing-savings-tag").textContent =
        `Routing: ${data.routing_report.native_page_count ? "Native" : "OCR"} · Saved $${saved.toFixed(3)}`;
    }

    const fieldsRes = await fetch(`/api/v1/documents/${encodeURIComponent(docId)}/fields`);
    currentFields = fieldsRes.ok ? await fieldsRes.json() : [];
    renderFieldsList(currentFields);

    // Staggered bounding box reveal
    drawBoundingBoxes(currentTokens, currentFields);

    const groundingPct = Math.round((1 - (data.hallucination_rate || 0)) * 100);
    groundingBadge.textContent = `Grounding ${groundingPct}%`;
    groundingBadge.hidden = false;

    docsProcessedCount += 1;
    animateCounter(document.getElementById("m-docs"), docsProcessedCount, "", 0);
    animateCounter(document.getElementById("m-acc"), (data.composite_confidence || 0) * 100, "%", 1);
    animateCounter(document.getElementById("m-ground"), groundingPct, "%", 1);

    const totalLat = (data.stage_traces || []).reduce((acc, s) => acc + s.latency_ms, 0);
    animateCounter(document.getElementById("m-latency"), totalLat, " ms", 1);

    refreshReviews();
    refreshMetrics();
  } finally {
    scanline.classList.remove("running");
    progressChip.hidden = true;
    runBtn.disabled = false;
    runBtn.textContent = "Run Full 13-Phase Pipeline";
  }
});

// RAG Q&A with clickable bounding-box citations
document.getElementById("btn-rag-query").addEventListener("click", async () => {
  const query = ragQueryInput.value.trim();
  const tenantId = tenantIdInput.value.trim() || "default-tenant";
  const box = document.getElementById("rag-output");
  if (!query) return;

  const res = await fetch("/api/v1/rag/query", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, tenant_id: tenantId, top_k: 3 })
  });
  const data = await res.json();

  const citationsHtml = (data.citations || [])
    .map((c, idx) => {
      const bStr = JSON.stringify(c.bbox || []);
      return `
        <div class="citation-card" data-bbox='${bStr}'>
          <div>
            <div class="field-name">[${idx + 1}] Page ${c.page_no} · ${escapeHtml(c.modality)}</div>
            <div class="field-val" style="font-size: 0.78rem;">${escapeHtml(c.excerpt)}</div>
          </div>
          <span class="citation-chip">bbox [${(c.bbox || []).map((v) => v.toFixed(2)).join(", ")}]</span>
        </div>`;
    })
    .join("");

  box.innerHTML = `
    <div style="color: var(--text);">${escapeHtml(data.answer)}</div>
    <div class="citation-list">${citationsHtml}</div>`;

  box.querySelectorAll(".citation-card").forEach((card) => {
    card.addEventListener("click", () => {
      const bbox = JSON.parse(card.dataset.bbox || "[]");
      selectFieldHighlight(bbox);
      canvas.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  });
});

// Human-in-the-Loop Review Queue
async function refreshReviews() {
  const res = await fetch("/api/v1/reviews?task_status=pending");
  const data = await res.json();
  const container = document.getElementById("reviews-list");
  const countTag = document.getElementById("review-count-tag");

  const items = data.items || [];
  countTag.textContent = `${items.length} pending`;

  if (items.length === 0) {
    container.innerHTML = `
      <div class="review-empty">
        <strong>All caught up</strong>
        <span>No flagged or ungrounded fields require human verification.</span>
      </div>`;
    return;
  }

  container.innerHTML = items
    .map(
      (t) => `
      <div class="review-card">
        <div class="pane-head">
          <span class="field-name">${escapeHtml(t.field_path)} · ${escapeHtml(t.document_id)}</span>
          <span class="mono-tag">conf ${(t.confidence * 100).toFixed(0)}%</span>
        </div>
        <div class="muted" style="font-size: 0.78rem;">
          Original: <code>${escapeHtml(JSON.stringify(t.original_value))}</code> · ${escapeHtml(t.reason)}
        </div>
        <div class="rag-form">
          <input id="corr-${t.task_id}" type="text" placeholder="Corrected value..." />
          <button type="button" class="btn btn-primary btn-sm" onclick="resolveTask('${t.task_id}', false)">Approve</button>
          <button type="button" class="btn btn-secondary btn-sm" onclick="resolveTask('${t.task_id}', true)">Dismiss</button>
        </div>
      </div>`
    )
    .join("");
}

window.resolveTask = async function (taskId, dismiss = false) {
  const input = document.getElementById(`corr-${taskId}`);
  const val = input ? input.value : "";
  await fetch(`/api/v1/reviews/${taskId}/resolve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ corrected_value: val, reviewer: "ui-operator", dismiss })
  });
  refreshReviews();
};

// Live Observability Horizontal Latency Bars
async function refreshMetrics() {
  const res = await fetch("/api/v1/metrics");
  const data = await res.json();
  document.getElementById("metrics-output").innerHTML = syntaxHighlightJson(data);

  const barsEl = document.getElementById("latency-bars");
  const latencies = data.latencies || {};
  const entries = Object.entries(latencies);

  if (entries.length === 0) {
    return;
  }

  const maxMs = Math.max(...entries.map(([, v]) => v.p95_ms || v.avg_ms || 1), 1);
  barsEl.innerHTML = entries
    .map(([stage, stats]) => {
      const ratio = Math.max(0.04, Math.min(1, (stats.avg_ms || 0) / maxMs));
      return `
        <div class="bar-row">
          <span>${escapeHtml(stage)}</span>
          <div class="bar-track">
            <div class="bar-fill" style="transform: scaleX(${ratio.toFixed(3)});"></div>
          </div>
          <span style="text-align: right;">${stats.avg_ms}ms (p95 ${stats.p95_ms}ms)</span>
        </div>`;
    })
    .join("");
}

document.getElementById("btn-refresh-reviews").addEventListener("click", refreshReviews);
document.getElementById("btn-refresh-metrics").addEventListener("click", refreshMetrics);

checkSystemInfo();
drawBoundingBoxes(currentTokens);
refreshReviews();
refreshMetrics();
