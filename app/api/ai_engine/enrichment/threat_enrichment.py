import uuid
from datetime import datetime, timezone
from agents.orchestration_agent import OrchestrationAgent

class ThreatEnrichment:
    def __init__(self):
        self.orchestration_agent = OrchestrationAgent()
        self._threat_store: list = []
        self._max_store_size = 500

    async def enrichThreatEvent(self, event: dict) -> dict:
        if not event.get("event_id"):
            event["event_id"] = str(uuid.uuid4())

        enriched = await self.orchestration_agent.orchestrate(event)
        self._storeThreat(enriched)
        return enriched

    def _storeThreat(self, enriched_event: dict):
        self._threat_store.insert(0, enriched_event)
        if len(self._threat_store) > self._max_store_size:
            self._threat_store = self._threat_store[:self._max_store_size]

    def getLatestThreats(self, limit: int = 50) -> list:
        return self._threat_store[:limit]

    def getThreatById(self, event_id: str) -> dict | None:
        for threat in self._threat_store:
            if threat.get("event_id") == event_id:
                return threat
        return None

    def clearStore(self):
        self._threat_store = []

threat_enrichment = ThreatEnrichment()