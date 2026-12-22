"""Service Requests, Voice Notes, Verified Helper Booking, and OpenStreetMap visit view."""

import os

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import ElderProfile, HelperProfile, User, can_access_elder, get_linked_elders
from safety.models import Notification
from safety.services import notify_family_and_admins, notify_user
from .models import Booking, ServiceRequest

ALLOWED_AUDIO_EXTS = {".webm", ".ogg", ".mp3", ".m4a", ".wav"}


@role_required(User.Role.ELDER)
def request_help_view(request):
    """Combined Service Request form (speech-to-text + voice note recorder) and available verified Helpers."""
    category = request.GET.get("category", ServiceRequest.Category.GROCERIES).upper()
    area = request.GET.get("area", request.user.area or "Indiranagar").strip()
    preferred_time = request.GET.get("preferred_time", "Today • 4:00 PM – 5:00 PM").strip()
    details = request.GET.get("details", "").strip()
    created_via = request.GET.get("created_via", ServiceRequest.CreatedVia.FORM).upper()

    verified_helpers = (
        HelperProfile.objects.select_related("user")
        .filter(verification_status=HelperProfile.VerificationStatus.VERIFIED)
        .order_by("-is_available", "-rating", "user__first_name")
    )

    return render(
        request,
        "assistance/request_help.html",
        {
            "category": category,
            "area": area,
            "preferred_time": preferred_time,
            "details": details,
            "created_via": created_via,
            "categories": ServiceRequest.Category.choices,
            "verified_helpers": verified_helpers,
        },
    )


@role_required(User.Role.ELDER)
@require_POST
def create_booking_view(request):
    """Create a ServiceRequest (with optional voice note) and book the chosen verified Helper."""
    helper_id = request.POST.get("helper_id")
    helper_profile = get_object_or_404(
        HelperProfile.objects.select_related("user"),
        pk=helper_id,
        verification_status=HelperProfile.VerificationStatus.VERIFIED,
    )

    category = request.POST.get("category", ServiceRequest.Category.GROCERIES).upper()
    if category not in {c.value for c in ServiceRequest.Category}:
        category = ServiceRequest.Category.GROCERIES

    area = request.POST.get("area", request.user.area or "Local Area").strip()
    preferred_time = request.POST.get("preferred_time", "Today, flexible").strip()
    details = request.POST.get("details", "").strip() or f"Assistance needed: {category.title()}"
    created_via = request.POST.get("created_via", ServiceRequest.CreatedVia.FORM).upper()
    if created_via not in {c.value for c in ServiceRequest.CreatedVia}:
        created_via = ServiceRequest.CreatedVia.FORM

    voice_note = request.FILES.get("voice_note")
    if voice_note:
        ext = os.path.splitext(voice_note.name)[1].lower()
        if ext not in ALLOWED_AUDIO_EXTS or voice_note.size > settings.MAX_UPLOAD_BYTES:
            messages.error(request, "Voice note must be WebM, OGG, MP3, M4A, or WAV under 5 MB.")
            return redirect("assistance:request_help")
        created_via = ServiceRequest.CreatedVia.VOICE

    elder_profile, _ = ElderProfile.objects.get_or_create(user=request.user)
    service_req = ServiceRequest.objects.create(
        elder=request.user,
        category=category,
        area=area,
        preferred_time=preferred_time,
        details=details,
        voice_note=voice_note,
        created_via=created_via,
    )
    # Seed a helper starting pin slightly offset from the Elder's home so both pins render on the map.
    booking = Booking.objects.create(
        service_request=service_req,
        elder=request.user,
        helper=helper_profile.user,
        status=Booking.Status.REQUESTED,
        current_lat=elder_profile.home_lat - 0.009,
        current_lng=elder_profile.home_lng - 0.011,
        location_updated_at=timezone.now(),
    )

    notify_user(
        helper_profile.user,
        "New Booking Request",
        f"{request.user.display_name} requested {service_req.get_category_display()} in {area}.",
        level=Notification.Level.TEAL,
    )
    notify_family_and_admins(
        request.user,
        "Helper Booking Created",
        f"{request.user.display_name} booked {helper_profile.user.display_name} for {service_req.get_category_display()}.",
        level=Notification.Level.INFO,
    )
    messages.success(request, f"Booking sent to {helper_profile.user.display_name}!")
    return redirect("assistance:booking_detail", booking_id=booking.pk)


