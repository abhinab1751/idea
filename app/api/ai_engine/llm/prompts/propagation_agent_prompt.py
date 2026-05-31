PROPAGATION_AGENT_PROMPT = """You are a cyber propagation modeling AI agent.

Prepare propagation simulation parameters based on the threat intelligence below. Return ONLY a JSON object.

Threat Intelligence:
- Vendor: {vendor}
- Event Type: {event_type}
- Attack Type: {attack_type}
- Compromise Probability: {compromise_probability}
- Lateral Movement Risk: {lateral_movement_risk}
- Enterprise Severity: {enterprise_severity}
- Business Impact Score: {business_impact_score}
- Affected Systems: {affected_systems}
- Base Propagation Probability: {propagation_probability}

Return ONLY this JSON structure:
{{
  "simulation_depth": <integer between 2 and 6>,
  "aggressiveness_weight": <float between 0.1 and 1.0>,
  "propagation_decay_factor": <float between 0.05 and 0.5>,
  "lateral_spread_probability": <float between 0.0 and 1.0>,
  "time_to_propagate_hours": <integer between 1 and 72>,
  "affected_tiers": ["<TIER_1|TIER_2|TIER_3|TIER_4>"],
  "entry_node": "{vendor}",
  "propagation_model": "<WEIGHTED_BFS|MONTE_CARLO|PERCOLATION|SIR>",
  "monte_carlo_iterations": <integer between 500 and 5000>,
  "blast_radius_estimate": <integer between 1 and 50>,
  "high_value_targets": ["<system_name_1>", "<system_name_2>"]
}}"""