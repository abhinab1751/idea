import httpx
import os
from fastapi import APIRouter, HTTPException
from enrichment.threat_enrichment import threat_enrichment
from validation.schema_validator import validateSimulationRequest

router = APIRouter()

PROPAGATION_ENGINE_URL = os.getenv("PROPAGATION_ENGINE_URL", "http://localhost:8001")

@router.get("/latest-threats")
async def getLatestThreats(limit: int = 50):
    threats = threat_enrichment.getLatestThreats(limit=limit)
    return {"status": "ok", "count": len(threats), "threats": threats}

@router.get("/simulation-results")
async def getSimulationResults():
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{PROPAGATION_ENGINE_URL}/simulation-results")
            return response.json()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Propagation engine unavailable: {str(e)}")

@router.get("/graph-data")
async def getGraphData():
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{PROPAGATION_ENGINE_URL}/graph-data")
            return response.json()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Propagation engine unavailable: {str(e)}")

@router.post("/simulate-attack")
async def simulateAttack(payload: dict):
    try:
        validated = validateSimulationRequest(payload)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    latest_threats = threat_enrichment.getLatestThreats(limit=10)
    relevant_threat = next(
        (t for t in latest_threats if t.get("vendor", "").lower() == validated.attack_origin.lower()),
        None
    )

    simulation_payload = {
        "attack_origin": validated.attack_origin,
        "severity": validated.severity,
        "simulation_depth": validated.simulation_depth,
        "monte_carlo_iterations": validated.monte_carlo_iterations,
        "apply_mitigations": validated.apply_mitigations,
        "enriched_threat": relevant_threat,
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(f"{PROPAGATION_ENGINE_URL}/simulate-attack", json=simulation_payload)
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            return response.json()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Propagation engine unavailable: {str(e)}")