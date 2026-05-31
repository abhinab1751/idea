from fastapi import APIRouter, HTTPException
from validation.schema_validator import validateVendorEvent
from enrichment.threat_enrichment import threat_enrichment
from api.websocket.live_alert_socket import broadcast

router = APIRouter()

def normalizeIncomingEvent(payload: dict) -> dict:
    risk_score = float(payload.get("risk_score", 50))
    severity = payload.get("severity", "MEDIUM")
    if severity:
        severity = severity.upper()
    if severity not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
        severity = "MEDIUM"

    return {
        "event_id": payload.get("event_id", ""),
        "vendor": payload.get("vendor", "unknown"),
        "event_type": payload.get("event_type", "unknown"),
        "severity": severity,
        "risk_score": risk_score,
        "confidence_score": float(payload.get("confidence_score", 0.5)),
        "propagation_probability": payload.get("propagation_probability") or round(min(risk_score / 100, 1.0), 2),
        "affected_systems": payload.get("affected_systems", []),
        "recommended_mitigations": payload.get("recommended_mitigations", []),
        "executive_summary": payload.get("executive_summary", ""),
        "source": payload.get("source", ""),
        "timestamp": payload.get("timestamp", ""),
        "_schema_version": payload.get("_schema_version", ""),
    }

@router.post("/vendor-event")
async def receiveVendorEvent(payload: dict):
    try:
        normalized = normalizeIncomingEvent(payload)
        validated = validateVendorEvent(normalized)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    try:
        enriched = await threat_enrichment.enrichThreatEvent(validated.dict(by_alias=False))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Enrichment failed: {str(e)}")

    await broadcast(enriched)

    return {"status": "enriched", "event_id": enriched.get("event_id"), "data": enriched}