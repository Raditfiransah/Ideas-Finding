"""
Prometheus metrics definitions for the ADE Backend.

Provides both default instrumentation (via ``prometheus_fastapi_instrumentator``)
and custom business-logic metrics (counters, histograms) that are incremented
by application services.
"""

from __future__ import annotations

from prometheus_client import Counter, Histogram

# ======================================================================
# Custom business-logic metrics
# ======================================================================

# -- Sessions --
ade_sessions_created_total = Counter(
    "ade_sessions_created_total",
    "Total number of deliberation sessions created",
)

ade_sessions_completed_total = Counter(
    "ade_sessions_completed_total",
    "Total number of deliberation sessions completed",
    ["status"],  # "completed" or "failed"
)

# -- Ideas --
ade_ideas_generated_total = Counter(
    "ade_ideas_generated_total",
    "Total number of ideas generated across all sessions",
)

# -- Agent calls --
ade_agent_calls_total = Counter(
    "ade_agent_calls_total",
    "Total number of LLM calls made to agents",
    ["agent_id"],
)

# -- Pipeline --
ade_pipeline_duration_seconds = Histogram(
    "ade_pipeline_duration_seconds",
    "Duration of full deliberation pipeline runs in seconds",
    buckets=[1, 5, 10, 30, 60, 120, 300, 600],
)

# -- Memory --
ade_memory_operations_total = Counter(
    "ade_memory_operations_total",
    "Total number of memory operations",
    ["operation"],  # "store", "search", "delete", "consolidate"
)


def setup_metrics_instrumentator(app) -> None:
    """Configure and attach the Prometheus instrumentator to a FastAPI app.

    Call this during application startup to enable default HTTP metrics
    (request count, latency, response size) and expose the ``/metrics``
    endpoint.

    Args:
        app: The FastAPI application instance.
    """
    from prometheus_fastapi_instrumentator import Instrumentator

    instrumentator = Instrumentator().instrument(app)
    instrumentator.expose(app, endpoint="/metrics", include_in_schema=False)
    app.state.instrumentator = instrumentator
