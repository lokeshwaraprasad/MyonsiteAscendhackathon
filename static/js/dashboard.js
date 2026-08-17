/* ─────────────────────────────────────────────
   MARITIME AI  –  Dashboard controller
───────────────────────────────────────────── */
let lastReplayResult = null;

/* ── TOAST ── */
function showToast (message, type = 'info') {
  const container = document.getElementById('toastContainer');
  const id  = 'toast-' + Date.now();
  const bg  = type === 'error' ? 'bg-danger'
            : type === 'success' ? 'bg-success'
            : 'bg-dark border border-secondary';
  container.insertAdjacentHTML('beforeend', `
    <div id="${id}" class="toast align-items-center ${bg} text-white border-0" role="alert">
      <div class="d-flex">
        <div class="toast-body">${message}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto"
                data-bs-dismiss="toast"></button>
      </div>
    </div>`);
  const el    = document.getElementById(id);
  const toast = new bootstrap.Toast(el, { delay: 4000 });
  toast.show();
  el.addEventListener('hidden.bs.toast', () => el.remove());
}

/* ── LOADING ── */
function showLoading (show) {
  document.getElementById('loadingOverlay').classList.toggle('d-none', !show);
}

/* ── STATUS BADGE ── */
function statusBadge (status) {
  if (!status) return '<span class="text-muted small">—</span>';
  return `<span class="status-badge status-${status}">${status.toUpperCase()}</span>`;
}

