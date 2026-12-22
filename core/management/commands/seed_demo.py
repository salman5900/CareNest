"""Seed realistic CareNest demo accounts and records for localhost vivas."""

from datetime import time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import ElderProfile, FamilyLink, HelperProfile, User
from assistance.models import Booking, ServiceRequest
from health.models import Appointment, DoseLog, Medicine
from safety.models import Notification, SOSAlert


class Command(BaseCommand):
    help = "Create demo accounts for all 4 roles (Elder, Helper, Family, Admin) and sample data."

    def handle(self, *args, **options):
        password = "password123"

        def upsert_user(username, email, first, last, role, area, phone="9876543210", is_staff=False, is_super=False):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "first_name": first,
                    "last_name": last,
                    "role": role,
                    "area": area,
                    "phone": phone,
                    "is_staff": is_staff,
                    "is_superuser": is_super,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            return user

        admin_user = upsert_user(
            "admin", "admin@carenest.local", "CareNest", "Admin",
            User.Role.ADMIN, "Bengaluru", is_staff=True, is_super=True,
        )
        elder = upsert_user(
            "ramesh", "ramesh.elder@carenest.local", "Ramesh", "Nair",
            User.Role.ELDER, "Indiranagar, 2nd Stage", "9845011122",
        )
        elder2 = upsert_user(
            "lakshmi", "lakshmi.elder@carenest.local", "Lakshmi", "Iyer",
            User.Role.ELDER, "Indiranagar, 1st Stage", "9845022233",
        )
        family = upsert_user(
            "priya", "priya.family@carenest.local", "Priya", "Nair",
            User.Role.FAMILY, "Koramangala", "9845033344",
        )
        helper1 = upsert_user(
            "ananya", "ananya.helper@carenest.local", "Ananya", "Menon",
            User.Role.HELPER, "Indiranagar", "9845044455",
        )
        helper2 = upsert_user(
            "karthik", "karthik.helper@carenest.local", "Karthik", "Rao",
            User.Role.HELPER, "Indiranagar", "9845055566",
        )
        helper3 = upsert_user(
            "sunita", "sunita.helper@carenest.local", "Sunita", "Devi",
            User.Role.HELPER, "Domlur", "9845066677",
        )
        pending1 = upsert_user(
            "meera", "meera.helper@carenest.local", "Meera", "Krishnan",
            User.Role.HELPER, "Indiranagar", "9845077788",
        )
        pending2 = upsert_user(
            "suresh", "suresh.helper@carenest.local", "Suresh", "Babu",
            User.Role.HELPER, "Koramangala", "9845088899",
        )

        # Profiles
        ElderProfile.objects.get_or_create(
            user=elder,
            defaults={
                "age": 72,
                "address": "12th Main, Indiranagar 2nd Stage",
                "emergency_note": "Mild hypertension; takes Amlodipine 5mg daily.",
                "family_link_code": "CN-4821",
                "home_lat": 12.9716,
                "home_lng": 77.6412,
            },
        )
        ElderProfile.objects.get_or_create(
            user=elder2,
            defaults={
                "age": 74,
                "address": "6th Cross, Indiranagar 1st Stage",
                "family_link_code": "CN-5932",
                "home_lat": 12.9784,
                "home_lng": 77.6408,
            },
        )

        for u, services, status, rating, visits, bio in [
            (helper1, "GROCERIES,MEDICINE", HelperProfile.VerificationStatus.VERIFIED, 4.9, 42, "Experienced neighbourhood helper specializing in grocery and pharmacy runs."),
            (helper2, "GROCERIES,HOUSEHOLD", HelperProfile.VerificationStatus.VERIFIED, 4.7, 28, "Reliable local helper for groceries and light household chores."),
            (helper3, "MEDICINE,GROCERIES", HelperProfile.VerificationStatus.VERIFIED, 4.8, 19, "Friendly helper covering Domlur and nearby Indiranagar."),
            (pending1, "GROCERIES,MEDICINE", HelperProfile.VerificationStatus.PENDING, 4.5, 0, "Local volunteer awaiting ID verification."),
            (pending2, "HOUSEHOLD", HelperProfile.VerificationStatus.PENDING, 4.5, 0, "Available weekdays for household assistance."),
        ]:
            HelperProfile.objects.get_or_create(
                user=u,
                defaults={
                    "services": services,
                    "verification_status": status,
                    "rating": rating,
                    "completed_visits": visits,
                    "bio": bio,
                    "is_available": True,
                },
            )

        FamilyLink.objects.get_or_create(elder=elder, family_member=family, defaults={"relationship": "Daughter"})

        # Medicines & Dose Logs
        today = timezone.localdate()
        med1, _ = Medicine.objects.get_or_create(
            elder=elder, name="Amlodipine 5mg",
            defaults={"dosage": "1 tablet after breakfast", "scheduled_time": time(8, 30)},
        )
        med2, _ = Medicine.objects.get_or_create(
            elder=elder, name="Metformin 500mg",
            defaults={"dosage": "1 tablet with lunch", "scheduled_time": time(13, 0)},
        )
        med3, _ = Medicine.objects.get_or_create(
            elder=elder, name="Vitamin D3",
            defaults={"dosage": "1 capsule after dinner", "scheduled_time": time(20, 30)},
        )
        DoseLog.objects.get_or_create(medicine=med3, date=today, defaults={"status": DoseLog.Status.TAKEN})

        # Appointment
        Appointment.objects.get_or_create(
            elder=elder,
            doctor_name="Dr. Kavita Menon",
            defaults={
                "hospital": "City Care Clinic",
                "date_time": timezone.now() + timedelta(days=2, hours=2),
                "purpose": "Cardiology Check",
            },
        )

        # Service Request + Active Booking (IN_PROGRESS with starting GPS coords)
        if not Booking.objects.filter(elder=elder, helper=helper1).exists():
            sr1 = ServiceRequest.objects.create(
                elder=elder,
                category=ServiceRequest.Category.GROCERIES,
                area="Indiranagar, 2nd Stage",
                preferred_time="Today • 4:00 PM – 5:00 PM",
                details="Milk (2L), whole wheat bread, and fresh vegetables.",
                created_via=ServiceRequest.CreatedVia.FORM,
            )
            Booking.objects.create(
                service_request=sr1,
                elder=elder,
                helper=helper1,
                status=Booking.Status.IN_PROGRESS,
                current_lat=12.9632,
                current_lng=77.6295,
                location_updated_at=timezone.now(),
            )

        if not Booking.objects.filter(elder=elder2, helper=helper1).exists():
            sr2 = ServiceRequest.objects.create(
                elder=elder2,
                category=ServiceRequest.Category.MEDICINE,
                area="Indiranagar, 1st Stage",
                preferred_time="Today • 5:30 PM",
                details="Collect prescription tablets from Apollo Pharmacy.",
                created_via=ServiceRequest.CreatedVia.VOICE,
            )
            Booking.objects.create(
                service_request=sr2,
                elder=elder2,
                helper=helper1,
                status=Booking.Status.REQUESTED,
            )

        # Sample SOS Alert (Active preview)
        if not SOSAlert.objects.filter(elder=elder).exists():
            SOSAlert.objects.create(
                elder=elder,
                lat=12.9716,
                lng=77.6412,
                area_note="Indiranagar, 2nd Stage",
                status=SOSAlert.Status.ACTIVE,
            )

        # Sample Notifications
        if not Notification.objects.filter(recipient=family).exists():
            Notification.objects.bulk_create([
                Notification(
                    recipient=family,
                    title="Missed Medicine Dose",
                    message="Amlodipine 5mg (08:30 AM) is overdue for Ramesh Nair.",
                    level=Notification.Level.WARNING,
                ),
                Notification(
                    recipient=family,
                    title="Visit Started",
                    message="Ananya Menon started Grocery Shopping for Ramesh Nair.",
                    level=Notification.Level.TEAL,
                ),
                Notification(
                    recipient=family,
                    title="Appointment Added",
                    message="Dr. Kavita Menon • City Care Clinic in 2 days.",
                    level=Notification.Level.INFO,
                ),
            ])

        self.stdout.write(self.style.SUCCESS("Seeded CareNest demo accounts (password: password123):"))
        self.stdout.write("  Elder:  ramesh.elder@carenest.local   (Link Code: CN-4821)")
        self.stdout.write("  Helper: ananya.helper@carenest.local  (Verified)")
        self.stdout.write("  Family: priya.family@carenest.local   (Linked to Ramesh)")
        self.stdout.write("  Admin:  admin@carenest.local")
        _ = admin_user
