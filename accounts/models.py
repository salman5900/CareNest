"""User accounts, role profiles, helper verification, and family links."""

import secrets
import string

from django.contrib.auth.models import AbstractUser
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from django.db import models

# Sensitive files (ID proofs, health records) are stored outside public static/media.
private_storage = FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def generate_family_link_code() -> str:
    """Create a short, easy-to-read code such as CN-4821."""
    digits = "".join(secrets.choice(string.digits) for _ in range(4))
    return f"CN-{digits}"


class User(AbstractUser):
    """Single User model with an explicit role field for clear access control."""

    class Role(models.TextChoices):
        ELDER = "ELDER", "Elder"
        HELPER = "HELPER", "Helper"
        FAMILY = "FAMILY", "Family Member"
        ADMIN = "ADMIN", "Admin"

    role = models.CharField(
        max_length=12,
        choices=Role.choices,
        default=Role.ELDER,
    )
    phone = models.CharField(max_length=20, blank=True)
    area = models.CharField(max_length=120, blank=True, help_text="Neighbourhood or locality")
    avatar = models.FileField(storage=private_storage, upload_to="avatars/", blank=True, null=True)

    def __str__(self) -> str:
        full_name = self.get_full_name().strip() or self.username
        return f"{full_name} ({self.get_role_display()})"

    @property
    def display_name(self) -> str:
        return self.get_full_name().strip() or self.username

    @property
    def initials(self) -> str:
        parts = self.display_name.split()
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return self.display_name[:2].upper()

    @property
    def is_elder(self) -> bool:
        return self.role == self.Role.ELDER

    @property
    def is_helper(self) -> bool:
        return self.role == self.Role.HELPER

    @property
    def is_family(self) -> bool:
        return self.role == self.Role.FAMILY

    @property
    def is_admin_user(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser


class ElderProfile(models.Model):
    """Extra profile details owned by an Elder."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="elder_profile")
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    address = models.CharField(max_length=255, blank=True)
    emergency_note = models.TextField(blank=True, help_text="Allergies or key instructions for SOS.")
    family_link_code = models.CharField(max_length=12, unique=True, default=generate_family_link_code)
    home_lat = models.FloatField(default=12.9716)
    home_lng = models.FloatField(default=77.6412)

    def __str__(self) -> str:
        return f"ElderProfile: {self.user.display_name} ({self.family_link_code})"

    def regenerate_code(self) -> str:
        code = generate_family_link_code()
        while ElderProfile.objects.filter(family_link_code=code).exists():
            code = generate_family_link_code()
        self.family_link_code = code
        self.save(update_fields=["family_link_code"])
        return code


class HelperProfile(models.Model):
    """Profile and admin verification status for a local Helper."""

    class VerificationStatus(models.TextChoices):
        PENDING = "PENDING", "Pending Review"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="helper_profile")
    services = models.CharField(
        max_length=200,
        default="GROCERIES,MEDICINE",
        help_text="Comma-separated service codes: GROCERIES, MEDICINE, HOUSEHOLD, OTHER",
    )
    bio = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
    verification_status = models.CharField(
        max_length=12,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
    )
    id_proof = models.FileField(
        storage=private_storage,
        upload_to="id_proofs/",
        blank=True,
        null=True,
    )
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=4.8)
    completed_visits = models.PositiveIntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"HelperProfile: {self.user.display_name} ({self.verification_status})"

    @property
    def service_list(self) -> list[str]:
        return [s.strip().upper() for s in self.services.split(",") if s.strip()]

    @property
    def service_labels(self) -> str:
        labels = {
            "GROCERIES": "Groceries",
            "MEDICINE": "Medicine",
            "HOUSEHOLD": "Household",
            "OTHER": "Other",
        }
        return " & ".join(labels.get(code, code.title()) for code in self.service_list)


class FamilyLink(models.Model):
    """Authorized link connecting a Family Member to an Elder."""

    elder = models.ForeignKey(User, on_delete=models.CASCADE, related_name="family_links")
    family_member = models.ForeignKey(User, on_delete=models.CASCADE, related_name="elder_links")
    relationship = models.CharField(max_length=60, default="Family Member")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("elder", "family_member")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.family_member.display_name} → {self.elder.display_name}"


def get_linked_elders(user: User):
    """Return Elders that a Family Member (or Admin) is authorized to view."""
    if user.is_elder:
        return User.objects.filter(pk=user.pk)
    if user.is_family:
        return User.objects.filter(family_links__family_member=user).distinct()
    if user.is_admin_user:
        return User.objects.filter(role=User.Role.ELDER)
    return User.objects.none()


def can_access_elder(user: User, elder: User) -> bool:
    """Server-side authorization check before exposing an Elder's private data."""
    if user.is_admin_user:
        return True
    if user.pk == elder.pk:
        return True
    if user.is_family:
        return FamilyLink.objects.filter(elder=elder, family_member=user).exists()
    return False
