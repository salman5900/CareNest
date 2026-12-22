"""Notification helpers (database-backed in-app alerts + console email for SOS)."""

from django.conf import settings
from django.core.mail import send_mail

from accounts.models import HelperProfile, User
from .models import Notification


def notify_user(recipient: User, title: str, message: str, level: str = Notification.Level.INFO) -> Notification:
    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        level=level,
    )


def get_nearby_verified_helpers(area: str) -> list[User]:
    """Return verified Helpers matching the Elder's locality (fallback: all verified Helpers)."""
    verified = HelperProfile.objects.select_related("user").filter(
        verification_status=HelperProfile.VerificationStatus.VERIFIED
    )
    target = (area or "").strip().lower()
    if not target:
        return [hp.user for hp in verified]

    target_words = {w.strip(".,") for w in target.split() if len(w.strip(".,")) > 3}
    matched = []
    for hp in verified:
        helper_area = (hp.user.area or "").strip().lower()
        if not helper_area:
            continue
        if target in helper_area or helper_area in target or any(w in helper_area for w in target_words):
            matched.append(hp.user)

    return matched if matched else [hp.user for hp in verified]


def notify_family_and_admins(
    elder: User,
    title: str,
    message: str,
    level: str = Notification.Level.WARNING,
    send_email: bool = False,
    include_nearby_helpers: bool = False,
    area_note: str = "",
) -> dict:
    """Notify linked Family Members, all Admins, and optionally nearby verified Helpers."""
    family_users = list(User.objects.filter(elder_links__elder=elder).distinct())
    admins = list(User.objects.filter(role=User.Role.ADMIN) | User.objects.filter(is_superuser=True))
    nearby_helpers = get_nearby_verified_helpers(area_note or elder.area) if include_nearby_helpers else []

    recipients = list({u.pk: u for u in family_users + admins + nearby_helpers}.values())

    emails = []
    for user in recipients:
        notify_user(user, title, message, level=level)
        if user.email:
            emails.append(user.email)

    if send_email and emails:
        send_mail(
            subject=f"[CareNest] {title}",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=emails,
            fail_silently=True,
        )
    return {
        "emails": emails,
        "helpers_count": len(nearby_helpers),
        "total_count": len(recipients),
    }
