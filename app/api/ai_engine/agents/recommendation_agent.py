import json
from llm.inference_engine import InferenceEngine
from llm.prompts.recommendation_agent_prompt import RECOMMENDATION_AGENT_PROMPT

class RecommendationAgent:
    def __init__(self):
        self.inference_engine = InferenceEngine()

    async def generateMitigationRecommendations(self, event: dict, cyber_analysis: dict, severity_analysis: dict) -> dict:
        prompt = RECOMMENDATION_AGENT_PROMPT.format(
            vendor=event.get("vendor", ""),
            event_type=event.get("event_type", ""),
            attack_type=cyber_analysis.get("attack_type", ""),
            enterprise_severity=severity_analysis.get("enterprise_severity", ""),
            criticality_level=severity_analysis.get("criticality_level", ""),
            affected_systems=json.dumps(event.get("affected_systems", [])),
            lateral_movement_risk=cyber_analysis.get("lateral_movement_risk", ""),
            business_impact_score=severity_analysis.get("business_impact_score", 0),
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
                "recommended_mitigations": [
                    "Isolate affected vendor from production network",
                    "Rotate all API keys and credentials for affected vendor",
                    "Enable enhanced monitoring on affected systems",
                    "Notify security operations center immediately",
                    "Activate incident response playbook",
                ],
                "containment_actions": [
                    "Block vendor IP ranges at firewall",
                    "Revoke vendor access tokens",
                    "Enable MFA for all vendor-related accounts",
                ],
                "recovery_steps": [
                    "Conduct forensic analysis of affected systems",
                    "Restore from verified clean backups if needed",
                    "Perform vendor security assessment before re-enabling access",
                ],
                "priority": "IMMEDIATE",
                "estimated_remediation_time_hours": 24,
            }