"""Focused smoke & security tests for CareNest core workflows."""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import ElderProfile, FamilyLink, HelperProfile, User
from assistance.models import Booking, ServiceRequest
from health.models import HealthRecord
from safety.models import SOSAlert


class CareNestCoreTests(TestCase):
    def setUp(self):
        self.elder = User.objects.create_user(
            username="e1", email="e1@test.local", password="password123", role=User.Role.ELDER, area="Indiranagar"
        )
        ElderProfile.objects.create(user=self.elder, family_link_code="CN-1111")

        self.other_family = User.objects.create_user(
            username="f2", email="f2@test.local", password="password123", role=User.Role.FAMILY
        )
        self.linked_family = User.objects.create_user(
            username="f1", email="f1@test.local", password="password123", role=User.Role.FAMILY
        )
        FamilyLink.objects.create(elder=self.elder, family_member=self.linked_family)

        self.verified_helper = User.objects.create_user(
            username="h1", email="h1@test.local", password="password123", role=User.Role.HELPER, area="Indiranagar"
        )
        self.verified_profile = HelperProfile.objects.create(
            user=self.verified_helper,
            services="GROCERIES",
            verification_status=HelperProfile.VerificationStatus.VERIFIED,
        )
        self.pending_helper = User.objects.create_user(
            username="h2", email="h2@test.local", password="password123", role=User.Role.HELPER, area="Indiranagar"
        )
        HelperProfile.objects.create(
            user=self.pending_helper,
            services="GROCERIES",
            verification_status=HelperProfile.VerificationStatus.PENDING,
        )

    def test_root_redirects_to_login_when_anonymous(self):
        res = self.client.get(reverse("core:home"))
        self.assertRedirects(res, reverse("accounts:login"))

    def test_register_page_loads_and_creates_all_roles(self):
        page = self.client.get(reverse("accounts:register"))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Register as an Elder")

        for role, email in [
            (User.Role.ELDER, "newelder@test.local"),
            (User.Role.HELPER, "newhelper@test.local"),
            (User.Role.FAMILY, "newfamily@test.local"),
        ]:
            self.client.logout()
            res = self.client.post(
                reverse("accounts:register"),
                {
                    "role": role,
                    "full_name": f"Test {role.title()}",
                    "email": email,
                    "password": "password123",
                    "area": "Indiranagar",
                },
            )
            self.assertRedirects(res, reverse("core:dashboard"))
            self.assertTrue(User.objects.filter(email=email, role=role).exists())

    def test_request_help_lists_only_verified_helpers(self):
        self.client.force_login(self.elder)
        res = self.client.get(reverse("assistance:request_help"))
        self.assertEqual(res.status_code, 200)
        helper_ids = [hp.user_id for hp in res.context["verified_helpers"]]
        self.assertIn(self.verified_helper.pk, helper_ids)
        self.assertNotIn(self.pending_helper.pk, helper_ids)

    def test_voice_note_access_is_restricted(self):
        sr = ServiceRequest.objects.create(
            elder=self.elder,
            category=ServiceRequest.Category.GROCERIES,
            area="Indiranagar",
            details="Buy milk",
            voice_note=SimpleUploadedFile("note.webm", b"WEBM test bytes"),
            created_via=ServiceRequest.CreatedVia.VOICE,
        )
        booking = Booking.objects.create(
            service_request=sr, elder=self.elder, helper=self.verified_helper
        )
        # Unlinked family gets 404
        self.client.force_login(self.other_family)
        self.assertEqual(self.client.get(reverse("assistance:download_voice_note", args=[booking.pk])).status_code, 404)
        # Assigned helper gets 200
        self.client.force_login(self.verified_helper)
        self.assertEqual(self.client.get(reverse("assistance:download_voice_note", args=[booking.pk])).status_code, 200)

    def test_health_record_download_blocks_unlinked_family(self):
        rec = HealthRecord.objects.create(
            elder=self.elder,
            title="Test Lab Report",
            file=SimpleUploadedFile("report.pdf", b"%PDF-1.4 test"),
        )
        self.client.force_login(self.other_family)
        self.assertEqual(self.client.get(reverse("health:download_record", args=[rec.pk])).status_code, 404)
        self.client.force_login(self.linked_family)
        self.assertEqual(self.client.get(reverse("health:download_record", args=[rec.pk])).status_code, 200)

    def test_sos_trigger_creates_alert_and_notifies_family_and_nearby_helpers(self):
        self.client.force_login(self.elder)
        res = self.client.post(reverse("safety:trigger_sos"), {"lat": "12.9716", "lng": "77.6412"})
        self.assertEqual(res.status_code, 302)
        self.assertEqual(SOSAlert.objects.filter(elder=self.elder, status=SOSAlert.Status.ACTIVE).count(), 1)
        self.assertEqual(self.linked_family.notifications.count(), 1)
        self.assertEqual(self.verified_helper.notifications.count(), 1)
        self.assertEqual(self.pending_helper.notifications.count(), 0)
