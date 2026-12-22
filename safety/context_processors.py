"""Lightweight template context processor for unread badges and SOS indicators."""

from accounts.models import HelperProfile, get_linked_elders
from .models import Notification, SOSAlert


def alert_counts(request):
    if not request.user.is_authenticated:
        return {}

    user = request.user
    unread = Notification.objects.filter(recipient=user, is_read=False).count()
    active_sos = 0
    pending_helpers = 0

    if user.is_admin_user:
        active_sos = SOSAlert.objects.filter(status=SOSAlert.Status.ACTIVE).count()
        pending_helpers = HelperProfile.objects.filter(
            verification_status=HelperProfile.VerificationStatus.PENDING
        ).count()
    elif user.is_family or user.is_elder:
        elders = get_linked_elders(user)
        active_sos = SOSAlert.objects.filter(elder__in=elders, status=SOSAlert.Status.ACTIVE).count()

    return {
        "unread_notifications_count": unread,
        "active_sos_count": active_sos,
        "pending_helpers_count": pending_helpers,
    }
