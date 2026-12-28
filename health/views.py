"""Medicines, Dose Logs, Appointments, and private permission-checked Health Records."""

import os
from datetime import datetime, time, timedelta

from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_datetime, parse_time
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from accounts.models import User, can_access_elder, get_linked_elders
from safety.models import Notification
from safety.services import notify_family_and_admins
from .models import Appointment, DoseLog, HealthRecord, Medicine

ALLOWED_RECORD_EXTS = {".pdf", ".jpg", ".jpeg", ".png"}
VALID_RECORD_TYPES = {choice.value for choice in HealthRecord.RecordType}


def _parse_local_datetime(raw: str):
    """Parse an HTML datetime-local value safely into an aware datetime (or None)."""
    parsed = parse_datetime((raw or "").strip())
    if parsed is None:
        return None
    if timezone.is_naive(parsed):
        return timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def _default_appointment_local() -> str:
    tomorrow = timezone.localtime() + timedelta(days=1)
    dt = datetime.combine(tomorrow.date(), time(10, 0))
    return dt.strftime("%Y-%m-%dT%H:%M")


@role_required(User.Role.ELDER, User.Role.FAMILY, User.Role.ADMIN)
def medicines_view(request):
    elders = get_linked_elders(request.user)
    editing = None

    if request.method == "POST" and request.user.is_elder:
        medicine_id = request.POST.get("medicine_id", "").strip()
        name = request.POST.get("name", "").strip()
        dosage = request.POST.get("dosage", "").strip() or "1 tablet"
        raw_time = request.POST.get("scheduled_time", "").strip() or "08:30"
        sched_time = parse_time(raw_time)

        if not name or sched_time is None:
            messages.error(request, "Please enter a medicine name and a valid time (e.g. 08:30).")
            return redirect("health:medicines")

        if medicine_id:
            med = get_object_or_404(Medicine, pk=medicine_id, elder=request.user)
            med.name = name
            med.dosage = dosage
            med.scheduled_time = sched_time
            med.save(update_fields=["name", "dosage", "scheduled_time"])
            messages.success(request, f"Updated medicine: {name}.")
        else:
            Medicine.objects.create(
                elder=request.user,
                name=name,
                dosage=dosage,
                scheduled_time=sched_time,
            )
            messages.success(request, f"Added medicine reminder: {name}.")
        return redirect("health:medicines")

    if request.user.is_elder and request.GET.get("edit"):
        editing = Medicine.objects.filter(pk=request.GET.get("edit"), elder=request.user).first()

    medicines = Medicine.objects.select_related("elder").prefetch_related("dose_logs").filter(
        elder__in=elders, is_active=True
    )
    med_rows = [{"medicine": m, "today_status": m.today_status()} for m in medicines]
    return render(
        request,
        "health/medicines.html",
        {
            "med_rows": med_rows,
            "editing": editing,
            "default_time": editing.scheduled_time.strftime("%H:%M") if editing else "08:30",
        },
    )


@role_required(User.Role.ELDER)
@require_POST
def delete_medicine_view(request, medicine_id: int):
    medicine = get_object_or_404(Medicine, pk=medicine_id, elder=request.user)
    name = medicine.name
    medicine.delete()
    messages.success(request, f"Removed medicine: {name}.")
    return redirect("health:medicines")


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
    editing = None

    if request.method == "POST" and request.user.is_elder:
        appointment_id = request.POST.get("appointment_id", "").strip()
        doctor_name = request.POST.get("doctor_name", "").strip()
        hospital = request.POST.get("hospital", "").strip()
        parsed_dt = _parse_local_datetime(request.POST.get("date_time", ""))
        purpose = request.POST.get("purpose", "").strip()

        if not doctor_name or not hospital or parsed_dt is None:
            messages.error(request, "Please enter doctor name, hospital/clinic, and a valid date & time.")
            return redirect("health:appointments")

        if appointment_id:
            appt = get_object_or_404(Appointment, pk=appointment_id, elder=request.user)
            appt.doctor_name = doctor_name
            appt.hospital = hospital
            appt.date_time = parsed_dt
            appt.purpose = purpose
            appt.save(update_fields=["doctor_name", "hospital", "date_time", "purpose"])
            messages.success(request, f"Updated appointment with {doctor_name}.")
        else:
            appt = Appointment.objects.create(
                elder=request.user,
                doctor_name=doctor_name,
                hospital=hospital,
                date_time=parsed_dt,
                purpose=purpose,
            )
            notify_family_and_admins(
                request.user,
                "Appointment Added",
                f"{request.user.display_name} scheduled {appt.doctor_name} at {appt.hospital}.",
                level=Notification.Level.INFO,
            )
            messages.success(request, f"Appointment with {doctor_name} saved.")
        return redirect("health:appointments")

    if request.user.is_elder and request.GET.get("edit"):
        editing = Appointment.objects.filter(pk=request.GET.get("edit"), elder=request.user).first()

    default_dt = (
        timezone.localtime(editing.date_time).strftime("%Y-%m-%dT%H:%M")
        if editing
        else _default_appointment_local()
    )
    appointments = Appointment.objects.select_related("elder").filter(elder__in=elders)
    return render(
        request,
        "health/appointments.html",
        {"appointments": appointments, "editing": editing, "default_dt": default_dt},
    )


