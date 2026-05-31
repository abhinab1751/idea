import httpx
import os
from fastapi import APIRouter
from datetime import datetime, timezone

router = APIRouter()

PROPAGATION_ENGINE_URL = os.getenv("PROPAGATION_ENGINE_URL", "http://localhost:8001")
KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")

@router.get("/health")
async def healthCheck():
    return {
        "status": "healthy",
        "service": "garuda-ai-engine",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "version": "1.0.0",
    }

@router.get("/health/detailed")
async def detailedHealthCheck():
    checks = {}

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{PROPAGATION_ENGINE_URL}/health")
            checks["propagation_engine"] = "healthy" if response.status_code == 200 else "degraded"
    except Exception:
        checks["propagation_engine"] = "unreachable"

    checks["ai_engine"] = "healthy"
    checks["memory_store"] = "healthy"

    overall = "healthy" if all(v == "healthy" for v in checks.values()) else "degraded"

    return {
        "status": overall,
        "service": "garuda-ai-engine",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "checks": checks,
    }