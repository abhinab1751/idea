import json
from llm.inference_engine import InferenceEngine
from llm.prompts.explanation_agent_prompt import EXPLANATION_AGENT_PROMPT

class ExplanationAgent:
    def __init__(self):
        self.inference_engine = InferenceEngine()

    async def generateExecutiveSummary(self, event: dict, cyber_analysis: dict, severity_analysis: dict, recommendations: dict) -> dict:
        prompt = EXPLANATION_AGENT_PROMPT.format(
            vendor=event.get("vendor", ""),
            event_type=event.get("event_type", ""),
            attack_type=cyber_analysis.get("attack_type", ""),
            enterprise_severity=severity_analysis.get("enterprise_severity", ""),
            business_impact_score=severity_analysis.get("business_impact_score", 0),
            cvss_score=severity_analysis.get("cvss_score", 0),
            affected_systems=json.dumps(event.get("affected_systems", [])),
            top_mitigation=recommendations.get("recommended_mitigations", ["No action required"])[0],
            priority=recommendations.get("priority", "MEDIUM"),
            estimated_remediation_time=recommendations.get("estimated_remediation_time_hours", 24),
        )
        response = await self.inference_engine.generate(prompt)
        parsed = self._parseResponse(response)
        return parsed

    def _parseResponse(self, response: str) -> dict:
        try:
            clean = response.strip().replace("```json", "").replace("```", "").strip()
            return json.loads(clean)
        except Exception:
            return {
                "executive_summary": "A critical security event has been detected affecting a key vendor. Immediate action is required to contain the threat and prevent propagation across enterprise systems.",
                "business_impact": "This incident poses significant risk to operational continuity and data integrity. Revenue-generating systems may be affected.",
                "technical_summary": "Threat intelligence indicates active exploitation targeting vendor infrastructure with high propagation probability.",
                "recommended_immediate_action": "Isolate affected vendor and activate incident response procedures.",
                "risk_headline": "CRITICAL VENDOR COMPROMISE DETECTED",
            }