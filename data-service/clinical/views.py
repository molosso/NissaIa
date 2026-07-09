from collections import Counter
from datetime import datetime
from uuid import uuid4

from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .documents import AnalysisRequest, PatientData, PredictionResult
from .serializers import (
    AnalysisCreateSerializer,
    AnalysisRequestReadSerializer,
    AnalysisReadSerializer,
    DoctorHistoryItemSerializer,
    PatientCreateSerializer,
    PatientReadSerializer,
)
from .services import (
    age_bucket,
    bmi_bucket,
    build_record_number,
    compute_age,
    compute_bmi,
    mean_or_zero,
    month_key,
    month_label,
    top_counter_payload,
)


def purge_analysis_request_files(submission: AnalysisRequest) -> None:
    # Uploaded files are stored in Mongo GridFS through MongoEngine FileField.
    # They must be deleted explicitly before removing the parent document.
    if submission.pdf_file:
        submission.pdf_file.delete()
    if submission.ultrasound_image:
        submission.ultrasound_image.delete()


def yes_value(value: str | None) -> bool:
    return str(value or "").strip().lower() in {"oui", "yes", "true", "1"}


def build_dashboard_payload(doctor_id: str) -> dict:
    # The dashboard payload stays backward compatible with the original four
    # counters while exposing richer analytics for charts and doctor insights.
    patients = list(PatientData.objects(doctor_id=doctor_id))
    analyses = list(PredictionResult.objects(doctor_id=doctor_id).order_by("-analyzed_at"))
    probabilities = [analysis.probability for analysis in analyses]
    ages = [compute_age(patient.date_of_birth) for patient in patients]
    known_ages = [age for age in ages if age is not None]
    bmis = [patient.bmi for patient in patients if patient.bmi is not None]

    age_distribution: dict[str, int] = {}
    for bucket in ("<20", "20-24", "25-29", "30-34", "35-39", "40+", "Inconnu"):
        age_distribution[bucket] = 0
    for age in ages:
        age_distribution[age_bucket(age)] += 1

    region_counts: dict[str, int] = {}
    for patient in patients:
        label = patient.region or patient.city or "Non renseigne"
        region_counts[label] = region_counts.get(label, 0) + 1

    bmi_distribution = {"underweight": 0, "normal": 0, "overweight": 0, "obese": 0, "unknown": 0}
    for patient in patients:
        bmi_distribution[bmi_bucket(patient.bmi)] += 1

    fertility_counts = {
        "desir_grossesse": sum(1 for patient in patients if yes_value(patient.wants_pregnancy)),
        "infertilite": sum(1 for patient in patients if yes_value(patient.infertility_history)),
        "avec_enfants": sum(1 for patient in patients if (patient.children_count or 0) > 0),
        "sous_traitement": sum(1 for patient in patients if yes_value(patient.on_treatment)),
    }

    monthly_consultations: dict[str, int] = {}
    for patient in patients:
        key = month_key(patient.created_at)
        monthly_consultations[key] = monthly_consultations.get(key, 0) + 1
    monthly_consultations_payload = [
        {"label": month_label(key), "value": monthly_consultations[key]}
        for key in sorted(monthly_consultations.keys())
    ]

    monthly_scores: dict[str, list[float]] = {}
    for analysis in analyses:
        key = month_key(analysis.analyzed_at)
        monthly_scores.setdefault(key, []).append(round(analysis.probability * 100, 2))
    risk_score_trend = [
        {"label": month_label(key), "value": mean_or_zero(monthly_scores[key])}
        for key in sorted(monthly_scores.keys())
    ]

    hormone_series = {
        "lh": [],
        "fsh": [],
        "amh": [],
        "testosterone": [],
        "prolactin": [],
        "dheas": [],
        "hba1c": [],
        "glucose": [],
    }
    recommendation_counts: dict[str, int] = {}
    recent_cases = []

    for analysis in analyses[:10]:
        features = analysis.features or {}
        for field_name in hormone_series:
            value = features.get(field_name)
            if isinstance(value, (int, float)):
                hormone_series[field_name].append(float(value))
        for item in analysis.treatment_recommendations or []:
            category = str(item.get("category") or "general")
            recommendation_counts[category] = recommendation_counts.get(category, 0) + 1

        patient = next((item for item in patients if str(item.id) == analysis.patient_id), None)
        recent_cases.append(
            {
                "patient_name": f"{patient.first_name} {patient.last_name}" if patient else "Patiente",
                "risk_level": analysis.risk_level,
                "score": round(analysis.probability * 100, 2),
                "date": analysis.analyzed_at,
            }
        )

    hormone_distribution = [
        {"label": "LH", "value": mean_or_zero(hormone_series["lh"])},
        {"label": "FSH", "value": mean_or_zero(hormone_series["fsh"])},
        {"label": "AMH", "value": mean_or_zero(hormone_series["amh"])},
        {"label": "Testosterone", "value": mean_or_zero(hormone_series["testosterone"])},
        {"label": "Prolactine", "value": mean_or_zero(hormone_series["prolactin"])},
        {"label": "DHEAS", "value": mean_or_zero(hormone_series["dheas"])},
        {"label": "HbA1c", "value": mean_or_zero(hormone_series["hba1c"])},
        {"label": "Glycemie", "value": mean_or_zero(hormone_series["glucose"])},
    ]

    recent_followed = [
        {
            "id": str(patient.id),
            "name": f"{patient.first_name} {patient.last_name}",
            "region": patient.region or patient.city or "Non renseigne",
            "created_at": patient.created_at,
        }
        for patient in patients[:6]
    ]

    return {
        "total_patients": len(patients),
        "total_analyses": len(analyses),
        "high_risk_cases": sum(1 for analysis in analyses if analysis.risk_level == "high"),
        "average_probability": round(mean_or_zero(probabilities), 2),
        "kpis": {
            "total_patients": len(patients),
            "pcos_diagnoses": sum(1 for analysis in analyses if analysis.risk_level in {"high", "moderate"}),
            "high_risk_cases": sum(1 for analysis in analyses if analysis.risk_level == "high"),
            "consultations_this_month": sum(1 for patient in patients if month_key(patient.created_at) == month_key(datetime.utcnow())),
            "average_bmi": mean_or_zero(bmis),
            "average_age": mean_or_zero(known_ages),
            "infertility_cases": fertility_counts["infertilite"],
            "patients_on_treatment": fertility_counts["sous_traitement"],
        },
        "charts": {
            "age_distribution": [{"label": label, "value": value} for label, value in age_distribution.items()],
            "region_distribution": [{"label": label, "value": value} for label, value in region_counts.items()],
            "monthly_consultations": monthly_consultations_payload,
            "hormone_distribution": hormone_distribution,
            "pcos_split": [
                {"label": "SOPK / suspicion", "value": sum(1 for analysis in analyses if analysis.risk_level in {"high", "moderate"})},
                {"label": "Faible risque", "value": sum(1 for analysis in analyses if analysis.risk_level == "low")},
            ],
            "bmi_distribution": [
                {"label": "Maigreur", "value": bmi_distribution["underweight"]},
                {"label": "Normal", "value": bmi_distribution["normal"]},
                {"label": "Surpoids", "value": bmi_distribution["overweight"]},
                {"label": "Obesite", "value": bmi_distribution["obese"]},
            ],
            "fertility_distribution": [
                {"label": "Desir grossesse", "value": fertility_counts["desir_grossesse"]},
                {"label": "Infertilite", "value": fertility_counts["infertilite"]},
                {"label": "Avec enfants", "value": fertility_counts["avec_enfants"]},
            ],
            "risk_score_trend": risk_score_trend,
            "recommendation_stats": top_counter_payload(Counter(recommendation_counts)),
        },
        "doctor_insights": {
            "total_followed_patients": len(patients),
            "diagnoses_made": len(analyses),
            "pcos_detection_rate": round(
                ((sum(1 for analysis in analyses if analysis.risk_level in {"high", "moderate"}) / len(analyses)) * 100),
                2,
            )
            if analyses
            else 0.0,
            "average_score": round(mean_or_zero([round(analysis.probability * 100, 2) for analysis in analyses]), 2),
            "monthly_activity": monthly_consultations_payload,
            "case_mix": [
                {"label": "Eleve", "value": sum(1 for analysis in analyses if analysis.risk_level == "high")},
                {"label": "Modere", "value": sum(1 for analysis in analyses if analysis.risk_level == "moderate")},
                {"label": "Faible", "value": sum(1 for analysis in analyses if analysis.risk_level == "low")},
            ],
            "recent_patients": recent_followed,
            "recent_cases": recent_cases,
        },
    }


class PatientsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        # doctor_id scopes the list to a single practitioner. This avoids
        # returning all patients when the caller forgets the query parameter.
        doctor_id = request.query_params.get("doctor_id")
        if not doctor_id:
            return Response({"detail": "doctor_id est obligatoire."}, status=status.HTTP_400_BAD_REQUEST)
        documents = PatientData.objects(doctor_id=doctor_id).order_by("-created_at")
        return Response([PatientReadSerializer.from_document(document) for document in documents])

    def post(self, request):
        # The serializer validates the JSON payload before the Mongo document is
        # created, which keeps invalid records out of the clinical collection.
        serializer = PatientCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        # The temporary record number lets Mongo generate the document id first.
        # We then derive a readable medical record number from that stable id.
        patient = PatientData(
            **data,
            bmi=compute_bmi(data.get("weight_kg"), data.get("height_cm")),
            medical_record_number=f"TMP-{uuid4().hex[:8].upper()}",
        )
        patient.save()
        patient.medical_record_number = build_record_number(str(patient.id), patient.date_of_birth.year)
        patient.save()
        return Response(PatientReadSerializer.from_document(patient), status=status.HTTP_201_CREATED)


class PatientDetailView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, _request, patient_id):
        patient = PatientData.objects(id=patient_id).first()
        if not patient:
            return Response({"detail": "Patiente introuvable."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PatientReadSerializer.from_document(patient))


class PatientHistoryView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, _request, patient_id):
        history = PredictionResult.objects(patient_id=patient_id).order_by("-analyzed_at")
        return Response([AnalysisReadSerializer.from_document(document) for document in history])


