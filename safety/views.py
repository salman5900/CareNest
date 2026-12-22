"""Emergency SOS trigger, alert management, and in-app notification inbox."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import ElderProfile, User, can_access_elder, get_linked_elders
from .models import Notification, SOSAlert
from .services import notify_family_and_admins


@role_required(User.Role.ELDER, User.Role.FAMILY, User.Role.ADMIN)
def sos_list_view(request):
    elders = get_linked_elders(request.user)
    alerts = SOSAlert.objects.select_related("elder").filter(elder__in=elders)
    return render(request, "safety/sos_list.html", {"alerts": alerts})


@role_required(User.Role.ELDER)
@require_POST
def trigger_sos_view(request):
    """One-tap SOS alert capturing geolocation (or fallback home coordinates)."""
    profile, _ = ElderProfile.objects.get_or_create(user=request.user)
    lat_raw = request.POST.get("lat")
    lng_raw = request.POST.get("lng")

    try:
        lat = float(lat_raw) if lat_raw else profile.home_lat
        lng = float(lng_raw) if lng_raw else profile.home_lng
    except (TypeError, ValueError):
        lat, lng = profile.home_lat, profile.home_lng

    area_note = request.POST.get("area_note", "").strip() or request.user.area or profile.address or "Home location"

    alert = SOSAlert.objects.create(
        elder=request.user,
        lat=lat,
        lng=lng,
        area_note=area_note,
        status=SOSAlert.Status.ACTIVE,
    )

    result = notify_family_and_admins(
        request.user,
        f"EMERGENCY SOS — {request.user.display_name}",
        f"{request.user.display_name} triggered an SOS alert at {area_note} ({lat:.4f}, {lng:.4f}).",
        level=Notification.Level.SOS,
        send_email=True,
        include_nearby_helpers=True,
        area_note=area_note,
    )
    notified_msg = (
        f"SOS Alert #{alert.pk} sent! Notified {result['total_count']} contact(s) "
        f"(including {result['helpers_count']} nearby helper(s) & Admins)."
    )
    messages.error(request, notified_msg)
    return redirect(request.POST.get("next") or "safety:sos_list")


@role_required(User.Role.FAMILY, User.Role.ADMIN)
@require_POST
def update_sos_status_view(request, alert_id: int):
    alert = get_object_or_404(SOSAlert.objects.select_related("elder"), pk=alert_id)
    if not can_access_elder(request.user, alert.elder):
        messages.error(request, "You are not authorized to update that SOS alert.")
        return redirect("core:dashboard")

    new_status = request.POST.get("status", SOSAlert.Status.ACKNOWLEDGED).upper()
    if new_status in {SOSAlert.Status.ACKNOWLEDGED, SOSAlert.Status.RESOLVED}:
        alert.status = new_status
        if new_status == SOSAlert.Status.RESOLVED:
            alert.resolved_at = timezone.now()
        alert.save(update_fields=["status", "resolved_at"])
        messages.success(request, f"SOS Alert #{alert.pk} marked {alert.get_status_display()}.")

    return redirect(request.POST.get("next") or "safety:sos_list")


@login_required
def notifications_view(request):
    if request.method == "POST" and request.POST.get("action") == "mark_all_read":
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
        return redirect("safety:notifications")

    notifications = Notification.objects.filter(recipient=request.user)[:50]
    return render(request, "safety/notifications.html", {"notifications": notifications})


@login_required
@require_POST
def mark_notification_read_view(request, notification_id: int):
    """Dismiss a single notification for the current user (e.g. Helper clicking 'Message Received')."""
    note = get_object_or_404(Notification, pk=notification_id, recipient=request.user)
    note.is_read = True
    note.save(update_fields=["is_read"])
    messages.success(request, "Alert acknowledged and dismissed from your dashboard.")
    return redirect(request.POST.get("next") or "core:dashboard")
