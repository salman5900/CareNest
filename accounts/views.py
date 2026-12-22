"""Authentication, role registration, Family Link Code, and Admin helper verification."""

import os

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .decorators import role_required
from .models import ElderProfile, FamilyLink, HelperProfile, User

ALLOWED_PROOF_EXTS = {".pdf", ".jpg", ".jpeg", ".png"}


def login_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")

        user_obj = User.objects.filter(email__iexact=email).first()
        user = authenticate(request, username=user_obj.username, password=password) if user_obj else None

        if user is None:
            messages.error(request, "Invalid email or password. Please try again.")
        else:
            login(request, user)
            messages.success(request, f"Welcome back, {user.display_name}.")
            return redirect("core:dashboard")

    return render(request, "accounts/login.html")


def register_view(request):
    if request.user.is_authenticated:
        return redirect("core:dashboard")

    selected_role = request.GET.get("role", User.Role.ELDER).upper()
    if selected_role not in {User.Role.ELDER, User.Role.HELPER, User.Role.FAMILY}:
        selected_role = User.Role.ELDER

    if request.method == "POST":
        role = request.POST.get("role", User.Role.ELDER).upper()
        if role not in {User.Role.ELDER, User.Role.HELPER, User.Role.FAMILY}:
            messages.error(request, "Please choose Elder, Helper, or Family Member.")
            return redirect("accounts:register")

        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        phone = request.POST.get("phone", "").strip()
        area = request.POST.get("area", "").strip()
        password = request.POST.get("password", "")

        if not full_name or not email or len(password) < 6:
            messages.error(request, "Please provide your name, valid email, and a password (6+ characters).")
            return render(request, "accounts/register.html", {"selected_role": role})

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, "An account with that email already exists.")
            return render(request, "accounts/register.html", {"selected_role": role})

        parts = full_name.split(None, 1)
        username = email.split("@")[0]
        base_username = username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}{counter}"
            counter += 1

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=parts[0],
            last_name=parts[1] if len(parts) > 1 else "",
            role=role,
            phone=phone,
            area=area,
        )

        if role == User.Role.ELDER:
            ElderProfile.objects.create(user=user, address=area)
        elif role == User.Role.HELPER:
            services = request.POST.getlist("services")
            services_str = ",".join(services) if services else "GROCERIES,MEDICINE"
            id_proof = request.FILES.get("id_proof")
            if id_proof:
                ext = os.path.splitext(id_proof.name)[1].lower()
                if ext not in ALLOWED_PROOF_EXTS or id_proof.size > settings.MAX_UPLOAD_BYTES:
                    user.delete()
                    messages.error(request, "ID proof must be PDF, JPG, or PNG under 5 MB.")
                    return render(request, "accounts/register.html", {"selected_role": role})
            HelperProfile.objects.create(
                user=user,
                services=services_str,
                bio=request.POST.get("bio", "").strip(),
                id_proof=id_proof,
                verification_status=HelperProfile.VerificationStatus.PENDING,
            )

        login(request, user)
        messages.success(request, f"Account created! Welcome to CareNest, {user.display_name}.")
        return redirect("core:dashboard")

    return render(request, "accounts/register.html", {"selected_role": selected_role})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have signed out safely.")
    return redirect("accounts:login")


@role_required(User.Role.ELDER, User.Role.FAMILY)
def family_links_view(request):
    """Elders manage their Family Link Code & revoke links; Family Members link using a code."""
    user = request.user
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "link_elder" and user.is_family:
            code = request.POST.get("link_code", "").strip().upper()
            relationship = request.POST.get("relationship", "Family Member").strip() or "Family Member"
            elder_profile = ElderProfile.objects.select_related("user").filter(family_link_code=code).first()
            if not elder_profile:
                messages.error(request, f"No Elder found with Family Link Code '{code}'.")
            else:
                _, created = FamilyLink.objects.get_or_create(
                    elder=elder_profile.user,
                    family_member=user,
                    defaults={"relationship": relationship},
                )
                if created:
                    messages.success(request, f"Linked to {elder_profile.user.display_name}.")
                else:
                    messages.info(request, f"Already linked to {elder_profile.user.display_name}.")
            return redirect("accounts:family_links")

        if action == "revoke" and user.is_elder:
            link_id = request.POST.get("link_id")
            link = FamilyLink.objects.filter(pk=link_id, elder=user).first()
            if link:
                link.delete()
                messages.success(request, "Family link revoked.")
            return redirect("accounts:family_links")

        if action == "regenerate_code" and user.is_elder:
            profile, _ = ElderProfile.objects.get_or_create(user=user)
            new_code = profile.regenerate_code()
            messages.success(request, f"New Family Link Code generated: {new_code}")
            return redirect("accounts:family_links")

    context = {}
    if user.is_elder:
        profile, _ = ElderProfile.objects.get_or_create(user=user)
        context["elder_profile"] = profile
        context["links"] = FamilyLink.objects.select_related("family_member").filter(elder=user)
    else:
        context["links"] = FamilyLink.objects.select_related("elder", "elder__elder_profile").filter(family_member=user)
    return render(request, "accounts/family_links.html", context)


