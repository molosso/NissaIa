from pydantic import BaseModel, Field


class RecommendationRequest(BaseModel):
    patient_id: str | None = None
    doctor_id: str | None = None
    diagnosis: str | None = None
    risk_level: str = "pending"
    probability: float | None = None
    symptoms: list[str] = Field(default_factory=list)
    patient_profile: dict = Field(default_factory=dict)
    engineered_features: dict = Field(default_factory=dict)


class TreatmentRecommendation(BaseModel):
    category: str
    title: str
    details: str
    priority: str


class RecommendationResponse(BaseModel):
    diagnosis: str
    risk_level: str
    recommendations: list[TreatmentRecommendation]
