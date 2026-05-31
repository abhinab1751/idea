import json
from llm.inference_engine import InferenceEngine
from llm.prompts.cyber_agent_prompt import CYBER_AGENT_PROMPT

class CyberAgent:
    def __init__(self):
        self.inference_engine = InferenceEngine()

    async def runCyberAnalysis(self, event: dict) -> dict:
        prompt = CYBER_AGENT_PROMPT.format(
            vendor=event.get("vendor", ""),
            event_type=event.get("event_type", ""),
            severity=event.get("severity", ""),
            risk_score=event.get("risk_score", 0),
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
                "attack_type": "UNKNOWN",
                "lateral_movement_risk": "MEDIUM",
                "compromise_probability": 0.5,
                "attack_vector": "NETWORK",
                "attack_complexity": "HIGH",
                "privileges_required": "NONE",
                "user_interaction": "NONE",
                "scope": "UNCHANGED",
            }