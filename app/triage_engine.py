"""
Triage Engine — AIOps correlation, anomaly scoring, and incident prioritization.

Core logic:
  1. Pull alerts from MockPrometheus
  2. Pull logs from MockLoki
  3. Correlate alerts sharing the same node/service/namespace (blast radius detection)
  4. Score each alert using a weighted anomaly model
  5. Return prioritized incident groups with RCA hints
"""

from typing import List, Dict, Any
from collections import defaultdict
import math


# ── Anomaly Scoring Weights ────────────────────────────────────────────────────
SEVERITY_SCORE = {"critical": 10, "warning": 5, "info": 1}
CORRELATION_BONUS = 4       # extra points when alert shares node/service with another
SERVICE_MULTIPLIER = {       # business-impact multiplier
    "payment-service": 2.0,
    "auth-service": 1.8,
    "coredns": 1.6,
    "argocd-application-controller": 1.2,
    "loki-distributor": 1.0,
    "node-exporter": 1.3,
}
DEFAULT_MULTIPLIER = 1.0

# RCA pattern library: keyword in alert name → hint
RCA_HINTS = {
    "CrashLoop":      "Pod OOMKilled or misconfigured liveness probe — check memory limits and GC settings.",
    "OOM":            "Container memory limit too low or heap leak — review JVM/app heap config.",
    "HighMemory":     "Memory growing unbounded — suspect cache eviction miss or connection pool leak.",
    "HighAPILatency": "Downstream dependency slow or DB pool exhausted — check dependency SLOs.",
    "NodeDisk":       "Docker layer accumulation or log rotation failure — run docker system prune or check logrotate.",
    "ArgocdSync":     "Deployment hook failing post-sync — check migration job logs and rollback if needed.",
    "DNS":            "Service endpoint missing from DNS — check if downstream service is running and its Service object exists.",
    "LokiIngestion":  "High-cardinality labels in application logs — audit label set and apply stream sharding.",
}


