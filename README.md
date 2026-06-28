# AIOps Incident Triage Assistant

> **SRE / AIOps** · FastAPI · Prometheus · Loki · GKE · Python

A production-realistic AIOps incident triage dashboard that simulates a full SRE on-call workflow: alert ingestion from Prometheus, log correlation from Loki, anomaly scoring, blast-radius grouping, and automated runbook suggestions — all in a dark, terminal-aesthetic web UI.

![Dashboard Preview](docs/preview.png)

---

## What It Does

| Feature | Detail |
|---|---|
| **Alert ingestion** | Simulates Prometheus Alertmanager `/api/v2/alerts` — 7 realistic GKE alerts across `payment-service`, `auth-service`, `coredns`, `argocd`, and node-level |
| **AIOps correlation** | Groups alerts by blast radius (shared node/service) into correlated incident groups |
| **Anomaly scoring** | Weighted scoring model: severity + correlation bonus + service business-impact multiplier + threshold overshoot ratio |
| **Loki log correlation** | Per-service log streams attached to each incident for RCA |
| **Anomaly detection** | Time-series deviation detection (spike / drift / depletion) with confidence scores |
| **Runbook automation** | Each incident generates kubectl/CLI commands mapped to the alert pattern |
| **REST API** | 5 clean FastAPI endpoints — swappable with real Prometheus/Loki in production |

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Browser (HTML/JS)                │
│  Incident Groups │ Alert Stream │ Anomalies │ Logs  │
└──────────────┬──────────────────────────────────────┘
               │ REST (JSON)
┌──────────────▼──────────────────────────────────────┐
│               FastAPI  (app/main.py)                │
│  /api/summary  /api/alerts  /api/triage             │
│  /api/anomalies             /api/logs               │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│           Triage Engine  (app/triage_engine.py)     │
│  • Anomaly scorer    • Blast-radius correlator      │
│  • RCA hint library  • Runbook action mapper        │
└──────────────┬──────────────────────────────────────┘
               │
┌──────────────▼──────────────────────────────────────┐
│    Mock Sources  (app/mock_sources.py)              │
│  MockPrometheus  ──►  7 production-realistic alerts │
│  MockLoki        ──►  Structured logs per service   │
└─────────────────────────────────────────────────────┘
```

To connect to a **real** Prometheus/Loki, replace `MockPrometheus` and `MockLoki` with HTTP clients:

```python
# Production swap — real Prometheus
import httpx

class RealPrometheus:
    def __init__(self, base_url: str):
        self.base_url = base_url

    def fetch_alerts(self):
        r = httpx.get(f"{self.base_url}/api/v2/alerts")
        return r.json()
```

---

## Simulated Scenario

The mock data models a realistic GKE production incident cascade on `repayx-gke-prod`:

```
payment-service-7d9f8b-xk2pq on gke-prod-pool-1-node-3
  ├── KubePodCrashLooping  [CRITICAL]  — 8 restarts/15m (OOMKilled)
  ├── HighAPILatencyP99    [CRITICAL]  — 4200ms vs 500ms SLA
  └── NodeDiskPressure     [CRITICAL]  — 94% disk, inode risk

auth-service → HighMemoryUsage [WARNING] — heap cache growing unbounded
coredns → DNSResolutionErrors  [WARNING] — fraud-detection-service NXDOMAIN
argocd  → ArgocdSyncFailed     [WARNING] — post-sync migration job failed
loki    → LokiIngestionDropped [WARNING] — high-cardinality labels
```

The triage engine detects that `payment-service` and `NodeDiskPressure` share the same node, groups them into one P1 incident, and surfaces kubectl runbook commands automatically.

---

## Anomaly Scoring Formula

```python
score = (severity_base + correlation_bonus) × service_multiplier × log1p(value / threshold)
```

| Parameter | Description |
|---|---|
| `severity_base` | critical=10, warning=5, info=1 |
| `correlation_bonus` | +4 per additional alert on the same node |
| `service_multiplier` | payment-service=2.0, auth-service=1.8, coredns=1.6 |
| `log1p(overshoot)` | Logarithmic scaling of threshold breach severity |

---

## Quick Start

### Prerequisites
- Python 3.10+

### Run locally

```bash
# 1. Clone
git clone https://github.com/<your-username>/aiops-triage-assistant.git
cd aiops-triage-assistant

# 2. Install deps
pip install -r requirements.txt

# 3. Start
python run.py

# 4. Open browser
open http://localhost:8000
```

### Docker

```bash
docker build -t aiops-triage .
docker run -p 8000:8000 aiops-triage
```

---

## API Reference

| Endpoint | Description |
|---|---|
| `GET /api/summary` | Cluster health summary, on-call engineer, MTTR estimate |
| `GET /api/alerts?severity=all` | All active alerts, scored and ranked |
| `GET /api/triage` | Full AIOps incident groups with correlated logs + runbooks |
| `GET /api/anomalies` | Time-series anomaly detection results |
| `GET /api/logs?service=all&limit=50` | Loki-style log stream, filterable by service |

Interactive API docs: `http://localhost:8000/docs`

---

## Project Structure

```
aiops-triage-assistant/
├── app/
│   ├── main.py            # FastAPI app, routes
│   ├── triage_engine.py   # AIOps correlation + scoring logic
│   └── mock_sources.py    # MockPrometheus + MockLoki data
├── static/
│   ├── style.css          # Dark SRE dashboard theme
│   └── app.js             # Dashboard JS
├── templates/
│   └── index.html         # Jinja2 HTML template
├── docs/
│   └── preview.png
├── run.py                 # Entry point
├── requirements.txt
├── Dockerfile
└── README.md
```

---

## Skills Demonstrated

- **AIOps**: Event correlation, anomaly scoring, noise reduction via blast-radius grouping
- **SRE**: Alert triage workflow, blameless RCA, runbook automation
- **Python**: FastAPI, modular engine design, type hints
- **GKE/Kubernetes**: Realistic alert names, pod/node/namespace patterns, kubectl runbooks
- **Grafana Stack**: Prometheus alert schema, Loki log structure, Tempo tracing concepts
- **GitOps/ArgoCD**: ArgoCD sync failure scenario and remediation steps
- **Networking**: DNS, TCP, Ingress, CNI-level log patterns

---

## Author

**Asis Jovin A** — SRE / AIOps Engineer  
[GitHub](https://github.com/asisjovinfernando) · [LinkedIn](https://linkedin.com/in/asisjovinfernando) · Hyderabad, India
