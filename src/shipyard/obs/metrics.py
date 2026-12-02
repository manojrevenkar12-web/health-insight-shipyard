"""Prometheus metrics and OpenTelemetry tracing for the service."""

from __future__ import annotations

from opentelemetry import trace
from prometheus_client import CollectorRegistry, Counter, Histogram

tracer = trace.get_tracer("health-insight-shipyard")
REGISTRY = CollectorRegistry()
PUSHES = Counter("shipyard_pushes_total", "Pushes composed, by where the text came from", ["source"], registry=REGISTRY)
BLOCK_REASONS = Counter("shipyard_blocked_total", "Drafts rejected, by reason", ["reason"], registry=REGISTRY)
FIRST_CONTENT = Histogram(
    "shipyard_insight_first_content_seconds",
    "Time to the first rendered part of an insight",
    buckets=(0.1, 0.25, 0.5, 0.8, 1.2, 2, 4, 8),
    registry=REGISTRY,
)
