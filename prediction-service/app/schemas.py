from pydantic import BaseModel, Field
from typing import Any

class PredictionRequest(BaseModel):
    patient_id: str | None = None
    doctor_id: str | None = None
    features: dict[str, float | str | None] = Field(default_factory=dict)
    patient_profile: dict = Field(default_factory=dict)
    symptoms: list[str] = Field(default_factory=list)


class PredictionResponse(BaseModel):
    probability: float
    risk_level: str
    confidence: float
    model_version: str
    engineered_features: dict
    feature_importance: dict[str, float]
    recommendations: list[str]
    clinical: dict[str, Any]
  

