import os
import json
import asyncio
from enrichment.threat_enrichment import threat_enrichment
from api.websocket.live_alert_socket import broadcast

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
INTELLIGENCE_TOPIC = "normalized-intelligence-events"
CONSUMER_GROUP = "garuda-ai-engine-group"

class IntelligenceConsumer:
    def __init__(self):
        self.broker = KAFKA_BROKER
        self.topic = INTELLIGENCE_TOPIC
        self.group_id = CONSUMER_GROUP
        self._running = False
        self._consumer = None

    async def start(self):
        self._running = True
        try:
            from kafka import KafkaConsumer
            self._consumer = KafkaConsumer(
                self.topic,
                bootstrap_servers=[self.broker],
                group_id=self.group_id,
                auto_offset_reset="latest",
                enable_auto_commit=True,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
            )
            await self._consumeLoop()
        except ImportError:
            await self._simulatedConsumerLoop()
        except Exception:
            await self._simulatedConsumerLoop()

    async def _consumeLoop(self):
        loop = asyncio.get_event_loop()
        while self._running:
            try:
                messages = await loop.run_in_executor(None, self._pollMessages)
                for message in messages:
                    await self._processMessage(message)
            except Exception:
                await asyncio.sleep(5)

    def _pollMessages(self):
        if not self._consumer:
            return []
        records = self._consumer.poll(timeout_ms=1000)
        messages = []
        for _, partition_records in records.items():
            for record in partition_records:
                messages.append(record.value)
        return messages

    async def _simulatedConsumerLoop(self):
        while self._running:
            await asyncio.sleep(60)

    def _normalizeArshiaEvent(self, event: dict) -> dict:
        risk_score = float(event.get("risk_score", 50))
        severity = event.get("severity", "MEDIUM")
        if severity:
            severity = severity.upper()
        if severity not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
            severity = "MEDIUM"

        return {
            "event_id": event.get("event_id", ""),
            "vendor": event.get("vendor", "unknown"),
            "event_type": event.get("event_type", "unknown"),
            "severity": severity,
            "risk_score": risk_score,
            "confidence_score": float(event.get("confidence_score", 0.5)),
            "propagation_probability": event.get("propagation_probability") or round(min(risk_score / 100, 1.0), 2),
            "affected_systems": event.get("affected_systems", []),
            "recommended_mitigations": event.get("recommended_mitigations", []),
            "executive_summary": event.get("executive_summary", ""),
            "source": event.get("source", ""),
            "timestamp": event.get("timestamp", ""),
        }

    async def _processMessage(self, event: dict):
        try:
            normalized = self._normalizeArshiaEvent(event)
            enriched = await threat_enrichment.enrichThreatEvent(normalized)
            await broadcast(enriched)
        except Exception:
            pass

    async def stop(self):
        self._running = False
        if self._consumer:
            self._consumer.close()