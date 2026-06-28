"""
Mock data sources simulating Prometheus /api/v1/alerts and Loki query_range responses.
In production, replace these classes with real HTTP clients pointing to your endpoints.
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any


def _ts(offset_minutes: int = 0) -> str:
    """Return ISO timestamp offset from now."""
    return (datetime.utcnow() - timedelta(minutes=offset_minutes)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )


class MockPrometheus:
    """Simulates Prometheus Alertmanager /api/v2/alerts endpoint."""

    ALERTS = [
        {
            "id": "alert-001",
            "name": "KubePodCrashLooping",
            "severity": "critical",
            "service": "payment-service",
            "namespace": "prod",
            "pod": "payment-service-7d9f8b-xk2pq",
            "node": "gke-prod-pool-1-node-3",
            "message": "Pod has been restarting 8 times in the last 15 minutes.",
            "value": 8.0,
            "threshold": 3.0,
            "unit": "restarts/15m",
            "fired_at": _ts(12),
            "labels": {"env": "prod", "team": "payments", "cluster": "repayx-gke-prod"},
        },
        {
            "id": "alert-002",
            "name": "HighMemoryUsage",
            "severity": "warning",
            "service": "auth-service",
            "namespace": "prod",
            "pod": "auth-service-5c6d9f-mn7lp",
            "node": "gke-prod-pool-1-node-1",
            "message": "Memory usage at 87% of container limit for >10 minutes.",
            "value": 87.4,
            "threshold": 80.0,
            "unit": "%",
            "fired_at": _ts(18),
            "labels": {"env": "prod", "team": "identity", "cluster": "repayx-gke-prod"},
        },
        {
            "id": "alert-003",
            "name": "HighAPILatencyP99",
            "severity": "critical",
            "service": "payment-service",
            "namespace": "prod",
            "pod": "payment-service-7d9f8b-xk2pq",
            "node": "gke-prod-pool-1-node-3",
            "message": "p99 API response latency is 4200ms, SLA threshold is 500ms.",
            "value": 4200.0,
            "threshold": 500.0,
            "unit": "ms",
            "fired_at": _ts(14),
            "labels": {"env": "prod", "team": "payments", "cluster": "repayx-gke-prod"},
        },
        {
            "id": "alert-004",
            "name": "LokiIngestionDropped",
            "severity": "warning",
            "service": "loki-distributor",
            "namespace": "monitoring",
            "pod": "loki-distributor-0",
            "node": "gke-prod-pool-2-node-1",
            "message": "Loki is dropping 12% of log streams due to ingestion rate limit.",
            "value": 12.3,
            "threshold": 5.0,
            "unit": "%",
            "fired_at": _ts(6),
            "labels": {
                "env": "prod",
                "team": "platform",
                "cluster": "repayx-gke-prod",
            },
        },
        {
            "id": "alert-005",
            "name": "NodeDiskPressure",
            "severity": "critical",
            "service": "node-exporter",
            "namespace": "kube-system",
            "pod": "node-exporter-xm9kp",
            "node": "gke-prod-pool-1-node-3",
            "message": "Disk usage at 94% on /var/lib/docker — inode exhaustion risk.",
            "value": 94.1,
            "threshold": 85.0,
            "unit": "%",
            "fired_at": _ts(9),
            "labels": {"env": "prod", "team": "platform", "cluster": "repayx-gke-prod"},
        },
        {
            "id": "alert-006",
            "name": "ArgocdSyncFailed",
            "severity": "warning",
            "service": "argocd-application-controller",
            "namespace": "argocd",
            "pod": "argocd-application-controller-0",
            "node": "gke-prod-pool-2-node-2",
            "message": "ArgoCD app 'payment-service' sync failed — OutOfSync for 8 minutes.",
            "value": 8.0,
            "threshold": 5.0,
            "unit": "minutes",
            "fired_at": _ts(8),
            "labels": {"env": "prod", "team": "platform", "cluster": "repayx-gke-prod"},
        },
        {
            "id": "alert-007",
            "name": "DNSResolutionErrors",
            "severity": "warning",
            "service": "coredns",
            "namespace": "kube-system",
            "pod": "coredns-6d8c4cb4d-bx7pn",
            "node": "gke-prod-pool-1-node-2",
            "message": "CoreDNS NXDOMAIN errors spiked 340% in last 5 minutes.",
            "value": 340.0,
            "threshold": 50.0,
            "unit": "% spike",
            "fired_at": _ts(5),
            "labels": {"env": "prod", "team": "platform", "cluster": "repayx-gke-prod"},
        },
    ]

    def fetch_alerts(self) -> List[Dict[str, Any]]:
        return self.ALERTS


class MockLoki:
    """Simulates Loki query_range log responses keyed by service."""

    LOGS: Dict[str, List[Dict[str, str]]] = {
        "payment-service": [
            {"ts": _ts(14), "level": "ERROR", "msg": "OOMKilled: container exceeded memory limit 512Mi — pod payment-service-7d9f8b-xk2pq restarted"},
            {"ts": _ts(13), "level": "ERROR", "msg": "java.lang.OutOfMemoryError: Java heap space at com.repayx.PaymentProcessor.execute(PaymentProcessor.java:247)"},
            {"ts": _ts(12), "level": "WARN",  "msg": "GC overhead limit exceeded — GC spending >98% of time, less than 2% heap recovered"},
            {"ts": _ts(11), "level": "ERROR", "msg": "Database connection pool exhausted: timeout waiting for connection after 30000ms"},
            {"ts": _ts(10), "level": "ERROR", "msg": "HTTP 503 from downstream fraud-detection-service after 4201ms — circuit breaker OPEN"},
            {"ts": _ts(9),  "level": "WARN",  "msg": "Retry attempt 3/3 for transaction TXN-8821334 — all retries exhausted"},
            {"ts": _ts(8),  "level": "ERROR", "msg": "CrashLoopBackOff: pod restarted 8 times, last exit code 137 (SIGKILL/OOM)"},
            {"ts": _ts(5),  "level": "INFO",  "msg": "Liveness probe failed: HTTP probe failed with statuscode: 503"},
        ],
        "auth-service": [
            {"ts": _ts(20), "level": "WARN",  "msg": "Memory usage crossed 80% threshold — current: 894Mi/1024Mi"},
            {"ts": _ts(18), "level": "WARN",  "msg": "JWT validation cache growing unbounded — 1.2M entries, no eviction policy set"},
            {"ts": _ts(15), "level": "ERROR", "msg": "Redis connection refused: dial tcp 10.0.1.45:6379: connect: connection refused"},
            {"ts": _ts(12), "level": "WARN",  "msg": "Token refresh rate 3x above baseline — possible client retry storm"},
            {"ts": _ts(9),  "level": "ERROR", "msg": "GC pause 4.2s — application threads stopped, request queue backing up"},
            {"ts": _ts(6),  "level": "WARN",  "msg": "Memory at 87% — approaching OOMKill threshold, recommend pod restart"},
        ],
        "coredns": [
            {"ts": _ts(6),  "level": "ERROR", "msg": "NXDOMAIN fraud-detection-service.prod.svc.cluster.local — service not found in DNS"},
            {"ts": _ts(5),  "level": "ERROR", "msg": "NXDOMAIN fraud-detection-service.prod.svc.cluster.local — repeated 847 times in 5m"},
            {"ts": _ts(4),  "level": "WARN",  "msg": "DNS query rate 8400 qps — 3.4x above normal baseline of 2500 qps"},
            {"ts": _ts(3),  "level": "ERROR", "msg": "upstream timeout resolving fraud-detection-service — no endpoints available"},
        ],
        "argocd-application-controller": [
            {"ts": _ts(9),  "level": "WARN",  "msg": "App payment-service is OutOfSync — desired: sha256:a8f3c, live: sha256:7b2e1"},
            {"ts": _ts(8),  "level": "ERROR", "msg": "Sync failed: resource Deployment/payment-service health check timeout after 300s"},
            {"ts": _ts(7),  "level": "ERROR", "msg": "Rollout hook failed: post-sync job payment-migration-v2 exited with code 1"},
            {"ts": _ts(5),  "level": "WARN",  "msg": "Auto-sync disabled after 3 consecutive sync failures — manual intervention required"},
        ],
        "loki-distributor": [
            {"ts": _ts(7),  "level": "WARN",  "msg": "Ingestion rate limit hit for tenant prod — dropping streams, rate: 45MB/s limit: 40MB/s"},
            {"ts": _ts(6),  "level": "ERROR", "msg": "12.3% of log streams dropped — high cardinality labels detected in payment-service"},
            {"ts": _ts(4),  "level": "WARN",  "msg": "Chunk encoding backlog growing — write path latency p99: 8.4s"},
        ],
        "node-exporter": [
            {"ts": _ts(10), "level": "WARN",  "msg": "Disk /var/lib/docker at 94.1% — docker overlay2 layers accumulating"},
            {"ts": _ts(8),  "level": "ERROR", "msg": "Inode usage at 91% on /var/lib/docker — risk of write failures"},
            {"ts": _ts(5),  "level": "WARN",  "msg": "Node gke-prod-pool-1-node-3 experiencing disk pressure — kubelet may evict pods"},
        ],
    }

    def fetch_logs(self, service: str, limit: int) -> List[Dict[str, str]]:
        if service == "all":
            combined = []
            for logs in self.LOGS.values():
                combined.extend(logs)
            combined.sort(key=lambda x: x["ts"], reverse=True)
            return combined[:limit]
        return self.LOGS.get(service, [])[:limit]
