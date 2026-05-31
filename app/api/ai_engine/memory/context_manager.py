from typing import Optional
from memory.vector_store import VectorStore
import json

class ContextManager:
    def __init__(self):
        self.vector_store = VectorStore()
        self._vendor_context: dict = {}

    async def getContext(self, vendor: str) -> dict:
        local_context = self._vendor_context.get(vendor, {})
        text_query = f"vendor:{vendor} threat intelligence context"
        try:
            similar = await self.vector_store.querySimilarThreats(text_query, top_k=3)
        except Exception:
            similar = []
        return {
            "vendor": vendor,
            "recent_events_count": local_context.get("events_count", 0),
            "last_severity": local_context.get("last_severity", "UNKNOWN"),
            "historical_risk_avg": local_context.get("risk_avg", 0),
            "similar_past_threats": similar,
        }

    async def storeContext(self, vendor: str, enriched_event: dict):
        if vendor not in self._vendor_context:
            self._vendor_context[vendor] = {"events_count": 0, "risk_sum": 0, "last_severity": "UNKNOWN"}

        ctx = self._vendor_context[vendor]
        ctx["events_count"] += 1
        ctx["risk_sum"] += enriched_event.get("risk_score", 0)
        ctx["risk_avg"] = ctx["risk_sum"] / ctx["events_count"]
        ctx["last_severity"] = enriched_event.get("severity", "UNKNOWN")

        text = f"vendor:{vendor} event_type:{enriched_event.get('event_type', '')} severity:{enriched_event.get('severity', '')} summary:{enriched_event.get('executive_summary', '')}"
        metadata = {
            "vendor": vendor,
            "event_id": enriched_event.get("event_id", ""),
            "severity": enriched_event.get("severity", ""),
            "risk_score": enriched_event.get("risk_score", 0),
        }
        try:
            await self.vector_store.upsertThreat(enriched_event.get("event_id", vendor), text, metadata)
        except Exception:
            pass

    def getAllVendorContexts(self) -> dict:
        return dict(self._vendor_context)