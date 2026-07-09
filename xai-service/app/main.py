import logging
import os
from datetime import datetime

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("xai-service")
logger.setLevel(os.getenv("LOG_LEVEL", "DEBUG").upper())

from .services.explainer import explain_contributions

app = FastAPI(title="XAI Service", version="2.0.0")

mongo_client = MongoClient(os.getenv("MONGODB_URI", "mongodb://mongo:27017/"), serverSelectionTimeoutMS=3000)
mongo_db = mongo_client[os.getenv("MONGO_XAI_DB", "xai_db")]
explanation_events = mongo_db["explanation_events"]
explanation_events.create_index([("doctor_id", ASCENDING), ("created_at", ASCENDING)])
explanation_events.create_index([("patient_id", ASCENDING), ("created_at", ASCENDING)])


@app.on_event("startup")
async def log_startup() -> None:
    logger.info("xai_startup status=ready explainer=shap-tree")


class ExplainRequest(BaseModel):
    doctor_id: str | None = None
    patient_id: str | None = None
    feature_importance: dict[str, float] = Field(default_factory=dict)
    engineered_features: dict = Field(default_factory=dict)
    probability: float
    risk_level: str


@app.get("/health")
def health():
    try:
        mongo_client.admin.command("ping")
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc
    return {"status": "ok", "service": "xai-service", "explainer": "shap-tree"}


@app.post("/explain")
def explain(payload: ExplainRequest):
    logger.debug(
        "xai_input_received doctor_id=%s patient_id=%s feature_count=%s importance_count=%s",
        payload.doctor_id,
        payload.patient_id,
        len(payload.engineered_features),
        len(payload.feature_importance),
    )
    top_factors = explain_contributions(payload.engineered_features, payload.feature_importance)
    event = {
        "doctor_id": payload.doctor_id,
        "patient_id": payload.patient_id,
        "probability": payload.probability,
        "risk_level": payload.risk_level,
        "top_factors": top_factors,
        "created_at": datetime.utcnow(),
    }
    try:
        explanation_events.insert_one(event)
    except PyMongoError:
        logger.exception("xai_persist_error patient_id=%s", payload.patient_id)

    return {
        "summary": f"Prediction {payload.risk_level} avec probabilite {round(payload.probability * 100, 1)}%",
        "top_factors": top_factors,
    }
