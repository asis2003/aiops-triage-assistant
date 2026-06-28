"""
AIOps Incident Triage Assistant
FastAPI backend serving triage data from mock Prometheus/Loki sources.
"""

from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import JSONResponse
import uvicorn
import os

from app.triage_engine import TriageEngine
from app.mock_sources import MockPrometheus, MockLoki

app = FastAPI(
    title="AIOps Incident Triage Assistant",
    description="AI-driven SRE incident triage with correlated metrics, logs, and anomaly scoring.",
    version="1.0.0",
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

engine = TriageEngine(MockPrometheus(), MockLoki())


@app.get("/")
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/alerts")
async def get_alerts(severity: str = Query(default="all")):
    """Fetch active Prometheus-style alerts, optionally filtered by severity."""
    alerts = engine.get_active_alerts()
    if severity != "all":
        alerts = [a for a in alerts if a["severity"] == severity]
    return JSONResponse(content={"alerts": alerts, "total": len(alerts)})


@app.get("/api/triage")
async def get_triage_report():
    """Run AIOps correlation engine and return prioritized incident report."""
    report = engine.run_triage()
    return JSONResponse(content=report)


@app.get("/api/logs")
async def get_logs(service: str = Query(default="all"), limit: int = Query(default=50)):
    """Fetch Loki-style log lines, optionally filtered by service."""
    logs = engine.get_correlated_logs(service=service, limit=limit)
    return JSONResponse(content={"logs": logs})


@app.get("/api/anomalies")
async def get_anomalies():
    """Return detected anomalies from time-series metric analysis."""
    anomalies = engine.detect_anomalies()
    return JSONResponse(content={"anomalies": anomalies})


@app.get("/api/summary")
async def get_summary():
    """Return high-level SRE health summary for the dashboard header."""
    return JSONResponse(content=engine.get_summary())


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