class AnalysisView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        # This endpoint persists the final diagnostic output produced by the
        # gateway orchestration (prediction + XAI + treatment plan).
        serializer = AnalysisCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        patient = PatientData.objects(
            id=serializer.validated_data["patient_id"],
            doctor_id=serializer.validated_data["doctor_id"],
        ).first()
        if not patient:
            return Response({"detail": "Patiente introuvable pour historisation."}, status=status.HTTP_404_NOT_FOUND)

        analysis = PredictionResult(**serializer.validated_data)
        analysis.save()
        return Response(AnalysisReadSerializer.from_document(analysis), status=status.HTTP_201_CREATED)


class DashboardView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, _request, doctor_id):
        return Response(build_dashboard_payload(doctor_id))


class DoctorHistoryView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        # The doctor history merges two sources:
        # - prediction_results: completed AI analyses
        # - analysis_requests: uploaded dossiers waiting for further handling
        doctor_id = request.query_params.get("doctor_id")
        if not doctor_id:
            return Response({"detail": "doctor_id est obligatoire."}, status=status.HTTP_400_BAD_REQUEST)
        patient_map = {
            str(document.id): f"{document.first_name} {document.last_name}"
            for document in PatientData.objects(doctor_id=doctor_id).only("id", "first_name", "last_name")
        }
        prediction_items = [
            DoctorHistoryItemSerializer.from_prediction(document, patient_map.get(document.patient_id))
            for document in PredictionResult.objects(doctor_id=doctor_id).order_by("-analyzed_at")
        ]
        request_items = [
            DoctorHistoryItemSerializer.from_request(document, patient_map.get(document.patient_id))
            for document in AnalysisRequest.objects(doctor_id=doctor_id).order_by("-created_at")
        ]
        history = sorted(prediction_items + request_items, key=lambda item: item["created_at"], reverse=True)
        return Response(history)


class DoctorHistoryDeleteView(APIView):
    permission_classes = [permissions.AllowAny]

    def delete(self, _request, history_id):
        prediction = PredictionResult.objects(id=history_id).first()
        if prediction:
            prediction.delete()
            return Response({"message": "Analyse supprimee avec succes."})

        analysis_request = AnalysisRequest.objects(id=history_id).first()
        if analysis_request:
            purge_analysis_request_files(analysis_request)
            analysis_request.delete()
            return Response({"message": "Demande d'analyse supprimee avec succes."})

        return Response({"detail": "Historique introuvable."}, status=status.HTTP_404_NOT_FOUND)


class DoctorProfileCleanupView(APIView):
    permission_classes = [permissions.AllowAny]

    def delete(self, _request, doctor_id):
        patient_ids = [str(patient.id) for patient in PatientData.objects(doctor_id=doctor_id).only("id")]
        PredictionResult.objects(doctor_id=doctor_id).delete()
        for submission in AnalysisRequest.objects(doctor_id=doctor_id):
            purge_analysis_request_files(submission)
            submission.delete()
        if patient_ids:
            PredictionResult.objects(patient_id__in=patient_ids).delete()
        PatientData.objects(doctor_id=doctor_id).delete()
        return Response({"message": "Donnees medecin supprimees avec succes."})


class AnalysisSubmissionView(APIView):
    permission_classes = [permissions.AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        # Multipart parsing is required because this form can contain:
        # - PDF analysis reports
        # - free-text clinical notes
        doctor_id = request.data.get("doctor_id")
        patient_id = request.data.get("patient_id")
        clinical_text = (request.data.get("clinical_text") or "").strip()
        notes = (request.data.get("notes") or "").strip()
        pdf_file = request.FILES.get("pdf_file")

        if not doctor_id or not patient_id:
            return Response({"detail": "doctor_id et patient_id sont obligatoires."}, status=status.HTTP_400_BAD_REQUEST)
        if not pdf_file and not clinical_text:
            return Response({"detail": "Veuillez fournir un PDF ou un texte clinique."}, status=status.HTTP_400_BAD_REQUEST)

        patient = PatientData.objects(id=patient_id, doctor_id=doctor_id).first()
        if not patient:
            return Response({"detail": "Patiente introuvable pour cette analyse."}, status=status.HTTP_404_NOT_FOUND)

        if pdf_file:
            input_mode = "pdf"
        else:
            input_mode = "text"

        submission = AnalysisRequest(
            doctor_id=doctor_id,
            patient_id=patient_id,
            input_mode=input_mode,
            clinical_text=clinical_text or None,
            notes=notes or None,
            status="submitted",
            pdf_filename=pdf_file.name if pdf_file else None,
            pdf_content_type=getattr(pdf_file, "content_type", None) if pdf_file else None,
            ultrasound_model_status="not_requested",
        )
        submission.save()

        if pdf_file:
            submission.pdf_file.put(pdf_file, filename=pdf_file.name, content_type=getattr(pdf_file, "content_type", "application/pdf"))
        submission.save()

        return Response(AnalysisRequestReadSerializer.from_document(submission), status=status.HTTP_201_CREATED)
