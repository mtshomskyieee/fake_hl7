(() => {
  const POLL_MS = 10_000;

  const els = {
    profile: document.getElementById("profile"),
    event: document.getElementById("event"),
    eventWrap: document.getElementById("event-wrap"),
    start: document.getElementById("start"),
    stop: document.getElementById("stop"),
    clear: document.getElementById("clear"),
    status: document.getElementById("status"),
    list: document.getElementById("record-list"),
    count: document.getElementById("count"),
    review: document.getElementById("review"),
    reviewHint: document.getElementById("review-hint"),
  };

  /** @type {Array<any>} */
  let records = [];
  /** @type {ReturnType<typeof setInterval> | null} */
  let timer = null;
  let running = false;
  let selectedId = null;

  function syncEventVisibility() {
    const show = els.profile.value === "adt-set";
    els.eventWrap.classList.toggle("hidden", !show);
  }

  function setRunning(isRunning) {
    running = isRunning;
    els.start.disabled = isRunning;
    els.stop.disabled = !isRunning;
    els.profile.disabled = isRunning;
    els.event.disabled = isRunning;
    els.status.textContent = isRunning ? "Polling every 10s" : "Stopped — review enabled";
    els.status.classList.toggle("running", isRunning);
    els.status.classList.toggle("stopped", !isRunning && records.length > 0);
    els.reviewHint.textContent = isRunning
      ? "Stop to unlock review"
      : "Click a record to inspect";
    els.review.classList.toggle("locked", isRunning);
    renderList();
  }

  function escapeHtml(value) {
    return String(value ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }

  function formatTime(iso) {
    try {
      return new Date(iso).toLocaleTimeString();
    } catch {
      return iso;
    }
  }

  function renderList() {
    els.count.textContent = String(records.length);
    if (!records.length) {
      els.list.innerHTML =
        '<li class="empty">Press Start to fetch a record every 10 seconds.</li>';
      return;
    }

    els.list.innerHTML = records
      .map((rec, index) => {
        const selectable = !running ? "selectable" : "";
        const selected = rec.id === selectedId ? "selected" : "";
        return `
          <li class="${selectable} ${selected}" data-id="${escapeHtml(rec.id)}" data-index="${index}">
            <div class="meta">
              <span>${escapeHtml(formatTime(rec.createdAt))}</span>
              <span>${escapeHtml(rec.profile)}${rec.event ? " · " + escapeHtml(rec.event) : ""}</span>
            </div>
            <div class="summary">${escapeHtml(rec.summary)}</div>
          </li>`;
      })
      .join("");

    if (!running) {
      els.list.querySelectorAll("li.selectable").forEach((li) => {
        li.addEventListener("click", () => {
          selectedId = li.getAttribute("data-id");
          const rec = records.find((r) => r.id === selectedId);
          renderList();
          if (rec) renderReview(rec);
        });
      });
    }
  }

  function renderComponents(field) {
    const names = field.componentNames || [];
    const comps = field.components || [];
    if (!comps.length || (comps.length === 1 && !comps[0])) return "";
    const parts = comps
      .map((c, i) => {
        const label = names[i] || `C${i + 1}`;
        return `<span>${escapeHtml(label)}: <code>${escapeHtml(c)}</code></span>`;
      })
      .join(" · ");
    return `<div class="components">${parts}</div>`;
  }

  function renderSegments(segments) {
    return (segments || [])
      .map((seg) => {
        const rows = (seg.fields || [])
          .filter((f) => f.value)
          .map(
            (f) => `
            <tr>
              <th>${escapeHtml(f.index)}</th>
              <td class="fname">${escapeHtml(f.name)}</td>
              <td class="fval">${escapeHtml(f.value)}${renderComponents(f)}</td>
            </tr>`
          )
          .join("");
        return `
          <article class="seg-card">
            <h3>${escapeHtml(seg.name)}</h3>
            <table class="field-table">
              <tbody>${rows || '<tr><td colspan="3" class="fval">(no populated fields)</td></tr>'}</tbody>
            </table>
          </article>`;
      })
      .join("");
  }

  function renderFhirEntries(entries) {
    if (!entries || !entries.length) {
      return '<p class="muted">No FHIR resources.</p>';
    }
    return entries
      .map((entry) => {
        const summary = entry.summary || {};
        const rows = Object.entries(summary)
          .map(
            ([k, v]) => `
            <div>
              <span class="k">${escapeHtml(k)}</span>
              <span>${escapeHtml(typeof v === "object" ? JSON.stringify(v) : v)}</span>
            </div>`
          )
          .join("");
        return `
          <article class="fhir-card">
            <h3>${escapeHtml(entry.resourceType)} · ${escapeHtml(entry.id || "")}</h3>
            <div class="fhir-summary">${rows}</div>
          </article>`;
      })
      .join("");
  }

  function renderReview(rec) {
    els.review.classList.remove("muted");
    els.review.innerHTML = `
      <div class="meta" style="margin-bottom:0.75rem;color:var(--muted);font-size:0.85rem">
        ${escapeHtml(rec.summary)} · ${escapeHtml(rec.createdAt)}
      </div>
      <div class="section-title">HL7 v2.9.1 segments</div>
      ${renderSegments(rec.segments)}
      <div class="section-title">Raw ER7</div>
      <div class="raw-block"><pre>${escapeHtml(rec.hl7)}</pre></div>
      <div class="section-title">FHIR R5 resources</div>
      ${renderFhirEntries(rec.fhirEntries)}
      <div class="section-title">Raw FHIR Bundle</div>
      <div class="raw-block"><pre>${escapeHtml(JSON.stringify(rec.fhir, null, 2))}</pre></div>
    `;
  }

  async function fetchRecord() {
    const profile = els.profile.value;
    const params = new URLSearchParams({ profile });
    if (profile === "adt-set") {
      params.set("event", els.event.value);
    }
    const res = await fetch(`/api/records?${params.toString()}`);
    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }
    return res.json();
  }

  async function pollOnce() {
    try {
      const rec = await fetchRecord();
      records.unshift(rec);
      renderList();
      els.status.textContent = `Polling · last ${formatTime(rec.createdAt)}`;
    } catch (err) {
      els.status.textContent = `Error: ${err.message || err}`;
      els.status.classList.remove("running");
    }
  }

  async function start() {
    if (running) return;
    setRunning(true);
    await pollOnce();
    timer = setInterval(pollOnce, POLL_MS);
  }

  function stop() {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
    setRunning(false);
    if (!records.length) {
      els.status.textContent = "Idle";
      els.status.classList.remove("stopped");
      els.reviewHint.textContent = "Stop polling to inspect a record";
    }
  }

  function clearAll() {
    stop();
    records = [];
    selectedId = null;
    els.review.classList.add("muted");
    els.review.innerHTML =
      "Select a record after Stop to pretty-print segments and FHIR resources.";
    els.status.textContent = "Idle";
    els.status.classList.remove("running", "stopped");
    renderList();
  }

  els.profile.addEventListener("change", syncEventVisibility);
  els.start.addEventListener("click", start);
  els.stop.addEventListener("click", stop);
  els.clear.addEventListener("click", clearAll);

  syncEventVisibility();
  renderList();
})();
