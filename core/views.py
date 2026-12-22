"""Entry routing, About CareNest page, and the four role-based dashboards."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.models import ElderProfile, FamilyLink, HelperProfile, User, get_linked_elders
from assistance.models import Booking
from health.models import Appointment, Medicine
from safety.models import Notification, SOSAlert


def home_view(request):
    """No marketing landing page: send visitors straight to Login or their Dashboard."""
    if request.user.is_authenticated:
        return redirect("core:dashboard")
    return redirect("accounts:login")


def about_view(request):
    return render(request, "core/about.html")


@login_required
def dashboard_view(request):
    user = request.user
    if user.is_admin_user:
        return admin_dashboard(request)
    if user.is_helper:
        return helper_dashboard(request)
    if user.is_family:
        return family_dashboard(request)
    return elder_dashboard(request)


def elder_dashboard(request):
    user = request.user
    elder_profile, _ = ElderProfile.objects.get_or_create(user=user)
    family_links = FamilyLink.objects.select_related("family_member").filter(elder=user)
    medicines = Medicine.objects.prefetch_related("dose_logs").filter(elder=user, is_active=True)
    med_rows = [{"medicine": m, "today_status": m.today_status()} for m in medicines]
    due_count = sum(1 for row in med_rows if row["today_status"] == "DUE")

    next_appointment = Appointment.objects.filter(elder=user, date_time__gte=timezone.now()).first()
    active_booking = (
        Booking.objects.select_related("service_request", "helper", "helper__helper_profile")
        .filter(elder=user, status__in=[Booking.Status.REQUESTED, Booking.Status.ACCEPTED, Booking.Status.IN_PROGRESS])
        .first()
    )

    return render(
        request,
        "core/elder_dashboard.html",
        {
            "elder_profile": elder_profile,
            "family_links": family_links,
            "med_rows": med_rows[:4],
            "due_count": due_count,
            "next_appointment": next_appointment,
            "active_booking": active_booking,
            "today_label": timezone.localtime().strftime("%A"),
        },
    )


def helper_dashboard(request):
    user = request.user
    profile, _ = HelperProfile.objects.get_or_create(user=user)
    pending_bookings = Booking.objects.select_related("service_request", "elder").filter(
        helper=user, status=Booking.Status.REQUESTED
    )
    active_booking = (
        Booking.objects.select_related("service_request", "elder", "elder__elder_profile")
        .filter(helper=user, status__in=[Booking.Status.ACCEPTED, Booking.Status.IN_PROGRESS])
        .first()
    )
    completed_count = Booking.objects.filter(helper=user, status=Booking.Status.COMPLETED).count()
    sos_notifications = list(
        Notification.objects.filter(
            recipient=user, level=Notification.Level.SOS, is_read=False
        )[:5]
    )
    return render(
        request,
        "core/helper_dashboard.html",
        {
            "profile": profile,
            "pending_bookings": pending_bookings,
            "active_booking": active_booking,
            "completed_count": max(completed_count, profile.completed_visits),
            "sos_notifications": sos_notifications,
        },
    )


def family_dashboard(request):
    user = request.user
    elders = get_linked_elders(user)
    primary_elder = elders.select_related("elder_profile").first()
    active_sos = (
        SOSAlert.objects.select_related("elder")
        .filter(elder__in=elders, status=SOSAlert.Status.ACTIVE)
        .first()
    )
    active_booking = (
        Booking.objects.select_related("service_request", "elder", "helper", "elder__elder_profile")
        .filter(elder__in=elders, status=Booking.Status.IN_PROGRESS)
        .first()
    )
    notifications = Notification.objects.filter(recipient=user)[:6]
    return render(
        request,
        "core/family_dashboard.html",
        {
            "elders": elders,
            "primary_elder": primary_elder,
            "active_sos": active_sos,
            "active_booking": active_booking,
            "notifications": notifications,
        },
    )


def admin_dashboard(request):
    total_elders = User.objects.filter(role=User.Role.ELDER).count()
    verified_helpers = HelperProfile.objects.filter(
        verification_status=HelperProfile.VerificationStatus.VERIFIED
    ).count()
    pending_helpers = HelperProfile.objects.select_related("user").filter(
        verification_status=HelperProfile.VerificationStatus.PENDING
    )
    active_sos_alerts = SOSAlert.objects.select_related("elder").filter(
        status=SOSAlert.Status.ACTIVE
    )
    recent_bookings = Booking.objects.select_related("service_request", "elder", "helper")[:5]
    return render(
        request,
        "core/admin_dashboard.html",
        {
            "total_elders": total_elders,
            "verified_helpers": verified_helpers,
            "pending_helpers": pending_helpers,
            "active_sos_alerts": active_sos_alerts,
            "recent_bookings": recent_bookings,
        },
    )
