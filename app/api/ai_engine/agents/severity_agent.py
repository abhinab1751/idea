import json
from llm.inference_engine import InferenceEngine
from llm.prompts.severity_agent_prompt import SEVERITY_AGENT_PROMPT

class SeverityAgent:
    def __init__(self):
        self.inference_engine = InferenceEngine()

    async def calculateEnterpriseSeverity(self, event: dict, cyber_analysis: dict) -> dict:
        prompt = SEVERITY_AGENT_PROMPT.format(
            vendor=event.get("vendor", ""),
            event_type=event.get("event_type", ""),
            risk_score=event.get("risk_score", 0),
            confidence_score=event.get("confidence_score", 0),
            propagation_probability=event.get("propagation_probability", 0),
            attack_type=cyber_analysis.get("attack_type", ""),
            compromise_probability=cyber_analysis.get("compromise_probability", 0),
            lateral_movement_risk=cyber_analysis.get("lateral_movement_risk", ""),
            affected_systems=json.dumps(event.get("affected_systems", [])),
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
                "enterprise_severity": "HIGH",
                "criticality_level": "TIER_2",
                "risk_level": "ELEVATED",
                "cvss_score": 7.5,
                "business_impact_score": 8.0,
                "adjusted_risk_score": 75,
            }