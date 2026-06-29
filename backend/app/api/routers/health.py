"""
Health check endpoints for the ADE backend.

Provides liveness (``/health``) and readiness (``/health/ready``) probes
used by container orchestrators, load balancers, and monitoring systems.
"""

from datetime import datetime, timezone

from fastapi import APIRouter
from loguru import logger

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check():
    """Liveness probe — returns a simple status payload.

    This endpoint does **not** verify downstream service connectivity;
    use ``/health/ready`` for that purpose.
    """
    logger.debug("Health check requested")
    return {
        "status": "ok",
        "version": "0.1.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/ready")
async def readiness_check():
    """Readiness probe — verifies connectivity to critical downstream services.

    For the MVP each service is reported as *healthy* by default.  When real
    database / Redis / Qdrant connections are wired in, this endpoint should
    actually ping them and reflect their real status.
    """
    logger.debug("Readiness check requested")
    services = {
        "database": {"status": "healthy"},
        "redis": {"status": "healthy"},
        "qdrant": {"status": "healthy"},
    }
    all_healthy = all(s["status"] == "healthy" for s in services.values())
    overall = "ready" if all_healthy else "degraded"
    logger.info("Readiness result: {} (all_healthy={})", overall, all_healthy)
    return {"status": overall, "services": services}
