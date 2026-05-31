from pydantic import BaseModel, Field
from typing import Optional
import uuid
from datetime import datetime, timezone


class SourceContext(BaseModel):
    source_name: str = ""
    source_type: str = ""
    source_url: str = ""


class VendorContext(BaseModel):
    vendor_id: str = ""
    vendor_name: str = ""
    vendor_category: str = ""
    vendor_tier: str = ""
    vendor_criticality: float = Field(default=0.0, ge=0.0, le=10.0)


class ThreatContext(BaseModel):
    event_type: str = ""
    threat_category: str = ""
    severity: str = "unknown"
    confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    risk_score: float = Field(default=0.0, ge=0.0, le=10.0)


class IndicatorContext(BaseModel):
    cves: list[str] = []
    ips: list[str] = []
    domains: list[str] = []
    emails: list[str] = []
    hashes: list[str] = []


class ComplianceContext(BaseModel):
    frameworks: list[str] = []
    compliance_risk: bool = False
    compliance_score: float = Field(default=0.0, ge=0.0, le=10.0)


class GraphContext(BaseModel):
    affected_vendor: str = ""
    dependency_targets: list[str] = []
    propagation_probability: float = Field(default=0.0, ge=0.0, le=1.0)


class AgentContext(BaseModel):
    summary: str = ""
    recommended_action: str = ""
    priority: str = ""


class CanonicalVendorRiskEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    source: SourceContext = Field(default_factory=SourceContext)
    vendor: VendorContext = Field(default_factory=VendorContext)
    threat: ThreatContext = Field(default_factory=ThreatContext)
    indicators: IndicatorContext = Field(default_factory=IndicatorContext)
    compliance: ComplianceContext = Field(default_factory=ComplianceContext)
    graph_context: GraphContext = Field(default_factory=GraphContext)
    agent_context: AgentContext = Field(default_factory=AgentContext)

    def to_soumen_payload(self) -> dict:
        return {
            "event_id": self.event_id,
            "vendor_name": self.vendor.vendor_name,
            "event_type": self.threat.event_type,
            "severity": self.threat.severity,
            "risk_score": self.threat.risk_score,
            "summary": self.agent_context.summary,
            "compliance_risk": self.compliance.compliance_risk,
        }

    def to_harsh_payload(self) -> dict:
        return {
            "vendor_name": self.vendor.vendor_name,
            "risk_score": self.threat.risk_score,
            "severity": self.threat.severity,
            "dependency_targets": self.graph_context.dependency_targets,
            "propagation_probability": self.graph_context.propagation_probability,
        }

    def to_abhinaba_payload(self) -> dict:
        return {
            "vendor_name": self.vendor.vendor_name,
            "risk_score": self.threat.risk_score,
            "severity": self.threat.severity,
            "business_impact_score": 0.0,
            "compliance_score": self.compliance.compliance_score,
        }


def build_canonical_event(
    event_id: str,
    timestamp: str,
    source: dict,
    vendor: dict,
    threat: dict,
    indicators: dict,
    compliance: dict,
    graph_context: dict,
    agent_context: dict,
) -> CanonicalVendorRiskEvent:
    return CanonicalVendorRiskEvent(
        event_id=event_id,
        timestamp=timestamp,
        source=SourceContext(**source),
        vendor=VendorContext(**vendor),
        threat=ThreatContext(**threat),
        indicators=IndicatorContext(**indicators),
        compliance=ComplianceContext(**compliance),
        graph_context=GraphContext(**graph_context),
        agent_context=AgentContext(**agent_context),
    )