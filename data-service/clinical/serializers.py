from rest_framework import serializers

from .documents import AnalysisRequest, PatientData, PredictionResult


class PatientCreateSerializer(serializers.Serializer):
    doctor_id = serializers.CharField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    date_of_birth = serializers.DateField()
    blood_group = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    marital_status = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    region = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    city = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    profession = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    weight_kg = serializers.FloatField(required=False, allow_null=True)
    height_cm = serializers.FloatField(required=False, allow_null=True)
    wants_pregnancy = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    children_count = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    infertility_history = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    irregular_cycles = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    miscarriage_history = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    prior_fertility_treatments = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    on_treatment = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    antecedents = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    consultation_reason = serializers.CharField(required=False, allow_blank=True, allow_null=True)


class PatientReadSerializer(serializers.Serializer):
    id = serializers.CharField()
    doctor_id = serializers.CharField()
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    date_of_birth = serializers.DateField()
    medical_record_number = serializers.CharField()
    blood_group = serializers.CharField(allow_blank=True, allow_null=True)
    marital_status = serializers.CharField(allow_blank=True, allow_null=True)
    region = serializers.CharField(allow_blank=True, allow_null=True)
    city = serializers.CharField(allow_blank=True, allow_null=True)
    profession = serializers.CharField(allow_blank=True, allow_null=True)
    weight_kg = serializers.FloatField(allow_null=True)
    height_cm = serializers.FloatField(allow_null=True)
    bmi = serializers.FloatField(allow_null=True)
    wants_pregnancy = serializers.CharField(allow_blank=True, allow_null=True)
    children_count = serializers.IntegerField(allow_null=True)
    infertility_history = serializers.CharField(allow_blank=True, allow_null=True)
    irregular_cycles = serializers.CharField(allow_blank=True, allow_null=True)
    miscarriage_history = serializers.CharField(allow_blank=True, allow_null=True)
    prior_fertility_treatments = serializers.CharField(allow_blank=True, allow_null=True)
    on_treatment = serializers.CharField(allow_blank=True, allow_null=True)
    antecedents = serializers.CharField(allow_blank=True, allow_null=True)
    consultation_reason = serializers.CharField(allow_blank=True, allow_null=True)
    created_at = serializers.DateTimeField()

    @staticmethod
    def from_document(document: PatientData):
        return {
            "id": str(document.id),
            "doctor_id": document.doctor_id,
            "first_name": document.first_name,
            "last_name": document.last_name,
            "date_of_birth": document.date_of_birth,
            "medical_record_number": document.medical_record_number,
            "blood_group": document.blood_group,
            "marital_status": document.marital_status,
            "region": document.region,
            "city": document.city,
            "profession": document.profession,
            "weight_kg": document.weight_kg,
            "height_cm": document.height_cm,
            "bmi": document.bmi,
            "wants_pregnancy": document.wants_pregnancy,
            "children_count": document.children_count,
            "infertility_history": document.infertility_history,
            "irregular_cycles": document.irregular_cycles,
            "miscarriage_history": document.miscarriage_history,
            "prior_fertility_treatments": document.prior_fertility_treatments,
            "on_treatment": document.on_treatment,
            "antecedents": document.antecedents,
            "consultation_reason": document.consultation_reason,
            "created_at": document.created_at,
        }


class AnalysisCreateSerializer(serializers.Serializer):
    patient_id = serializers.CharField()
    doctor_id = serializers.CharField()
    probability = serializers.FloatField()
    risk_level = serializers.CharField()
    model_version = serializers.CharField()
    confidence = serializers.FloatField()
    features = serializers.DictField(required=False)
    xai_payload = serializers.DictField(required=False)
    recommendations = serializers.ListField(required=False, child=serializers.CharField())
    treatment_recommendations = serializers.ListField(required=False, child=serializers.DictField())


