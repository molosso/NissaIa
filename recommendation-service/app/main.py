import logging
import os
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

from .schemas import RecommendationRequest, RecommendationResponse
from .services.rules import build_treatment_recommendations

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("recommendation-service")
logger.setLevel(os.getenv("LOG_LEVEL", "DEBUG").upper())

# MongoDB is used here as a technical audit store. The application can replay
# which recommendation plan was produced for a patient at a given time.
mongo_client = MongoClient(
    os.getenv("MONGODB_URI", "mongodb://mongo:27017/"),
    serverSelectionTimeoutMS=3000,
)
mongo_db = mongo_client[os.getenv("MONGO_RECOMMENDATION_DB", "recommendation_db")]
recommendation_events = mongo_db["recommendation_events"]
recommendation_events.create_index([("doctor_id", ASCENDING), ("created_at", ASCENDING)])
recommendation_events.create_index([("patient_id", ASCENDING), ("created_at", ASCENDING)])

app = FastAPI(title="Recommendation Service", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def log_startup() -> None:
    logger.info("recommendation_startup status=ready")


@app.get("/health")
def health():
    # Health checks validate both the API process and the MongoDB connection.
    # This is important because silent database failures would make the service
    # appear healthy while losing recommendation events.
    try:
        mongo_client.admin.command("ping")
    except PyMongoError as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}") from exc
    return {"status": "ok", "service": "recommendation-service"}


@app.post("/recommend-treatment", response_model=RecommendationResponse)
def recommend_treatment(payload: RecommendationRequest):
    # Input:
    # - diagnosis / risk_level from the prediction workflow
    # - engineered_features from the prediction-service
    # - patient_profile and symptoms from the gateway/frontend
    #
    # Output:
    # - a structured treatment plan grouped by category and priority
    diagnosis = (payload.diagnosis or "pcos").lower()
    logger.debug(
        "recommendation_input_received doctor_id=%s patient_id=%s diagnosis=%s risk_level=%s feature_count=%s symptoms_count=%s",
        payload.doctor_id,
        payload.patient_id,
        diagnosis,
        payload.risk_level,
        len(payload.engineered_features),
        len(payload.symptoms),
    )
    try:
        recommendations = build_treatment_recommendations(
            diagnosis=diagnosis,
            risk_level=payload.risk_level,
            probability=payload.probability,
            engineered_features=payload.engineered_features,
            patient_profile=payload.patient_profile,
            symptoms=payload.symptoms,
        )
    except Exception as exc:
        logger.exception("recommendation_rules_error patient_id=%s", payload.patient_id)
        raise HTTPException(status_code=500, detail=f"Erreur recommendation-service: {exc}") from exc

    event = {
        "doctor_id": payload.doctor_id,
        "patient_id": payload.patient_id,
        "diagnosis": diagnosis,
        "risk_level": payload.risk_level,
        "probability": payload.probability,
        "recommendations": recommendations,
        "created_at": datetime.utcnow(),
    }

    try:
        recommendation_events.insert_one(event)
    except PyMongoError as exc:
        logger.exception("recommendation_persist_error")
        raise HTTPException(status_code=503, detail=f"MongoDB write error: {exc}") from exc

    logger.info(
        "treatment_recommendation_generated patient_id=%s count=%s",
        payload.patient_id,
        len(recommendations),
    )
    return RecommendationResponse(
        diagnosis=diagnosis,
        risk_level=payload.risk_level,
        recommendations=recommendations,
    )