@login_required
def bookings_list_view(request):
    user = request.user
    if user.is_elder:
        bookings = Booking.objects.select_related("service_request", "helper", "elder").filter(elder=user)
    elif user.is_helper:
        bookings = Booking.objects.select_related("service_request", "helper", "elder").filter(helper=user)
    elif user.is_family:
        elders = get_linked_elders(user)
        bookings = Booking.objects.select_related("service_request", "helper", "elder").filter(elder__in=elders)
    else:
        bookings = Booking.objects.select_related("service_request", "helper", "elder").all()

    return render(request, "assistance/bookings_list.html", {"bookings": bookings})


@login_required
def booking_detail_view(request, booking_id: int):
    booking = get_object_or_404(
        Booking.objects.select_related("service_request", "elder", "helper", "helper__helper_profile"),
        pk=booking_id,
    )
    if not (booking.helper_id == request.user.pk or can_access_elder(request.user, booking.elder)):
        messages.error(request, "You are not authorized to view this booking.")
        return redirect("core:dashboard")

    elder_profile, _ = ElderProfile.objects.get_or_create(user=booking.elder)
    return render(
        request,
        "assistance/booking_detail.html",
        {"booking": booking, "elder_profile": elder_profile},
    )


@login_required
def download_voice_note_view(request, booking_id: int):
    """Serve an Elder's recorded voice note only to authorized users."""
    booking = get_object_or_404(Booking.objects.select_related("service_request", "elder", "helper"), pk=booking_id)
    if not (booking.helper_id == request.user.pk or can_access_elder(request.user, booking.elder)):
        raise Http404("Not authorized")
    note = booking.service_request.voice_note
    if not note:
        raise Http404("No voice note attached")
    return FileResponse(note.open("rb"), filename=os.path.basename(note.name))


@login_required
@require_POST
def update_booking_status_view(request, booking_id: int):
    booking = get_object_or_404(Booking.objects.select_related("service_request", "elder", "helper"), pk=booking_id)
    new_status = request.POST.get("status", "").upper()

    is_helper_owner = request.user.pk == booking.helper_id
    is_elder_owner = request.user.pk == booking.elder_id
    is_admin = request.user.is_admin_user

    allowed = False
    if is_helper_owner and new_status in {
        Booking.Status.ACCEPTED,
        Booking.Status.DECLINED,
        Booking.Status.IN_PROGRESS,
        Booking.Status.COMPLETED,
    }:
        allowed = True
    elif (is_elder_owner or is_admin) and new_status in {Booking.Status.CANCELLED, Booking.Status.COMPLETED}:
        allowed = True

    if not allowed:
        messages.error(request, "You cannot make that booking status change.")
        return redirect("assistance:booking_detail", booking_id=booking.pk)

    booking.status = new_status
    booking.save()

    if new_status == Booking.Status.COMPLETED:
        hp = HelperProfile.objects.filter(user=booking.helper).first()
        if hp:
            hp.completed_visits += 1
            hp.save(update_fields=["completed_visits"])

    notify_user(
        booking.elder,
        f"Booking {booking.get_status_display()}",
        f"{booking.helper.display_name} marked your {booking.service_request.get_category_display()} visit as {booking.get_status_display()}.",
        level=Notification.Level.TEAL,
    )
    notify_family_and_admins(
        booking.elder,
        f"Visit {booking.get_status_display()}",
        f"{booking.helper.display_name} → {booking.elder.display_name}: {booking.get_status_display()}.",
        level=Notification.Level.TEAL,
    )
    messages.success(request, f"Booking updated to {booking.get_status_display()}.")
    return redirect(request.POST.get("next") or "assistance:booking_detail", booking_id=booking.pk)


@role_required(User.Role.FAMILY, User.Role.ADMIN)
def live_tracking_view(request):
    """Map overview showing active visits (live GPS streaming deferred to future enhancement)."""
    elders = get_linked_elders(request.user)
    active_booking = (
        Booking.objects.select_related("service_request", "elder", "helper", "elder__elder_profile")
        .filter(elder__in=elders, status__in=[Booking.Status.ACCEPTED, Booking.Status.IN_PROGRESS])
        .first()
    )
    return render(request, "assistance/live_tracking.html", {"active_booking": active_booking})
