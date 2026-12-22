"""Medicines, dose logs, hospital appointments, and private health records."""

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models
from django.utils import timezone

private_storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


class Medicine(models.Model):
    """A daily scheduled medicine for an Elder."""

    elder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="medicines",
    )
    name = models.CharField(max_length=120)
    dosage = models.CharField(max_length=120, help_text="e.g. 1 tablet after breakfast")
    scheduled_time = models.TimeField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scheduled_time", "name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.scheduled_time.strftime('%I:%M %p')})"

    def today_status(self) -> str:
        """Compute simple reminder status on page load (no Celery needed)."""
        today = timezone.localdate()
        log = self.dose_logs.filter(date=today).first()
        if log:
            return log.status
        now_time = timezone.localtime().time()
        # Consider doses within 60 minutes past due as DUE; older than 60 mins as OVERDUE.
        now_mins = now_time.hour * 60 + now_time.minute
        sched_mins = self.scheduled_time.hour * 60 + self.scheduled_time.minute
        if now_mins < sched_mins:
            return "UPCOMING"
        if now_mins - sched_mins <= 90:
            return "DUE"
        return "DUE"


class DoseLog(models.Model):
    """Tracks whether a daily medicine dose was taken or missed."""

    class Status(models.TextChoices):
        TAKEN = "TAKEN", "Taken"
        MISSED = "MISSED", "Missed"

    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name="dose_logs")
    date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=Status.choices)
    logged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("medicine", "date")
        ordering = ["-date", "-logged_at"]

    def __str__(self) -> str:
        return f"{self.medicine.name} — {self.date}: {self.status}"


class Appointment(models.Model):
    """A hospital or doctor appointment for an Elder."""

    elder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    doctor_name = models.CharField(max_length=120)
    hospital = models.CharField(max_length=160)
    date_time = models.DateTimeField()
    purpose = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date_time"]

    def __str__(self) -> str:
        return f"{self.doctor_name} at {self.hospital} ({self.date_time:%d %b})"


class HealthRecord(models.Model):
    """Private medical report or prescription served only through a permissioned view."""

    class RecordType(models.TextChoices):
        REPORT = "REPORT", "Medical Report"
        PRESCRIPTION = "PRESCRIPTION", "Prescription"
        NOTE = "NOTE", "Health Note"

    elder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="health_records",
    )
    title = models.CharField(max_length=160)
    record_type = models.CharField(max_length=20, choices=RecordType.choices, default=RecordType.REPORT)
    file = models.FileField(storage=private_storage, upload_to="health_records/")
    notes = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self) -> str:
        return f"{self.title} ({self.elder.display_name})"
