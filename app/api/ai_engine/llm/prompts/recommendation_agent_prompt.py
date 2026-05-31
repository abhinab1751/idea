RECOMMENDATION_AGENT_PROMPT = """You are an enterprise cybersecurity mitigation AI agent.

Generate actionable mitigation recommendations for the following threat. Return ONLY a JSON object.

Threat Context:
- Vendor: {vendor}
- Event Type: {event_type}
- Attack Type: {attack_type}
- Enterprise Severity: {enterprise_severity}
- Criticality Level: {criticality_level}
- Affected Systems: {affected_systems}
- Lateral Movement Risk: {lateral_movement_risk}
- Business Impact Score: {business_impact_score}

Return ONLY this JSON structure:
{{
  "recommended_mitigations": [
    "<mitigation_action_1>",
    "<mitigation_action_2>",
    "<mitigation_action_3>",
    "<mitigation_action_4>",
    "<mitigation_action_5>"
  ],
  "containment_actions": [
    "<containment_action_1>",
    "<containment_action_2>",
    "<containment_action_3>"
  ],
  "recovery_steps": [
    "<recovery_step_1>",
    "<recovery_step_2>",
    "<recovery_step_3>"
  ],
  "priority": "<LOW|MEDIUM|HIGH|IMMEDIATE>",
  "estimated_remediation_time_hours": <integer>,
  "automation_possible": <true|false>,
  "requires_vendor_notification": <true|false>,
  "requires_regulatory_reporting": <true|false>
}}"""