from datetime import datetime

from mongoengine import DateField, DateTimeField, DictField, Document, FileField, FloatField, IntField, ListField, StringField


class PatientData(Document):
    # PatientData stores the core clinical record used by dashboard, history,
    # and analysis workflows. MongoEngine automatically maps this document to
    # MongoDB JSON-like documents in the patient_data collection.
    doctor_id = StringField(required=True)
    first_name = StringField(required=True, max_length=80)
    last_name = StringField(required=True, max_length=80)
    date_of_birth = DateField(required=True)
    medical_record_number = StringField(required=True, unique=True)
    blood_group = StringField(max_length=8, null=True)
    marital_status = StringField(max_length=32, null=True)
    region = StringField(max_length=80, null=True)
    city = StringField(max_length=80, null=True)
    profession = StringField(max_length=120, null=True)
    weight_kg = FloatField(null=True)
    height_cm = FloatField(null=True)
    bmi = FloatField(null=True)
    wants_pregnancy = StringField(max_length=8, null=True)
    children_count = IntField(null=True)
    infertility_history = StringField(max_length=8, null=True)
    irregular_cycles = StringField(max_length=8, null=True)
    miscarriage_history = StringField(max_length=8, null=True)
    prior_fertility_treatments = StringField(null=True)
    on_treatment = StringField(max_length=8, null=True)
    antecedents = StringField(null=True)
    consultation_reason = StringField(null=True)
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "patient_data",
        "indexes": [
            "doctor_id",
            "medical_record_number",
            ("doctor_id", "created_at"),
        ],
    }


class PredictionResult(Document):
    # PredictionResult stores the finalized AI output associated with a patient.
    # The patient_id / doctor_id fields are stored as strings for simplicity
    # across microservices, avoiding cross-service ObjectId coupling.
    patient_id = StringField(required=True)
    doctor_id = StringField(required=True)
    probability = FloatField(required=True)
    risk_level = StringField(required=True)
    model_version = StringField(required=True)
    confidence = FloatField(required=True)
    features = DictField(default=dict)
    xai_payload = DictField(default=dict)
    recommendations = ListField(StringField(), default=list)
    # Treatment recommendations are stored separately from generic clinical
    # recommendations so older analyses can be reopened with the same plan.
    treatment_recommendations = ListField(DictField(), default=list)
    analyzed_at = DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "prediction_results",
        "indexes": [
            "patient_id",
            "doctor_id",
            ("patient_id", "-analyzed_at"),
            ("doctor_id", "-analyzed_at"),
        ],
    }


class AnalysisRequest(Document):
    # AnalysisRequest captures raw submissions before they become a structured
    # prediction. It can include PDF and ultrasound files stored in GridFS.
    doctor_id = StringField(required=True)
    patient_id = StringField(required=True)
    input_mode = StringField(required=True, choices=("pdf", "text", "pdf+echo", "text+echo"))
    clinical_text = StringField(null=True)
    notes = StringField(null=True)
    status = StringField(default="submitted")
    pdf_file = FileField(null=True)
    pdf_filename = StringField(null=True)
    pdf_content_type = StringField(null=True)
    ultrasound_image = FileField(null=True)
    ultrasound_filename = StringField(null=True)
    ultrasound_content_type = StringField(null=True)
    ultrasound_model_status = StringField(default="pending")
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {
        "collection": "analysis_requests",
        "indexes": [
            "doctor_id",
            "patient_id",
            ("doctor_id", "-created_at"),
            ("patient_id", "-created_at"),
        ],
    }
