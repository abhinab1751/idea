from pydantic import BaseModel, Field, validator
from typing import List, Optional
from enum import Enum

class VendorEventSchema(BaseModel):
    event_id: str = Field(..., min_length=1)
    vendor: str = Field(..., min_length=1)
    event_type: str = Field(..., min_length=1)
    severity: str = Field(default="MEDIUM")
    risk_score: float = Field(..., ge=0, le=100)
    confidence_score: float = Field(default=0.5, ge=0, le=1)
    propagation_probability: Optional[float] = Field(default=None, ge=0, le=1)
    affected_systems: List[str] = Field(default_factory=list)
    recommended_mitigations: List[str] = Field(default_factory=list)
    executive_summary: str = Field(default="")
    source: Optional[str] = Field(default=None)
    timestamp: Optional[str] = Field(default=None)
    schema_version: Optional[str] = Field(default=None, alias="_schema_version")

    @validator("severity", pre=True, always=True)
    def normalizeSeverity(cls, v):
        if not v:
            return "MEDIUM"
        normalized = v.upper()
        if normalized not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
            return "MEDIUM"
        return normalized

    @validator("vendor")
    def vendor_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError("vendor cannot be blank")
        return v.strip()

    @validator("propagation_probability", pre=True, always=True)
    def derivePropagationProbability(cls, v, values):
        if v is not None:
            return v
        risk = values.get("risk_score", 50)
        return round(min(float(risk) / 100, 1.0), 2)

    class Config:
        populate_by_name = True

class SimulationRequestSchema(BaseModel):
    attack_origin: str = Field(..., min_length=1)
    severity: str = Field(default="HIGH")
    simulation_depth: Optional[int] = Field(default=4, ge=1, le=8)
    monte_carlo_iterations: Optional[int] = Field(default=1000, ge=100, le=10000)
    apply_mitigations: Optional[bool] = Field(default=True)

class SimulationResultSchema(BaseModel):
    attack_origin: str
    attack_path: List[str]
    initial_blast_radius: int
    severity_before: str
    mitigations: List[str]
    reduced_blast_radius: int
    severity_after: str
    risk_reduction_percentage: float

def validateVendorEvent(data: dict) -> VendorEventSchema:
    return VendorEventSchema(**data)

def validateSimulationRequest(data: dict) -> SimulationRequestSchema:
    return SimulationRequestSchema(**data)