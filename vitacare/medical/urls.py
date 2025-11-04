from django.urls import path
from .views import (
    PatientPrescriptionsView,
    DoctorCreatePrescriptionView,
    PatientConsultationsView,
    DoctorCreateConsultationView,
    DoctorPrescriptionsListView,
    DoctorConsultationsListView,
)

urlpatterns = [
    path('prescriptions/my/', PatientPrescriptionsView.as_view(), name='patient_prescriptions'),
    path('prescriptions/create/', DoctorCreatePrescriptionView.as_view(), name='doctor_create_prescription'),
    path('prescriptions/doctor/', DoctorPrescriptionsListView.as_view(), name='doctor_prescriptions'),
    path('consultations/my/', PatientConsultationsView.as_view(), name='patient_consultations'),
    path('consultations/create/', DoctorCreateConsultationView.as_view(), name='doctor_create_consultation'),
    path('consultations/doctor/', DoctorConsultationsListView.as_view(), name='doctor_consultations'),
]