/* ── FETCH HELPER ── */
async function apiFetch (url, options = {}) {
  const res  = await fetch(url, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error((data.error && data.error.message) || 'Request failed');
  return data;
}

/* ── MODAL ── */
function showModal (title, obj) {
  document.getElementById('modalTitle').textContent = title;
  document.getElementById('modalBody').textContent  =
    (typeof obj === 'string') ? obj : JSON.stringify(obj, null, 2);
  new bootstrap.Modal(document.getElementById('detailModal')).show();
}

/* ── STATS ── */
async function loadStats () {
  const data = await apiFetch('/api/stats');
  const s = data.stats;
  document.getElementById('statVessels').textContent    = s.total_vessels;
  document.getElementById('statCompliant').textContent  = s.compliant;
  document.getElementById('statViolations').textContent = s.violations;
  document.getElementById('statConflicts').textContent  = s.conflicts;
  document.getElementById('statEvents').textContent     = s.events_processed;
  document.getElementById('statBoundaries').textContent = s.boundaries;
}

/* ── VESSELS ── */
async function loadVessels () {
  const data  = await apiFetch('/api/vessels');
  const tbody = document.querySelector('#vesselTable tbody');
  const cnt   = document.getElementById('vesselCount');
  tbody.innerHTML = '';
  if (cnt) cnt.textContent = `${data.vessels.length} vessel${data.vessels.length !== 1 ? 's' : ''}`;

  data.vessels.forEach(v => {
    const pos = (v.last_latitude != null)
      ? `${v.last_latitude.toFixed(4)}, ${v.last_longitude.toFixed(4)}`
      : '—';
    const spd = (v.last_speed_knots != null) ? v.last_speed_knots + ' kn' : '—';
    const upd = v.last_timestamp
      ? new Date(v.last_timestamp).toLocaleString()
      : '—';

    tbody.insertAdjacentHTML('beforeend', `
      <tr>
        <td><code class="small">${v.vessel_id}</code></td>
        <td>${statusBadge(v.last_status)}</td>
        <td><span class="badge bg-secondary">${v.last_source || '—'}</span></td>
        <td>${spd}</td>
        <td class="text-muted">${upd}</td>
        <td class="small">${pos}</td>
        <td>
          <button class="btn btn-sm btn-outline-cyan py-0 px-2"
                  onclick="viewVessel('${v.vessel_id}')">
            <i class="bi bi-eye"></i>
          </button>
        </td>
      </tr>`);
  });

  if (window.updateMapVessels) window.updateMapVessels(data.vessels);
}

async function viewVessel (id) {
  showLoading(true);
  try {
    const data = await apiFetch(`/api/vessels/${id}/history`);
    showModal(`Vessel ${id} — History`, data);
  } finally {
    showLoading(false);
  }
}

/* ── DECISIONS / CONFLICTS / AUDIT ── */
async function loadDecisions () {
  const data = await apiFetch('/api/decisions');

  // conflicts
  const conflicts    = data.decisions.filter(d => d.status === 'Conflict');
  const conflictPanel= document.getElementById('conflictPanel');
  const conflictCnt  = document.getElementById('conflictCount');
  if (conflictCnt) conflictCnt.textContent = conflicts.length;

  conflictPanel.innerHTML = conflicts.length
    ? ''
    : '<p class="text-muted small p-2 mb-0">No active conflicts</p>';

  conflicts.forEach(d => {
    conflictPanel.insertAdjacentHTML('beforeend', `
      <div class="conflict-item"
           onclick='showModal("Conflict — ${d.event_id.slice(0,12)}…", ${JSON.stringify(d)})'>
        <div class="d-flex justify-content-between align-items-center mb-1">
          <code class="small">${d.vessel_id}</code>${statusBadge(d.status)}
        </div>
        <div class="small text-muted">${(d.reason || '').slice(0,110)}…</div>
        <div class="small mt-1">Boundary: <code>${d.boundary_id || 'N/A'}</code></div>
        <div class="small text-muted">Hash: <code>${d.decision_hash.slice(0,16)}…</code></div>
      </div>`);
  });

  // audit trail (latest 8)
  const auditPanel = document.getElementById('auditPanel');
  auditPanel.innerHTML = '';
  const recent = data.decisions.slice(0, 8);

  for (const d of recent) {
    let audit = null;
    try { audit = await apiFetch(`/api/audit/${d.event_id}`); } catch (_) {}
    const trace   = audit?.audit?.ai_decision_trace || {};
    const aiLabel = trace.gemini_used
      ? `<span class="badge bg-info text-dark ms-1" title="AI resolved">AI</span>`
      : '';
    const cached  = trace.cached
      ? `<span class="badge bg-secondary ms-1" title="Cached">cache</span>` : '';

    // Safe JSON serialisation for inline onclick
    const auditObj  = audit?.audit || d;
    const auditJSON = JSON.stringify(auditObj).replace(/\\/g,'\\\\').replace(/'/g,"\\'");

    auditPanel.insertAdjacentHTML('beforeend', `
      <div class="audit-item"
           onclick='showModal("Audit — ${d.event_id.slice(0,12)}…", JSON.parse(decodeURIComponent("${encodeURIComponent(JSON.stringify(auditObj))}")))'>
        <div class="d-flex justify-content-between align-items-center mb-1">
          <code class="small">${d.event_id.slice(0,14)}…</code>
          <div>${statusBadge(d.status)}${aiLabel}${cached}</div>
        </div>
        <div class="small">${(d.reason || '').slice(0,90)}…</div>
        <div class="small text-muted mt-1">
          <code>${d.decision_hash.slice(0,16)}…</code>
        </div>
      </div>`);
  }
}

/* ── REGULATIONS ── */
async function loadRegulations () {
  const data  = await apiFetch('/api/regulations');
  const panel = document.getElementById('regulationsPanel');
  panel.innerHTML = data.documents.length
    ? ''
    : '<p class="text-muted small mb-0">No documents ingested. Upload a PDF above.</p>';

  data.documents.forEach(doc => {
    panel.insertAdjacentHTML('beforeend', `
      <div class="doc-item">
        <div class="fw-bold small">${doc.title}</div>
        <div class="small text-muted mt-1">
          <i class="bi bi-file-earmark-pdf me-1"></i>${doc.filename}
          &nbsp;·&nbsp;
          <span class="badge bg-secondary">${doc.jurisdiction}</span>
          &nbsp;·&nbsp;${doc.chunk_count} chunks
        </div>
        <div class="small text-muted">
          Hash: <code>${doc.file_hash.slice(0,16)}…</code>
        </div>
      </div>`);
  });
}

async function reindexRegulations () {
  showLoading(true);
  try {
    const r = await apiFetch('/api/regulations/reindex', { method: 'POST' });
    showToast(`RAG index rebuilt — ${r.index_size} chunks`, 'success');
    await loadRegulations();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    showLoading(false);
  }
}

/* ── BOUNDARIES ── */
async function loadBoundaries () {
  const data  = await apiFetch('/api/boundaries');
  const panel = document.getElementById('boundariesPanel');
  panel.innerHTML = '';

  const RULE_ICON = {
    'No Anchoring'       : 'bi-anchor',
    'Permitted Transit'  : 'bi-arrow-right-circle',
    'No Fishing'         : 'bi-slash-circle',
    'Restricted Zone'    : 'bi-shield-exclamation',
    'Speed Limit'        : 'bi-speedometer',
    'Port Entry Required': 'bi-door-open',
  };

  data.boundaries.forEach(b => {
    const icon = RULE_ICON[b.rule_type] || 'bi-bounding-box';
    panel.insertAdjacentHTML('beforeend', `
      <div class="boundary-item">
        <div>
          <div class="small fw-bold">
            <i class="bi ${icon} me-1"></i>${b.name}
          </div>
          <div class="small text-muted">
            ${b.boundary_id} &nbsp;·&nbsp; ${b.jurisdiction}
          </div>
        </div>
        <div class="text-end">
          <span class="badge bg-secondary">${b.rule_type}</span>
          <div class="small text-muted mt-1">P${b.priority}</div>
        </div>
      </div>`);
  });

  if (window.updateMapBoundaries) window.updateMapBoundaries(data.boundaries);
}

/* ── HEALTH ── */
async function loadHealth () {
  const data  = await apiFetch('/api/health');
  const badge = document.getElementById('healthBadge');
  const ok    = data.status === 'healthy';

  badge.innerHTML  = `<i class="bi bi-circle-fill me-1" style="font-size:.55rem"></i>${ok ? 'System Healthy' : 'Degraded'}`;
  badge.className  = 'health-badge' + (ok ? '' : ' degraded');

  const item = (label, val) => {
    const good = val === 'up' || val === 'connected' || val === 'configured' || val === 'ready';
    const cls  = good ? 'health-ok' : 'health-warn';
    return `<div class="health-item">
      <div class="health-dot ${cls}"></div>
      <span class="text-muted">${label}:</span>
      <span class="fw-600">${val}</span>
    </div>`;
  };

  document.getElementById('systemHealth').innerHTML = `
    <div class="health-grid">
      ${item('API',         data.api)}
      ${item('Database',    data.database)}
      ${item('Gemini AI',   data.gemini)}
      ${item('Google Maps', data.google_maps)}
      ${item('RAG Index',   data.rag_index)}
      ${item('Overall',     data.status)}
    </div>
    <div class="small text-muted mt-2">
      <i class="bi bi-clock me-1"></i>${new Date(data.timestamp).toLocaleTimeString()}
    </div>`;
}

/* ── FILE UPLOADS ── */
async function uploadPdf (input) {
  if (!input.files[0]) return;
  showLoading(true);
  const fd = new FormData();
  fd.append('file', input.files[0]);
  try {
    const r = await apiFetch('/api/regulations/ingest', { method: 'POST', body: fd });
    showToast(`PDF ingested — ${r.chunks || 0} chunks`, 'success');
    await loadRegulations();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    showLoading(false);
    input.value = '';
  }
}

async function uploadBoundary (input) {
  if (!input.files[0]) return;
  showLoading(true);
  const fd = new FormData();
  fd.append('file', input.files[0]);
  try {
    const r = await apiFetch('/api/boundaries/import', { method: 'POST', body: fd });
    showToast(`${r.count} boundaries imported`, 'success');
    await loadBoundaries();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    showLoading(false);
    input.value = '';
  }
}

/* ── REFRESH ALL ── */
async function refreshAll () {
  showLoading(true);
  try {
    await Promise.all([
      loadStats(),
      loadVessels(),
      loadDecisions(),
      loadRegulations(),
      loadBoundaries(),
      loadHealth(),
    ]);
    showToast('Dashboard refreshed', 'success');
  } catch (e) {
    showToast('Refresh error: ' + e.message, 'error');
  } finally {
    showLoading(false);
  }
}

/* ── AUTO-REFRESH every 30 s ── */
let autoRefreshTimer = null;
function startAutoRefresh () {
  autoRefreshTimer = setInterval(() => {
    loadStats();
    loadVessels();
    loadDecisions();
  }, 30000);
}

/* ── INIT ── */
document.addEventListener('DOMContentLoaded', () => {
  // Pre-fill replay textarea with a working sample
  document.getElementById('replayJson').value = JSON.stringify({
    replay_timestamp: '2026-08-17T12:00:00Z',
    events: [{
      vessel_id   : 'VESSEL001',
      latitude    : 13.0827,
      longitude   : 80.2707,
      timestamp   : '2026-08-17T10:00:00Z',
      source      : 'AIS',
      speed_knots : 12
    }]
  }, null, 2);

  refreshAll().then(startAutoRefresh);
});
