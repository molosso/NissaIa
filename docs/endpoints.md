# Endpoints principaux

## API Gateway

- `GET /health`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `GET /api/auth/profile`
- `GET /api/doctor/profile`
- `PUT /api/doctor/profile`
- `DELETE /api/doctor/profile`
- `GET /api/doctor/history?doctor_id=<id>`
- `DELETE /api/doctor/history/{history_id}`
- `GET /api/patients?doctor_id=<id>`
- `POST /api/patients`
- `GET /api/patients/{patient_id}`
- `GET /api/patients/{patient_id}/history`
- `GET /api/dashboard/{doctor_id}`
- `POST /api/analysis`
- `POST /api/recommend-treatment`
- `POST /api/predictions`

## Auth Service

- `GET /health`
- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `GET /api/auth/profile`

## Data Service

- `GET /health`
- `GET /patients`
- `POST /patients`
- `GET /patients/{patient_id}`
- `GET /patients/{patient_id}/history`
- `POST /analyses`
- `POST /analysis`
- `GET /doctor/history`
- `DELETE /doctor/history/{history_id}`
- `DELETE /doctor/profile/{doctor_id}`
- `GET /dashboard/{doctor_id}`

## Prediction Service

- `GET /health`
- `POST /predict`
- Collection technique: `prediction_events`

## XAI Service

- `GET /health`
- `POST /explain`
- Collection technique: `explanation_events`

## Recommendation Service

- `GET /health`
- `POST /recommend-treatment`
- Collection technique: `recommendation_events`

## Collections MongoDB

- `auth_db.users`
- `clinical_db.patient_data`
- `clinical_db.prediction_results`
- `prediction_db.prediction_events`
- `xai_db.explanation_events`
- `recommendation_db.recommendation_events`
