import logging
import os
from typing import Any
from urllib.parse import urlparse

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("api-gateway")
logger.setLevel(os.getenv("LOG_LEVEL", "DEBUG").upper())

# Each backend keeps its own responsibility, so the gateway only stores the
# target base URLs and never reimplements their business logic locally.
AUTH_SERVICE_URL = os.getenv("AUTH_SERVICE_URL", "http://auth-service:8000")
DATA_SERVICE_URL = os.getenv("DATA_SERVICE_URL", "http://data-service:8000")
PREDICTION_SERVICE_URL = os.getenv("PREDICTION_SERVICE_URL", "http://prediction-service:8000")
XAI_SERVICE_URL = os.getenv("XAI_SERVICE_URL", "http://xai-service:8000")
RECOMMENDATION_SERVICE_URL = os.getenv("RECOMMENDATION_SERVICE_URL", "http://recommendation-service:8000")

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:8080").split(",")
    if origin.strip()
]

app = FastAPI(title="API Gateway", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def log_service_routes() -> None:
    logger.info(
        "gateway_startup routes auth=%s data=%s prediction=%s xai=%s recommendation=%s",
        AUTH_SERVICE_URL,
        DATA_SERVICE_URL,
        PREDICTION_SERVICE_URL,
        XAI_SERVICE_URL,
        RECOMMENDATION_SERVICE_URL,
    )


def build_upstream_headers(request: Request, include_content_type: bool = False) -> dict[str, str]:
    # Forward the caller identity to downstream services. Multipart requests
    # also need the original content type to keep file boundaries intact.
    headers: dict[str, str] = {}
    auth_header = request.headers.get("authorization")
    if auth_header:
        headers["authorization"] = auth_header

    if include_content_type:
        content_type = request.headers.get("content-type")
        if content_type:
            headers["content-type"] = content_type

    return headers


def upstream_detail(response: httpx.Response) -> Any:
    # Normalize upstream errors so the frontend always receives structured
    # feedback instead of a raw HTML or text response.
    if "application/json" in response.headers.get("content-type", ""):
        return response.json()
    return response.text


async def request_upstream(
    method: str,
    url: str,
    *,
    headers: dict[str, str] | None = None,
    json_payload: dict | None = None,
    content: bytes | None = None,
    timeout: float = 20.0,
) -> httpx.Response:
    # Shared HTTP client wrapper used by every proxied call. It centralizes
    # timeout policy and converts upstream errors into FastAPI HTTP errors.
    parsed_url = urlparse(url)
    logger.debug("upstream_request method=%s hostname=%s url=%s", method, parsed_url.hostname, url)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(method, url, headers=headers, json=json_payload, content=content)
            response.raise_for_status()
            return response
    except httpx.HTTPStatusError as exc:
        logger.exception("upstream_http_error method=%s hostname=%s url=%s", method, parsed_url.hostname, url)
        raise HTTPException(status_code=exc.response.status_code, detail=upstream_detail(exc.response)) from exc
    except httpx.HTTPError as exc:
        logger.exception("upstream_transport_error method=%s hostname=%s url=%s", method, parsed_url.hostname, url)
        raise HTTPException(status_code=502, detail=f"Erreur de communication inter-service: {exc}") from exc


async def forward(method: str, url: str, request: Request, payload: dict | None = None) -> Response:
    # Standard JSON proxy used by CRUD endpoints exposed through the gateway.
    response = await request_upstream(
        method,
        url,
        headers=build_upstream_headers(request),
        json_payload=payload,
    )
    return Response(
        content=response.content,
        status_code=response.status_code,
        media_type=response.headers.get("content-type", "application/json"),
    )


async def forward_raw(method: str, url: str, request: Request) -> Response:
    # Raw forwarding is used for multipart uploads so binary payloads reach the
    # data-service without being re-serialized by the gateway.
    response = await request_upstream(
        method,
        url,
        headers=build_upstream_headers(request, include_content_type=True),
        content=await request.body(),
        timeout=40.0,
    )
    return Response(
        content=response.content,
        status_code=response.status_code,
        media_type=response.headers.get("content-type", "application/json"),
    )


def collect_symptoms(payload: dict) -> list[str]:
    # Recommendation-service expects a normalized symptom list. If the frontend
    # does not send one explicitly, we infer it from the patient profile.
    symptoms = payload.get("symptoms")
    if isinstance(symptoms, list):
        return [str(item) for item in symptoms if item]

    patient_profile = payload.get("patient_profile") or {}
    candidates = []
    for field_name in ("consultation_reason", "antecedents"):
        raw_value = patient_profile.get(field_name)
        if raw_value:
            candidates.extend(part.strip() for part in str(raw_value).replace(";", ",").split(","))
    return [item for item in candidates if item]


@app.get("/health")
async def health():
    return {"status": "ok", "service": "api-gateway"}


@app.post("/api/auth/register")
async def register(request: Request):
    return await forward("POST", f"{AUTH_SERVICE_URL}/api/auth/register", request, await request.json())


@app.post("/api/auth/login")
async def login(request: Request):
    return await forward("POST", f"{AUTH_SERVICE_URL}/api/auth/login", request, await request.json())


@app.post("/api/auth/refresh")
async def refresh(request: Request):
    return await forward("POST", f"{AUTH_SERVICE_URL}/api/auth/refresh", request, await request.json())


@app.get("/api/auth/profile")
async def profile(request: Request):
    return await forward("GET", f"{AUTH_SERVICE_URL}/api/auth/profile", request)


@app.get("/api/doctor/profile")
async def doctor_profile(request: Request):
    return await forward("GET", f"{AUTH_SERVICE_URL}/api/auth/profile", request)


@app.put("/api/doctor/profile")
async def update_doctor_profile(request: Request):
    return await forward("PUT", f"{AUTH_SERVICE_URL}/api/auth/profile", request, await request.json())


@app.delete("/api/doctor/profile")
async def delete_doctor_profile(request: Request):
    headers = build_upstream_headers(request)
    profile_response = await request_upstream("GET", f"{AUTH_SERVICE_URL}/api/auth/profile", headers=headers, timeout=30.0)
    doctor = profile_response.json()
    await request_upstream("DELETE", f"{DATA_SERVICE_URL}/doctor/profile/{doctor['id']}", headers=headers, timeout=30.0)
    await request_upstream("DELETE", f"{AUTH_SERVICE_URL}/api/auth/profile", headers=headers, timeout=30.0)
    return {"message": "Profil medecin et donnees associees supprimes avec succes."}


@app.get("/api/patients")
async def list_patients(request: Request, doctor_id: str):
    return await forward("GET", f"{DATA_SERVICE_URL}/patients?doctor_id={doctor_id}", request)


@app.post("/api/patients")
async def create_patient(request: Request):
    return await forward("POST", f"{DATA_SERVICE_URL}/patients", request, await request.json())


@app.get("/api/patients/{patient_id}")
async def get_patient(patient_id: str, request: Request):
    return await forward("GET", f"{DATA_SERVICE_URL}/patients/{patient_id}", request)


@app.get("/api/patients/{patient_id}/history")
async def history(patient_id: str, request: Request):
    return await forward("GET", f"{DATA_SERVICE_URL}/patients/{patient_id}/history", request)


@app.get("/api/dashboard/{doctor_id}")
async def dashboard(doctor_id: str, request: Request):
    return await forward("GET", f"{DATA_SERVICE_URL}/dashboard/{doctor_id}", request)


@app.get("/api/doctor/history")
async def doctor_history(request: Request, doctor_id: str):
    return await forward("GET", f"{DATA_SERVICE_URL}/doctor/history?doctor_id={doctor_id}", request)


@app.delete("/api/doctor/history/{history_id}")
async def delete_doctor_history(history_id: str, request: Request):
    return await forward("DELETE", f"{DATA_SERVICE_URL}/doctor/history/{history_id}", request)


@app.post("/api/analysis")
async def submit_analysis(request: Request):
    # /analysis accepts multipart payloads containing PDF and optional
    # ultrasound images, so it must use the raw proxy instead of JSON forward.
    return await forward_raw("POST", f"{DATA_SERVICE_URL}/analysis", request)


@app.post("/api/recommend-treatment")
async def recommend_treatment(request: Request):
    # This direct route is useful for testing recommendation-service in
    # isolation without forcing a complete prediction flow.
    return await forward("POST", f"{RECOMMENDATION_SERVICE_URL}/recommend-treatment", request, await request.json())


@app.post("/api/predictions")
async def predict(request: Request):
    payload = await request.json()
    logger.debug(
        "prediction_workflow_start doctor_id=%s patient_id=%s prediction_url=%s xai_url=%s recommendation_url=%s",
        payload.get("doctor_id"),
        payload.get("patient_id"),
        f"{PREDICTION_SERVICE_URL}/predict",
        f"{XAI_SERVICE_URL}/explain",
        f"{RECOMMENDATION_SERVICE_URL}/recommend-treatment",
    )

    # The gateway orchestrates the complete diagnostic workflow so the frontend
    # only has one call to make after the doctor submits patient data.
    prediction_response = await request_upstream(
        "POST",
        f"{PREDICTION_SERVICE_URL}/predict",
        json_payload=payload,
    )
    prediction_data = prediction_response.json()

    xai_response = await request_upstream(
        "POST",
        f"{XAI_SERVICE_URL}/explain",
        json_payload={
            "doctor_id": payload.get("doctor_id"),
            "patient_id": payload.get("patient_id"),
            "feature_importance": prediction_data["feature_importance"],
            "engineered_features": prediction_data["engineered_features"],
            "probability": prediction_data["probability"],
            "risk_level": prediction_data["risk_level"],
        },
    )
    xai_data = xai_response.json()

    recommendation_response = await request_upstream(
        "POST",
        f"{RECOMMENDATION_SERVICE_URL}/recommend-treatment",
        json_payload={
            "doctor_id": payload.get("doctor_id"),
            "patient_id": payload.get("patient_id"),
            "diagnosis": "pcos",
            "risk_level": prediction_data["risk_level"],
            "probability": prediction_data["probability"],
            "symptoms": collect_symptoms(payload),
            "patient_profile": payload.get("patient_profile") or {},
            "engineered_features": prediction_data["engineered_features"],
        },
    )
    treatment_plan = recommendation_response.json()

    analysis_data = None
    if payload.get("patient_id") and payload.get("doctor_id"):
        # The historical analysis document stores both the diagnostic result and
        # the treatment plan so the doctor sees the same output when reopening
        # an older consultation.
        analysis_response = await request_upstream(
            "POST",
            f"{DATA_SERVICE_URL}/analyses",
            json_payload={
                "patient_id": payload["patient_id"],
                "doctor_id": payload["doctor_id"],
                "probability": prediction_data["probability"],
                "risk_level": prediction_data["risk_level"],
                "model_version": prediction_data["model_version"],
                "confidence": prediction_data["confidence"],
                "features": prediction_data["engineered_features"],
                "xai_payload": xai_data,
                "recommendations": prediction_data["recommendations"],
                "treatment_recommendations": treatment_plan["recommendations"],
            },
        )
        analysis_data = analysis_response.json()

    return {
        **prediction_data,
        "xai": xai_data,
        "treatment_plan": treatment_plan,
        "analysis": analysis_data,
    }