class TriageEngine:
    def __init__(self, prometheus_source, loki_source):
        self.prom = prometheus_source
        self.loki = loki_source

    # ── Public API ─────────────────────────────────────────────────────────────

    def get_active_alerts(self) -> List[Dict[str, Any]]:
        alerts = self.prom.fetch_alerts()
        for alert in alerts:
            alert["anomaly_score"] = self._score_alert(alert, alerts)
            alert["rca_hint"] = self._rca_hint(alert)
        alerts.sort(key=lambda a: a["anomaly_score"], reverse=True)
        return alerts

    def get_correlated_logs(self, service: str = "all", limit: int = 50) -> List[Dict]:
        return self.loki.fetch_logs(service=service, limit=limit)

    def run_triage(self) -> Dict[str, Any]:
        """
        Main AIOps correlation pipeline.
        Groups alerts into incidents by shared blast-radius (node or service),
        scores each group, and attaches correlated logs + RCA hints.
        """
        alerts = self.get_active_alerts()
        groups = self._correlate_into_incidents(alerts)

        incidents = []
        for group_key, group_alerts in groups.items():
            top_alert = group_alerts[0]
            service = top_alert["service"]
            logs = self.loki.fetch_logs(service=service, limit=8)
            max_score = max(a["anomaly_score"] for a in group_alerts)

            incidents.append({
                "incident_id": f"INC-{abs(hash(group_key)) % 9000 + 1000}",
                "blast_radius": group_key,
                "priority": self._priority_label(max_score),
                "anomaly_score": round(max_score, 2),
                "alert_count": len(group_alerts),
                "alerts": group_alerts,
                "correlated_logs": logs,
                "rca_summary": self._group_rca(group_alerts),
                "recommended_actions": self._recommended_actions(group_alerts),
            })

        incidents.sort(key=lambda i: i["anomaly_score"], reverse=True)

        return {
            "generated_at": self._now(),
            "total_incidents": len(incidents),
            "critical_count": sum(1 for i in incidents if i["priority"] == "P1-CRITICAL"),
            "warning_count": sum(1 for i in incidents if i["priority"] == "P2-HIGH"),
            "incidents": incidents,
        }

    def detect_anomalies(self) -> List[Dict[str, Any]]:
        """
        Simulates time-series anomaly detection on metric deltas.
        In production this would run over Prometheus range query results.
        """
        return [
            {
                "metric": "container_memory_working_set_bytes",
                "service": "payment-service",
                "anomaly_type": "spike",
                "detected_at": self._now_offset(14),
                "baseline_value": "312Mi",
                "observed_value": "498Mi",
                "deviation_pct": 59.6,
                "confidence": 0.94,
                "description": "Memory grew 59.6% above 1h rolling baseline — consistent with heap leak or OOM precursor.",
            },
            {
                "metric": "coredns_dns_requests_total",
                "service": "coredns",
                "anomaly_type": "spike",
                "detected_at": self._now_offset(5),
                "baseline_value": "2500 qps",
                "observed_value": "8400 qps",
                "deviation_pct": 236.0,
                "confidence": 0.98,
                "description": "DNS query rate 3.4x above baseline — likely caused by retry storm from payment-service failing to resolve fraud-detection-service.",
            },
            {
                "metric": "http_request_duration_seconds_p99",
                "service": "payment-service",
                "anomaly_type": "drift",
                "detected_at": self._now_offset(20),
                "baseline_value": "180ms",
                "observed_value": "4200ms",
                "deviation_pct": 2233.0,
                "confidence": 0.99,
                "description": "P99 latency degraded steadily over 20 minutes before SLA breach — correlated with memory growth and GC pauses.",
            },
            {
                "metric": "node_filesystem_avail_bytes",
                "service": "node-exporter",
                "anomaly_type": "depletion",
                "detected_at": self._now_offset(9),
                "baseline_value": "18% free",
                "observed_value": "5.9% free",
                "deviation_pct": 67.2,
                "confidence": 0.91,
                "description": "Disk free space depleting at ~0.7%/hour on gke-prod-pool-1-node-3 — projected to reach 0% in ~8 hours.",
            },
        ]

    def get_summary(self) -> Dict[str, Any]:
        alerts = self.prom.fetch_alerts()
        critical = [a for a in alerts if a["severity"] == "critical"]
        warning = [a for a in alerts if a["severity"] == "warning"]
        affected_services = list({a["service"] for a in alerts})
        affected_nodes = list({a["node"] for a in alerts})
        return {
            "status": "DEGRADED" if critical else "WARNING" if warning else "HEALTHY",
            "total_alerts": len(alerts),
            "critical_alerts": len(critical),
            "warning_alerts": len(warning),
            "affected_services": affected_services,
            "affected_nodes": affected_nodes,
            "mttr_estimate_minutes": 25,
            "on_call_engineer": "Asis Jovin A",
            "cluster": "repayx-gke-prod",
            "last_updated": self._now(),
        }

    # ── Internal Helpers ───────────────────────────────────────────────────────

    def _score_alert(self, alert: Dict, all_alerts: List[Dict]) -> float:
        base = SEVERITY_SCORE.get(alert["severity"], 1)
        multiplier = SERVICE_MULTIPLIER.get(alert["service"], DEFAULT_MULTIPLIER)

        # Correlation bonus: same node as another alert = blast radius
        same_node_count = sum(
            1 for a in all_alerts
            if a["node"] == alert["node"] and a["id"] != alert["id"]
        )
        correlation = same_node_count * CORRELATION_BONUS

        # Overshoot ratio: how far past the threshold
        if alert.get("threshold") and alert.get("value") and alert["threshold"] > 0:
            overshoot = math.log1p(alert["value"] / alert["threshold"])
        else:
            overshoot = 1.0

        return round((base + correlation) * multiplier * overshoot, 2)

    def _rca_hint(self, alert: Dict) -> str:
        for keyword, hint in RCA_HINTS.items():
            if keyword.lower() in alert["name"].lower():
                return hint
        return "Review correlated logs and metrics for this service and node."

    def _correlate_into_incidents(
        self, alerts: List[Dict]
    ) -> Dict[str, List[Dict]]:
        """Group alerts by node first (blast radius), then by service."""
        node_groups: Dict[str, List[Dict]] = defaultdict(list)
        for alert in alerts:
            node_groups[alert["node"]].append(alert)

        # If a node has only one service's alerts, group by service instead
        final: Dict[str, List[Dict]] = {}
        for node, node_alerts in node_groups.items():
            services = {a["service"] for a in node_alerts}
            if len(services) == 1:
                svc = next(iter(services))
                final[f"{svc}"] = node_alerts
            else:
                final[f"node:{node}"] = node_alerts
        return final

    def _priority_label(self, score: float) -> str:
        if score >= 30:
            return "P1-CRITICAL"
        elif score >= 15:
            return "P2-HIGH"
        elif score >= 8:
            return "P3-MEDIUM"
        else:
            return "P4-LOW"

    def _group_rca(self, alerts: List[Dict]) -> str:
        hints = list({a["rca_hint"] for a in alerts})
        return " | ".join(hints[:3])

    def _recommended_actions(self, alerts: List[Dict]) -> List[str]:
        actions = []
        names = {a["name"] for a in alerts}
        services = {a["service"] for a in alerts}

        if "KubePodCrashLooping" in names:
            actions.append("kubectl describe pod <pod> -n prod — check Events section for OOMKilled/BackOff reason")
            actions.append("kubectl logs <pod> --previous -n prod — retrieve logs from crashed container")
        if "HighMemoryUsage" in names or "HighAPILatency" in names:
            actions.append("kubectl top pod -n prod — confirm live memory/CPU usage vs limits")
            actions.append("Review JVM heap settings or connection pool config for the service")
        if "NodeDiskPressure" in names:
            actions.append("SSH to node → df -h && du -sh /var/lib/docker/* — identify top disk consumers")
            actions.append("docker system prune -f — remove dangling images and stopped containers")
        if "ArgocdSyncFailed" in names:
            actions.append("argocd app get payment-service — view sync status and diff")
            actions.append("Check post-sync migration job logs: kubectl logs job/payment-migration-v2 -n prod")
        if "DNSResolutionErrors" in names:
            actions.append("kubectl get svc fraud-detection-service -n prod — verify Service exists")
            actions.append("kubectl get endpoints fraud-detection-service -n prod — verify pods are backing the service")
        if "LokiIngestionDropped" in names:
            actions.append("Review Loki distributor config — increase ingestion rate limit or add sharding")
            actions.append("Audit high-cardinality labels in payment-service log streams")
        if not actions:
            actions.append("Review correlated logs in the Grafana Explore → Loki dashboard")
            actions.append("Check Prometheus alert history for similar past incidents")
        return actions

    def _now(self) -> str:
        from datetime import datetime
        return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    def _now_offset(self, minutes: int) -> str:
        from datetime import datetime, timedelta
        return (datetime.utcnow() - timedelta(minutes=minutes)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