@role_required(User.Role.ELDER)
@require_POST
def delete_appointment_view(request, appointment_id: int):
    appt = get_object_or_404(Appointment, pk=appointment_id, elder=request.user)
    doctor = appt.doctor_name
    appt.delete()
    messages.success(request, f"Removed appointment with {doctor}.")
    return redirect("health:appointments")


@role_required(User.Role.ELDER, User.Role.FAMILY, User.Role.ADMIN)
def records_view(request):
    elders = get_linked_elders(request.user)
    editing = None

    if request.method == "POST" and request.user.is_elder:
        record_id = request.POST.get("record_id", "").strip()
        title = request.POST.get("title", "").strip()
        record_type = request.POST.get("record_type", HealthRecord.RecordType.REPORT).upper()
        if record_type not in VALID_RECORD_TYPES:
            record_type = HealthRecord.RecordType.REPORT
        notes = request.POST.get("notes", "").strip()
        upload = request.FILES.get("file")

        if not title:
            messages.error(request, "Please enter a short title for the health record.")
            return redirect("health:records")

        if upload:
            ext = os.path.splitext(upload.name)[1].lower()
            if ext not in ALLOWED_RECORD_EXTS or upload.size > settings.MAX_UPLOAD_BYTES:
                messages.error(request, "File must be PDF, JPG, or PNG and under 5 MB.")
                return redirect("health:records")

        if record_id:
            rec = get_object_or_404(HealthRecord, pk=record_id, elder=request.user)
            rec.title = title
            rec.record_type = record_type
            rec.notes = notes
            if upload:
                rec.file = upload
            rec.save()
            messages.success(request, f"Updated health record '{title}'.")
        else:
            if not upload:
                messages.error(request, "Please choose a PDF, JPG, or PNG file to upload.")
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

    if request.user.is_elder and request.GET.get("edit"):
        editing = HealthRecord.objects.filter(pk=request.GET.get("edit"), elder=request.user).first()

    records = HealthRecord.objects.select_related("elder").filter(elder__in=elders)
    return render(
        request,
        "health/records.html",
        {
            "records": records,
            "record_types": HealthRecord.RecordType.choices,
            "editing": editing,
        },
    )


@role_required(User.Role.ELDER)
@require_POST
def delete_record_view(request, record_id: int):
    record = get_object_or_404(HealthRecord, pk=record_id, elder=request.user)
    title = record.title
    if record.file:
        record.file.delete(save=False)
    record.delete()
    messages.success(request, f"Deleted health record '{title}'.")
    return redirect("health:records")


@role_required(User.Role.ELDER, User.Role.FAMILY, User.Role.ADMIN)
def download_record_view(request, record_id: int):
    """Server-side permission check before serving any private health record file."""
    record = get_object_or_404(HealthRecord.objects.select_related("elder"), pk=record_id)
    if not can_access_elder(request.user, record.elder):
        raise Http404("Not authorized")
    return FileResponse(record.file.open("rb"), filename=os.path.basename(record.file.name))
