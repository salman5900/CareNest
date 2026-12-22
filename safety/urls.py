from django.urls import path
from . import views

app_name = "safety"

urlpatterns = [
    path("sos/", views.sos_list_view, name="sos_list"),
    path("sos/trigger/", views.trigger_sos_view, name="trigger_sos"),
    path("sos/<int:alert_id>/status/", views.update_sos_status_view, name="update_sos_status"),
    path("notifications/", views.notifications_view, name="notifications"),
    path("notifications/<int:notification_id>/read/", views.mark_notification_read_view, name="mark_notification_read"),
]
