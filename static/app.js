/**
 * AIOps Triage Assistant — Dashboard JS
 * Fetches data from FastAPI endpoints and renders the UI.
 */

// ── State ───────────────────────────────────────────────────────────────────
let allAlerts = [];
let activeSeverity = 'all';

// ── Boot ────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initTabs();
  loadAll();
  initFilters();
  document.getElementById('log-service-select').addEventListener('change', loadLogs);
});

async function loadAll() {
  await Promise.all([loadSummary(), loadTriage(), loadAlerts(), loadAnomalies(), loadLogs()]);
}

// ── Tabs ────────────────────────────────────────────────────────────────────
function initTabs() {
  document.querySelectorAll('.tab').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.remove('active'));
      btn.classList.add('active');
      document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
    });
  });
}

// ── Summary ─────────────────────────────────────────────────────────────────
async function loadSummary() {
  const d = await fetchJSON('/api/summary');
  document.getElementById('s-critical').textContent = d.critical_alerts;
  document.getElementById('s-warning').textContent  = d.warning_alerts;
  document.getElementById('s-services').textContent = d.affected_services.length;
  document.getElementById('s-nodes').textContent    = d.affected_nodes.length;
  document.getElementById('s-mttr').textContent     = d.mttr_estimate_minutes + 'm';
  document.getElementById('oncall-name').textContent = d.on_call_engineer;
  document.getElementById('last-updated').textContent = 'Updated ' + formatTime(d.last_updated);
  const pill = document.getElementById('global-status');
  pill.textContent = d.status;
  pill.className = 'status-pill ' + d.status;
}

// ── Triage / Incidents ───────────────────────────────────────────────────────
async function loadTriage() {
  const d = await fetchJSON('/api/triage');
  const el = document.getElementById('incidents-list');
  if (!d.incidents || d.incidents.length === 0) {
    el.innerHTML = '<div class="loading-msg">No active incidents.</div>';
    return;
  }
  el.innerHTML = d.incidents.map(renderIncident).join('');

  // Accordion toggle
  el.querySelectorAll('.incident-header').forEach(header => {
    header.addEventListener('click', () => {
      const body = header.nextElementSibling;
      const isOpen = body.classList.contains('open');
      header.classList.toggle('open', !isOpen);
      body.classList.toggle('open', !isOpen);
    });
  });
}

function renderIncident(inc) {
  const alertsHtml = inc.alerts.map(a => `
    <div class="sub-alert">
      <span class="sub-alert-sev ${a.severity}">${a.severity.toUpperCase()}</span>
      <div>
        <div style="font-weight:600;font-size:12px">${a.name}</div>
        <div class="sub-alert-msg">${a.message}</div>
        <div class="mono-sm" style="margin-top:3px">${a.pod} · fired ${formatTime(a.fired_at)}</div>
      </div>
    </div>
  `).join('');

  const logsHtml = (inc.correlated_logs || []).map(l => `
    <div class="mini-log-line">
      <span class="mini-log-ts">${l.ts.slice(11,19)}</span>
      <span class="mini-log-lvl ${l.level}">${l.level}</span>
      <span class="mini-log-msg">${escHtml(l.msg)}</span>
    </div>
  `).join('');

  const actionsHtml = (inc.recommended_actions || []).map(a =>
    `<div class="action-item">${escHtml(a)}</div>`
  ).join('');

  return `
    <div class="incident-card ${inc.priority}">
      <div class="incident-header">
        <span class="incident-id">${inc.incident_id}</span>
        <span class="incident-priority">${inc.priority}</span>
        <span class="incident-blast">${inc.blast_radius} <span style="color:var(--text-muted);font-size:11px">(${inc.alert_count} alert${inc.alert_count > 1 ? 's' : ''})</span></span>
        <div class="incident-score-wrap">
          <div class="incident-score-label">SCORE</div>
          <div class="incident-score">${inc.anomaly_score}</div>
        </div>
        <span class="incident-chevron">▶</span>
      </div>
      <div class="incident-body">
        <div class="incident-section-title">RCA Summary</div>
        <div class="rca-box">${escHtml(inc.rca_summary)}</div>

        <div class="incident-section-title">Alerts in Blast Radius</div>
        <div class="sub-alerts">${alertsHtml}</div>

        <div class="incident-section-title">Correlated Logs (Loki)</div>
        <div class="mini-logs">${logsHtml || '<div class="loading-msg" style="padding:10px">No logs available</div>'}</div>

        <div class="incident-section-title">Recommended Runbook Actions</div>
        <div class="actions-list">${actionsHtml}</div>
      </div>
    </div>
  `;
}

// ── Alerts ───────────────────────────────────────────────────────────────────
async function loadAlerts() {
  const d = await fetchJSON('/api/alerts');
  allAlerts = d.alerts || [];
  renderAlerts();
}

function renderAlerts() {
  const filtered = activeSeverity === 'all'
    ? allAlerts
    : allAlerts.filter(a => a.severity === activeSeverity);

  const maxScore = Math.max(...filtered.map(a => a.anomaly_score), 1);

  const rows = filtered.map(a => {
    const pct = Math.min(100, (a.anomaly_score / maxScore) * 100).toFixed(0);
    return `
      <tr>
        <td><span class="sev-badge ${a.severity}">${a.severity.toUpperCase()}</span></td>
        <td>
          <div style="font-weight:600">${a.name}</div>
          <div class="alert-rca">${a.rca_hint || ''}</div>
        </td>
        <td>
          <div style="font-weight:500">${a.service}</div>
          <div class="mono-sm">${a.namespace}</div>
        </td>
        <td class="mono-sm">${a.pod}</td>
        <td class="mono-sm">${a.node}</td>
        <td>
          <div class="score-bar-wrap">
            <span class="score-val">${a.anomaly_score}</span>
            <div class="score-bar"><div class="score-bar-fill" style="width:${pct}%"></div></div>
          </div>
        </td>
        <td class="mono-sm">${formatTime(a.fired_at)}</td>
      </tr>
    `;
  }).join('');

  document.getElementById('alerts-table-wrap').innerHTML = `
    <table class="alerts-table">
      <thead>
        <tr>
          <th>SEV</th><th>Alert / RCA Hint</th><th>Service</th>
          <th>Pod</th><th>Node</th><th>Score</th><th>Fired</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    </table>
  `;
}

function initFilters() {
  document.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeSeverity = btn.dataset.severity;
      renderAlerts();
    });
  });
}

// ── Anomalies ────────────────────────────────────────────────────────────────
async function loadAnomalies() {
  const d = await fetchJSON('/api/anomalies');
  const el = document.getElementById('anomalies-list');
  el.innerHTML = `<div class="anomalies-grid">${(d.anomalies || []).map(renderAnomaly).join('')}</div>`;
}

function renderAnomaly(a) {
  const typeClass = { spike: 'type-spike', drift: 'type-drift', depletion: 'type-depletion' }[a.anomaly_type] || '';
  return `
    <div class="anomaly-card">
      <div class="anomaly-top">
        <span class="anomaly-metric">${a.metric}</span>
        <span class="anomaly-type-badge ${typeClass}">${a.anomaly_type}</span>
      </div>
      <div class="anomaly-service">service: ${a.service} · detected ${formatTime(a.detected_at)}</div>
      <div class="anomaly-vals">
        <div>
          <div class="aval-label">Baseline</div>
          <div class="aval-num normal">${a.baseline_value}</div>
        </div>
        <div>
          <div class="aval-label">Observed</div>
          <div class="aval-num red">${a.observed_value}</div>
        </div>
      </div>
      <div class="deviation">Deviation: <span class="up">+${a.deviation_pct}%</span></div>
      <div class="anomaly-desc">${a.description}</div>
      <div class="confidence">Confidence: ${(a.confidence * 100).toFixed(0)}%</div>
    </div>
  `;
}

// ── Logs ─────────────────────────────────────────────────────────────────────
async function loadLogs() {
  const svc = document.getElementById('log-service-select').value;
  const d = await fetchJSON(`/api/logs?service=${svc}&limit=80`);
  const el = document.getElementById('logs-stream');
  el.innerHTML = (d.logs || []).map(l => `
    <div class="log-line">
      <span class="log-ts">${l.ts.replace('T', ' ').replace('Z', '')}</span>
      <span class="log-lvl ${l.level}">${l.level.padEnd(5)}</span>
      <span class="log-msg">${escHtml(l.msg)}</span>
    </div>
  `).join('') || '<div class="loading-msg">No logs for this service.</div>';
}

// ── Helpers ──────────────────────────────────────────────────────────────────
async function fetchJSON(url) {
  try {
    const r = await fetch(url);
    return await r.json();
  } catch (e) {
    console.error('Fetch failed:', url, e);
    return {};
  }
}

function formatTime(iso) {
  if (!iso) return '—';
  return iso.replace('T', ' ').replace('Z', '') + ' UTC';
}

function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}
