import json
from llm.inference_engine import InferenceEngine
from llm.prompts.propagation_agent_prompt import PROPAGATION_AGENT_PROMPT

class PropagationAgent:
    def __init__(self):
        self.inference_engine = InferenceEngine()

    async def preparePropagationParameters(self, event: dict, cyber_analysis: dict, severity_analysis: dict) -> dict:
        prompt = PROPAGATION_AGENT_PROMPT.format(
            vendor=event.get("vendor", ""),
            event_type=event.get("event_type", ""),
            attack_type=cyber_analysis.get("attack_type", ""),
            compromise_probability=cyber_analysis.get("compromise_probability", 0.5),
            lateral_movement_risk=cyber_analysis.get("lateral_movement_risk", "MEDIUM"),
            enterprise_severity=severity_analysis.get("enterprise_severity", "HIGH"),
            business_impact_score=severity_analysis.get("business_impact_score", 0),
            affected_systems=json.dumps(event.get("affected_systems", [])),
            propagation_probability=event.get("propagation_probability", 0.5),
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
                "simulation_depth": 4,
                "aggressiveness_weight": 0.75,
                "propagation_decay_factor": 0.15,
                "lateral_spread_probability": 0.6,
                "time_to_propagate_hours": 6,
                "affected_tiers": ["TIER_1", "TIER_2"],
                "entry_node": "UNKNOWN_VENDOR",
                "propagation_model": "WEIGHTED_BFS",
                "monte_carlo_iterations": 1000,
            }