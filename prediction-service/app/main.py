import logging
import os
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("prediction-service")
logger.setLevel(os.getenv("LOG_LEVEL", "DEBUG").upper())

from .schemas import PredictionRequest, PredictionResponse
from .services.model import MODEL_VERSION, build_recommendations, classify_risk, confidence_from_inputs, infer
from .services.preprocessing import preprocess_features

mongo_client = MongoClient(os.getenv("MONGODB_URI", "mongodb://mongo:27017/"), serverSelectionTimeoutMS=3000)
mongo_db = mongo_client[os.getenv("MONGO_PREDICTION_DB", "prediction_db")]
prediction_events = mongo_db["prediction_events"]
prediction_events.create_index([("doctor_id", ASCENDING), ("created_at", ASCENDING)])
prediction_events.create_index([("patient_id", ASCENDING), ("created_at", ASCENDING)])

app = FastAPI(title="Prediction Service", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    try:
        mongo_client.admin.command("ping")
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc
    return {"status": "ok", "service": "prediction-service", "model_version": MODEL_VERSION}


@app.post("/predict", response_model=PredictionResponse)
def predict(payload: PredictionRequest):
    logger.debug(
        "prediction_input_received doctor_id=%s patient_id=%s feature_keys=%s",
        payload.doctor_id,
        payload.patient_id,
        sorted(payload.features.keys()),
    )
    if not payload.patient_id or not payload.doctor_id:
        raise HTTPException(status_code=400, detail="patient_id et doctor_id sont obligatoires.")
    if not payload.features:
        raise HTTPException(status_code=400, detail="Les variables cliniques sont obligatoires.")

    try:
        engineered = preprocess_features(payload.features, payload.patient_profile)
        logger.debug("prediction_engineered_features patient_id=%s feature_count=%s", payload.patient_id, len(engineered))
        probability, feature_importance, clinical = infer(engineered)
        risk_level = classify_risk(probability)
        confidence = confidence_from_inputs(engineered)
    except Exception as exc:
        logger.exception("prediction_failed patient_id=%s", payload.patient_id)
        raise HTTPException(status_code=500, detail=f"Erreur prediction-service: {exc}") from exc

    event = {
        "doctor_id": payload.doctor_id,
        "patient_id": payload.patient_id,
        "probability": probability,
        "risk_level": risk_level,
        "confidence": confidence,
        "model_version": MODEL_VERSION,
        "engineered_features": engineered,
        "feature_importance": feature_importance,
        "created_at": datetime.utcnow(),
    }

    try:
        prediction_events.insert_one(event)
    except PyMongoError:
        logger.exception("prediction_persist_error patient_id=%s", payload.patient_id)

    logger.info(
        "prediction_generated patient_id=%s doctor_id=%s probability=%s risk=%s",
        payload.patient_id,
        payload.doctor_id,
        probability,
        risk_level,
    )

    return PredictionResponse(
        probability=probability,
        risk_level=risk_level,
        confidence=confidence,
        model_version=MODEL_VERSION,
        engineered_features=engineered,
        feature_importance=feature_importance,
        recommendations=build_recommendations(risk_level),
        clinical=clinical,
    )
