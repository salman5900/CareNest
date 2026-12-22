from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", views.logout_view, name="logout"),
    path("family-links/", views.family_links_view, name="family_links"),
    path("helper-profile/", views.helper_profile_view, name="helper_profile"),
    path("avatar/<int:user_id>/", views.user_avatar_view, name="user_avatar"),
    path("verify-helpers/", views.verify_helpers_view, name="verify_helpers"),
    path("verify-helpers/<int:profile_id>/status/", views.update_helper_status_view, name="update_helper_status"),
    path("verify-helpers/<int:profile_id>/id-proof/", views.download_id_proof_view, name="download_id_proof"),
    path("users/", views.users_list_view, name="users_list"),
]
