from fastapi import APIRouter
from app.core.config import settings
from app.db.session import check_db_health
from app.services.llm import check_llm_health
import httpx
import redis.asyncio as redis

router = APIRouter(prefix="/health", tags=["Health"])

async def check_redis_health() -> dict:
    try:
        r = redis.from_url(settings.REDIS_URL)
        await r.ping()
        return {"status": "healthy"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

async def check_qdrant_health() -> dict:
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            res = await client.get(f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}/healthz")
            if res.status_code == 200:
                return {"status": "healthy"}
            return {"status": "unhealthy", "status_code": res.status_code}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

@router.get("")
async def health_check():
    return {"status": "ok", "version": settings.VERSION}

@router.get("/ready")
async def readiness_check():
    services = {
        "database": await check_db_health(),
        "redis": await check_redis_health(),
        "qdrant": await check_qdrant_health(),
    }

    all_healthy = all(s["status"] == "healthy" for s in services.values())
    return {
        "status": "ready" if all_healthy else "degraded",
        "services": services,
    }

@router.get("/llm")
async def llm_health():
    providers = ["openai", "gemini"]
    results = {}
    for provider in providers:
        results[provider] = await check_llm_health(provider)
    return {"status": "ok", "providers": results}
