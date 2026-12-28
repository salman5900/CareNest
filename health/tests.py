"""Tests for elderly-friendly Medicine, Appointment, and Health Record create/edit/delete."""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from .models import Appointment, HealthRecord, Medicine


class HealthCrudTests(TestCase):
    def setUp(self):
        self.elder = User.objects.create_user(
            username="elder1", email="elder1@test.local", password="password123", role=User.Role.ELDER
        )
        self.client.force_login(self.elder)

    def test_medicine_create_update_delete_and_invalid_time(self):
        # Create with sensible defaults (blank dosage & time)
        self.client.post(reverse("health:medicines"), {"name": "Amlodipine"})
        med = Medicine.objects.get(elder=self.elder, name="Amlodipine")
        self.assertEqual(med.dosage, "1 tablet")

        # Update
        self.client.post(
            reverse("health:medicines"),
            {"medicine_id": med.pk, "name": "Amlodipine 5mg", "dosage": "After breakfast", "scheduled_time": "09:00"},
        )
        med.refresh_from_db()
        self.assertEqual(med.name, "Amlodipine 5mg")

        # Invalid time does not crash
        res = self.client.post(reverse("health:medicines"), {"name": "BadTime", "scheduled_time": "not-a-time"})
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Medicine.objects.filter(name="BadTime").exists())

        # Delete
        self.client.post(reverse("health:delete_medicine", args=[med.pk]))
        self.assertFalse(Medicine.objects.filter(pk=med.pk).exists())

    def test_appointment_create_update_delete_and_invalid_datetime(self):
        self.client.post(
            reverse("health:appointments"),
            {
                "doctor_name": "Dr. Menon",
                "hospital": "City Care",
                "date_time": "2027-01-10T10:30",
                "purpose": "Checkup",
            },
        )
        appt = Appointment.objects.get(elder=self.elder)

        self.client.post(
            reverse("health:appointments"),
            {
                "appointment_id": appt.pk,
                "doctor_name": "Dr. Kavita Menon",
                "hospital": "City Care Clinic",
                "date_time": "2027-01-11T11:00",
                "purpose": "Follow-up",
            },
        )
        appt.refresh_from_db()
        self.assertEqual(appt.doctor_name, "Dr. Kavita Menon")
        self.assertEqual(timezone.localtime(appt.date_time).hour, 11)

        # Invalid date does not crash
        res = self.client.post(
            reverse("health:appointments"),
            {"doctor_name": "Dr. X", "hospital": "H", "date_time": "bad-date"},
        )
        self.assertEqual(res.status_code, 302)
        self.assertFalse(Appointment.objects.filter(doctor_name="Dr. X").exists())

        self.client.post(reverse("health:delete_appointment", args=[appt.pk]))
        self.assertFalse(Appointment.objects.filter(pk=appt.pk).exists())

    def test_health_record_create_update_without_replacing_file_and_delete(self):
        self.client.post(
            reverse("health:records"),
            {
                "title": "Blood Test",
                "record_type": "INVALID_TYPE",
                "notes": "Initial",
                "file": SimpleUploadedFile("blood.pdf", b"%PDF-1.4 ok"),
            },
        )
        rec = HealthRecord.objects.get(elder=self.elder)
        # Invalid record_type safely defaults to REPORT
        self.assertEqual(rec.record_type, HealthRecord.RecordType.REPORT)

        # Edit title/notes without re-uploading file
        self.client.post(
            reverse("health:records"),
            {"record_id": rec.pk, "title": "CBC Blood Test", "record_type": "PRESCRIPTION", "notes": "Updated"},
        )
        rec.refresh_from_db()
        self.assertEqual(rec.title, "CBC Blood Test")
        self.assertEqual(rec.record_type, HealthRecord.RecordType.PRESCRIPTION)
        self.assertTrue(bool(rec.file.name))

        self.client.post(reverse("health:delete_record", args=[rec.pk]))
        self.assertFalse(HealthRecord.objects.filter(pk=rec.pk).exists())
