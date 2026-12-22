"""Server-side role authorization decorators."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """Allow only authenticated users whose role is listed (Admins pass if included)."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            user = request.user
            if user.is_superuser and "ADMIN" in allowed_roles:
                return view_func(request, *args, **kwargs)
            if user.role not in allowed_roles:
                messages.error(request, "You do not have permission to open that page.")
                return redirect("core:dashboard")
            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator
