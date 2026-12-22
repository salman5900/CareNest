"""Service Requests, Helper recommendations, and Bookings with live tracking."""

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.db import models

private_storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


class ServiceRequest(models.Model):
    """An everyday assistance request created by an Elder (form, voice text, or voice note)."""

    class Category(models.TextChoices):
        GROCERIES = "GROCERIES", "Grocery Shopping"
        MEDICINE = "MEDICINE", "Medicine Collection"
        HOUSEHOLD = "HOUSEHOLD", "Household Help"
        OTHER = "OTHER", "Other Assistance"

    class CreatedVia(models.TextChoices):
        FORM = "FORM", "Web Form"
        VOICE = "VOICE", "Voice Assistance"

    elder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="service_requests",
    )
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.GROCERIES)
    area = models.CharField(max_length=120)
    preferred_time = models.CharField(max_length=120, default="Today, flexible")
    details = models.TextField()
    voice_note = models.FileField(
        storage=private_storage,
        upload_to="voice_notes/",
        blank=True,
        null=True,
        help_text="Optional recorded audio note for the assigned Helper.",
    )
    created_via = models.CharField(max_length=10, choices=CreatedVia.choices, default=CreatedVia.FORM)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.get_category_display()} for {self.elder.display_name} ({self.area})"


class Booking(models.Model):
    """Linear booking lifecycle linking an Elder, Service Request, and verified Helper."""

    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        ACCEPTED = "ACCEPTED", "Accepted"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        DECLINED = "DECLINED", "Declined"
        CANCELLED = "CANCELLED", "Cancelled"

    service_request = models.ForeignKey(
        ServiceRequest,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    elder = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="elder_bookings",
    )
    helper = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="helper_bookings",
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.REQUESTED)
    # Optional map coordinates (live GPS tracking deferred to future enhancement).
    current_lat = models.FloatField(null=True, blank=True)
    current_lng = models.FloatField(null=True, blank=True)
    location_updated_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Booking #{self.pk}: {self.helper.display_name} → {self.elder.display_name} ({self.status})"

    @property
    def step_index(self) -> int:
        order = {
            self.Status.REQUESTED: 1,
            self.Status.ACCEPTED: 2,
            self.Status.IN_PROGRESS: 3,
            self.Status.COMPLETED: 4,
        }
        return order.get(self.status, 0)
