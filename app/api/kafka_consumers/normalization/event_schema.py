from pydantic import BaseModel, Field
from typing import Literal


class ThreatEvent(BaseModel):
    event_id: str
    vendor: str
    event_type: str
    severity: Literal["critical", "high", "medium", "low", "unknown"]
    risk_score: float = Field(ge=0.0, le=10.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    source: str
    timestamp: str


class NormalizedThreatEvent(BaseModel):
    event_id: str
    vendor: str
    event_type: str
    severity: Literal["critical", "high", "medium", "low", "unknown"]
    risk_score: float = Field(ge=0.0, le=10.0)
    confidence_score: float = Field(ge=0.0, le=1.0)
    source: str
    timestamp: str