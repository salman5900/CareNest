"""Emergency SOS alerts and in-app notifications."""

from django.conf import settings
from django.db import models


class SOSAlert(models.Model):
    """An urgent alert raised by an Elder notifying linked Family Members and Admins."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        ACKNOWLEDGED = "ACKNOWLEDGED", "Acknowledged"
        RESOLVED = "RESOLVED", "Resolved"

    elder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sos_alerts",
    )
    lat = models.FloatField(null=True, blank=True)
    lng = models.FloatField(null=True, blank=True)
    area_note = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"SOSAlert #{self.pk}: {self.elder.display_name} ({self.status})"


class Notification(models.Model):
    """Database-backed in-app notification for any user role."""

    class Level(models.TextChoices):
        INFO = "INFO", "Info"
        TEAL = "TEAL", "Update"
        WARNING = "WARNING", "Warning"
        SOS = "SOS", "Emergency"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=120)
    message = models.TextField()
    level = models.CharField(max_length=10, choices=Level.choices, default=Level.INFO)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"[{self.level}] {self.title} → {self.recipient.display_name}"