class AnalysisReadSerializer(serializers.Serializer):
    id = serializers.CharField()
    patient_id = serializers.CharField()
    doctor_id = serializers.CharField()
    probability = serializers.FloatField()
    risk_level = serializers.CharField()
    model_version = serializers.CharField()
    confidence = serializers.FloatField()
    features = serializers.DictField()
    xai_payload = serializers.DictField()
    recommendations = serializers.ListField(child=serializers.CharField())
    treatment_recommendations = serializers.ListField(child=serializers.DictField())
    analyzed_at = serializers.DateTimeField()

    @staticmethod
    def from_document(document: PredictionResult):
        return {
            "id": str(document.id),
            "patient_id": document.patient_id,
            "doctor_id": document.doctor_id,
            "probability": document.probability,
            "risk_level": document.risk_level,
            "model_version": document.model_version,
            "confidence": document.confidence,
            "features": document.features,
            "xai_payload": document.xai_payload,
            "recommendations": document.recommendations,
            "treatment_recommendations": document.treatment_recommendations,
            "analyzed_at": document.analyzed_at,
        }


class AnalysisRequestReadSerializer(serializers.Serializer):
    id = serializers.CharField()
    patient_id = serializers.CharField()
    doctor_id = serializers.CharField()
    input_mode = serializers.CharField()
    clinical_text = serializers.CharField(allow_blank=True, allow_null=True)
    notes = serializers.CharField(allow_blank=True, allow_null=True)
    status = serializers.CharField()
    pdf_filename = serializers.CharField(allow_blank=True, allow_null=True)
    pdf_content_type = serializers.CharField(allow_blank=True, allow_null=True)
    has_ultrasound = serializers.BooleanField()
    ultrasound_filename = serializers.CharField(allow_blank=True, allow_null=True)
    ultrasound_content_type = serializers.CharField(allow_blank=True, allow_null=True)
    ultrasound_model_status = serializers.CharField()
    created_at = serializers.DateTimeField()
    history_type = serializers.CharField()

    @staticmethod
    def from_document(document: AnalysisRequest):
        return {
            "id": str(document.id),
            "patient_id": document.patient_id,
            "doctor_id": document.doctor_id,
            "input_mode": document.input_mode,
            "clinical_text": document.clinical_text,
            "notes": document.notes,
            "status": document.status,
            "pdf_filename": document.pdf_filename,
            "pdf_content_type": document.pdf_content_type,
            "has_ultrasound": bool(document.ultrasound_filename),
            "ultrasound_filename": document.ultrasound_filename,
            "ultrasound_content_type": document.ultrasound_content_type,
            "ultrasound_model_status": document.ultrasound_model_status,
            "created_at": document.created_at,
            "history_type": "analysis_request",
        }


class DoctorHistoryItemSerializer(serializers.Serializer):
    id = serializers.CharField()
    history_type = serializers.CharField()
    title = serializers.CharField()
    subtitle = serializers.CharField()
    patient_name = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    patient_id = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    created_at = serializers.DateTimeField()
    status = serializers.CharField()
    score = serializers.FloatField(required=False, allow_null=True)

    @staticmethod
    def from_prediction(document: PredictionResult, patient_name: str | None = None):
        return {
            "id": str(document.id),
            "history_type": "prediction_result",
            "title": f"Prediction SOPK - {document.risk_level}",
            "subtitle": document.model_version,
            "patient_name": patient_name,
            "patient_id": document.patient_id,
            "created_at": document.analyzed_at,
            "status": document.risk_level,
            "score": round(document.probability * 100, 2),
        }

    @staticmethod
    def from_request(document: AnalysisRequest, patient_name: str | None = None):
        return {
            "id": str(document.id),
            "history_type": "analysis_request",
            "title": "Soumission d'analyse",
            "subtitle": document.input_mode,
            "patient_name": patient_name,
            "patient_id": document.patient_id,
            "created_at": document.created_at,
            "status": document.status,
            "score": None,
        }
