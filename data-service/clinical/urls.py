from django.urls import path

from .views import (
    AnalysisSubmissionView,
    AnalysisView,
    DashboardView,
    DoctorHistoryDeleteView,
    DoctorHistoryView,
    DoctorProfileCleanupView,
    PatientDetailView,
    PatientHistoryView,
    PatientsView,
)

urlpatterns = [
    path("patients", PatientsView.as_view()),
    path("patients/<str:patient_id>", PatientDetailView.as_view()),
    path("patients/<str:patient_id>/history", PatientHistoryView.as_view()),
    path("analyses", AnalysisView.as_view()),
    path("analysis", AnalysisSubmissionView.as_view()),
    path("dashboard/<str:doctor_id>", DashboardView.as_view()),
    path("doctor/history", DoctorHistoryView.as_view()),
    path("doctor/history/<str:history_id>", DoctorHistoryDeleteView.as_view()),
    path("doctor/profile/<str:doctor_id>", DoctorProfileCleanupView.as_view()),
]
