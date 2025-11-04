from rest_framework import serializers
from .models import Prescription, Consultation


class PrescriptionSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    doctor_email = serializers.EmailField(source="doctor.email", read_only=True)
    patient_name = serializers.SerializerMethodField()
    patient_email = serializers.EmailField(source="patient.email", read_only=True)

    class Meta:
        model = Prescription
        fields = [
            "id",
            "doctor",
            "doctor_name",
            "doctor_email",
            "patient",
            "patient_name",
            "patient_email",
            "appointment",
            "medication",
            "dosage",
            "notes",
            "date_issued",
        ]
        read_only_fields = ("date_issued",)

    def get_patient_name(self, obj):
        first = getattr(obj.patient, "first_name", "") or ""
        last = getattr(obj.patient, "last_name", "") or ""
        full_name = f"{first} {last}".strip()
        return full_name or obj.patient.email


class ConsultationSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    doctor_email = serializers.EmailField(source="doctor.email", read_only=True)
    patient_name = serializers.SerializerMethodField()
    patient_email = serializers.EmailField(source="patient.email", read_only=True)
    appointment_id = serializers.IntegerField(source="appointment.id", read_only=True)

    class Meta:
        model = Consultation
        fields = [
            "id",
            "appointment",
            "appointment_id",
            "doctor",
            "doctor_name",
            "doctor_email",
            "patient",
            "patient_name",
            "patient_email",
            "summary",
            "follow_up",
            "date",
        ]
        read_only_fields = ("date",)

    def get_patient_name(self, obj):
        first = getattr(obj.patient, "first_name", "") or ""
        last = getattr(obj.patient, "last_name", "") or ""
        full_name = f"{first} {last}".strip()
        return full_name or obj.patient.email