@role_required(User.Role.HELPER)
def helper_profile_view(request):
    profile, _ = HelperProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "toggle_availability":
            profile.is_available = not profile.is_available
            profile.save(update_fields=["is_available"])
            state = "Available Now" if profile.is_available else "Paused"
            messages.success(request, f"Availability updated to {state}.")
            return redirect(request.POST.get("next") or "accounts:helper_profile")

        full_name = request.POST.get("full_name", "").strip()
        if full_name:
            parts = full_name.split(None, 1)
            request.user.first_name = parts[0]
            request.user.last_name = parts[1] if len(parts) > 1 else ""

        request.user.area = request.POST.get("area", request.user.area).strip()
        request.user.phone = request.POST.get("phone", request.user.phone).strip()

        avatar = request.FILES.get("avatar")
        if avatar:
            ext = os.path.splitext(avatar.name)[1].lower()
            if ext not in {".jpg", ".jpeg", ".png", ".webp"} or avatar.size > settings.MAX_UPLOAD_BYTES:
                messages.error(request, "Profile photo must be JPG, PNG, or WebP under 5 MB.")
                return redirect("accounts:helper_profile")
            request.user.avatar = avatar

        request.user.save()

        services = request.POST.getlist("services")
        if services:
            profile.services = ",".join(services)
        profile.bio = request.POST.get("bio", profile.bio).strip()
        id_proof = request.FILES.get("id_proof")
        if id_proof:
            ext = os.path.splitext(id_proof.name)[1].lower()
            if ext not in ALLOWED_PROOF_EXTS or id_proof.size > settings.MAX_UPLOAD_BYTES:
                messages.error(request, "ID proof must be PDF, JPG, or PNG under 5 MB.")
                return redirect("accounts:helper_profile")
            profile.id_proof = id_proof
        profile.save()
        messages.success(request, "Profile updated successfully.")
        return redirect("accounts:helper_profile")

    return render(request, "accounts/helper_profile.html", {"profile": profile})


def user_avatar_view(request, user_id: int):
    """Serve a user's uploaded profile photo to authenticated users."""
    if not request.user.is_authenticated:
        raise Http404("Not authorized")
    target = get_object_or_404(User, pk=user_id)
    if not target.avatar:
        raise Http404("No avatar")
    return FileResponse(target.avatar.open("rb"))


@role_required(User.Role.ADMIN)
def verify_helpers_view(request):
    helpers = HelperProfile.objects.select_related("user").order_by("verification_status", "-submitted_at")
    return render(request, "accounts/verify_helpers.html", {"helpers": helpers})


@role_required(User.Role.ADMIN)
@require_POST
def update_helper_status_view(request, profile_id: int):
    profile = get_object_or_404(HelperProfile, pk=profile_id)
    new_status = request.POST.get("status", "").upper()
    if new_status in {HelperProfile.VerificationStatus.VERIFIED, HelperProfile.VerificationStatus.REJECTED}:
        profile.verification_status = new_status
        profile.save(update_fields=["verification_status"])
        messages.success(request, f"{profile.user.display_name} marked as {profile.get_verification_status_display()}.")
    return redirect(request.POST.get("next") or "accounts:verify_helpers")


@role_required(User.Role.ADMIN)
def users_list_view(request):
    users = User.objects.all().order_by("role", "first_name", "username")
    return render(request, "accounts/users_list.html", {"users": users})


@role_required(User.Role.ADMIN, User.Role.HELPER)
def download_id_proof_view(request, profile_id: int):
    profile = get_object_or_404(HelperProfile, pk=profile_id)
    if not request.user.is_admin_user and profile.user_id != request.user.pk:
        raise Http404("Not authorized")
    if not profile.id_proof:
        raise Http404("No ID proof uploaded")
    return FileResponse(profile.id_proof.open("rb"), filename=os.path.basename(profile.id_proof.name))
