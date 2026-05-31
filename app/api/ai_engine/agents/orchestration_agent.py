import asyncio
import uuid
from datetime import datetime, timezone
from agents.cyber_agent import CyberAgent
from agents.severity_agent import SeverityAgent
from agents.recommendation_agent import RecommendationAgent
from agents.explanation_agent import ExplanationAgent
from agents.propagation_agent import PropagationAgent
from memory.context_manager import ContextManager

class OrchestrationAgent:
    def __init__(self):
        self.cyber_agent = CyberAgent()
        self.severity_agent = SeverityAgent()
        self.recommendation_agent = RecommendationAgent()
        self.explanation_agent = ExplanationAgent()
        self.propagation_agent = PropagationAgent()
        self.context_manager = ContextManager()

    async def orchestrate(self, event: dict) -> dict:
        event_id = event.get("event_id", str(uuid.uuid4()))

        cyber_analysis, context = await asyncio.gather(
            self.cyber_agent.runCyberAnalysis(event),
            self.context_manager.getContext(event.get("vendor", "")),
        )

        severity_analysis = await self.severity_agent.calculateEnterpriseSeverity(event, cyber_analysis)

        recommendations, propagation_params = await asyncio.gather(
            self.recommendation_agent.generateMitigationRecommendations(event, cyber_analysis, severity_analysis),
            self.propagation_agent.preparePropagationParameters(event, cyber_analysis, severity_analysis),
        )

        explanation = await self.explanation_agent.generateExecutiveSummary(
            event, cyber_analysis, severity_analysis, recommendations
        )

        enriched_event = self._mergeIntelligence(
            event, cyber_analysis, severity_analysis, recommendations, explanation, propagation_params
        )

        await self.context_manager.storeContext(event.get("vendor", ""), enriched_event)

        return enriched_event

    def _mergeIntelligence(self, event, cyber_analysis, severity_analysis, recommendations, explanation, propagation_params) -> dict:
        return {
            "event_id": event.get("event_id", str(uuid.uuid4())),
            "vendor": event.get("vendor", ""),
            "event_type": event.get("event_type", ""),
            "severity": severity_analysis.get("enterprise_severity", event.get("severity", "MEDIUM")),
            "risk_score": severity_analysis.get("adjusted_risk_score", event.get("risk_score", 50)),
            "confidence_score": event.get("confidence_score", 0.7),
            "propagation_probability": event.get("propagation_probability", propagation_params.get("lateral_spread_probability", 0.5)),
            "affected_systems": event.get("affected_systems", []),
            "recommended_mitigations": recommendations.get("recommended_mitigations", []),
            "executive_summary": explanation.get("executive_summary", ""),
            "attack_path": [],
            "risk_reduction_percentage": 0,
            "enrichment": {
                "cyber_analysis": cyber_analysis,
                "severity_analysis": severity_analysis,
                "recommendations": recommendations,
                "explanation": explanation,
                "propagation_params": propagation_params,
            },
            "enriched_at": datetime.now(timezone.utc).isoformat(),
        }