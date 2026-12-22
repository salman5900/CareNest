"""Medicines, Dose Logs, Appointments, and private permission-checked Health Records."""

import os

from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User, can_access_elder, get_linked_elders
from safety.models import Notification
from safety.services import notify_family_and_admins
from .models import Appointment, DoseLog, HealthRecord, Medicine

ALLOWED_RECORD_EXTS = {".pdf", ".jpg", ".jpeg", ".png"}


@role_required(User.Role.ELDER, User.Role.FAMILY, User.Role.ADMIN)
def medicines_view(request):
    elders = get_linked_elders(request.user)
    if request.method == "POST" and request.user.is_elder:
        name = request.POST.get("name", "").strip()
        dosage = request.POST.get("dosage", "").strip()
        scheduled_time = request.POST.get("scheduled_time", "").strip()
        if name and dosage and scheduled_time:
            Medicine.objects.create(
                elder=request.user,
                name=name,
                dosage=dosage,
                scheduled_time=scheduled_time,
            )
            messages.success(request, f"Added medicine reminder: {name}.")
        else:
            messages.error(request, "Please fill in medicine name, dosage, and time.")
        return redirect("health:medicines")

    medicines = Medicine.objects.select_related("elder").prefetch_related("dose_logs").filter(
        elder__in=elders, is_active=True
    )
    med_rows = [{"medicine": m, "today_status": m.today_status()} for m in medicines]
    return render(request, "health/medicines.html", {"med_rows": med_rows})


@role_required(User.Role.ELDER)
@require_POST
def log_dose_view(request, medicine_id: int):
    medicine = get_object_or_404(Medicine, pk=medicine_id, elder=request.user)
    status = request.POST.get("status", DoseLog.Status.TAKEN).upper()
    if status not in {DoseLog.Status.TAKEN, DoseLog.Status.MISSED}:
        status = DoseLog.Status.TAKEN

    today = timezone.localdate()
    DoseLog.objects.update_or_create(
        medicine=medicine,
        date=today,
        defaults={"status": status},
    )

    if status == DoseLog.Status.MISSED:
        notify_family_and_admins(
            request.user,
            "Missed Medicine Dose",
            f"{request.user.display_name} marked {medicine.name} ({medicine.scheduled_time:%I:%M %p}) as missed today.",
            level=Notification.Level.WARNING,
        )
        messages.warning(request, f"{medicine.name} marked missed. Linked family notified.")
    else:
        messages.success(request, f"{medicine.name} marked as taken.")

    return redirect(request.POST.get("next") or "health:medicines")


@role_required(User.Role.ELDER, User.Role.FAMILY, User.Role.ADMIN)
def appointments_view(request):
    elders = get_linked_elders(request.user)
    if request.method == "POST" and request.user.is_elder:
        doctor_name = request.POST.get("doctor_name", "").strip()
        hospital = request.POST.get("hospital", "").strip()
        date_time = request.POST.get("date_time", "").strip()
        purpose = request.POST.get("purpose", "").strip()
        if doctor_name and hospital and date_time:
            appt = Appointment.objects.create(
                elder=request.user,
                doctor_name=doctor_name,
                hospital=hospital,
                date_time=date_time,
                purpose=purpose,
            )
            notify_family_and_admins(
                request.user,
                "Appointment Added",
                f"{request.user.display_name} scheduled {appt.doctor_name} at {appt.hospital}.",
                level=Notification.Level.INFO,
            )
            messages.success(request, f"Appointment with {doctor_name} saved.")
        else:
            messages.error(request, "Please fill in doctor, hospital, and date/time.")
        return redirect("health:appointments")

    appointments = Appointment.objects.select_related("elder").filter(elder__in=elders)
    return render(request, "health/appointments.html", {"appointments": appointments})


@role_required(User.Role.ELDER, User.Role.FAMILY, User.Role.ADMIN)
def records_view(request):
    elders = get_linked_elders(request.user)
    if request.method == "POST" and request.user.is_elder:
        title = request.POST.get("title", "").strip()
        record_type = request.POST.get("record_type", HealthRecord.RecordType.REPORT).upper()
        notes = request.POST.get("notes", "").strip()
        upload = request.FILES.get("file")

        if not title or not upload:
            messages.error(request, "Please enter a title and choose a PDF, JPG, or PNG file.")
            return redirect("health:records")

        ext = os.path.splitext(upload.name)[1].lower()
        if ext not in ALLOWED_RECORD_EXTS or upload.size > settings.MAX_UPLOAD_BYTES:
            messages.error(request, "File must be PDF, JPG, or PNG and under 5 MB.")
            return redirect("health:records")

        HealthRecord.objects.create(
            elder=request.user,
            title=title,
            record_type=record_type,
            file=upload,
            notes=notes,
        )
        notify_family_and_admins(
            request.user,
            "Health Record Uploaded",
            f"{request.user.display_name} securely uploaded '{title}'.",
            level=Notification.Level.INFO,
        )
        messages.success(request, f"Saved health record '{title}' securely.")
        return redirect("health:records")

    records = HealthRecord.objects.select_related("elder").filter(elder__in=elders)
    return render(
        request,
        "health/records.html",
        {"records": records, "record_types": HealthRecord.RecordType.choices},
    )


@role_required(User.Role.ELDER, User.Role.FAMILY, User.Role.ADMIN)
def download_record_view(request, record_id: int):
    """Server-side permission check before serving any private health record file."""
    record = get_object_or_404(HealthRecord.objects.select_related("elder"), pk=record_id)
    if not can_access_elder(request.user, record.elder):
        raise Http404("Not authorized")
    return FileResponse(record.file.open("rb"), filename=os.path.basename(record.file.name))
