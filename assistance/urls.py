from django.urls import path
from . import views

app_name = "assistance"

urlpatterns = [
    path("request/", views.request_help_view, name="request_help"),
    path("book/", views.create_booking_view, name="create_booking"),
    path("bookings/", views.bookings_list_view, name="bookings_list"),
    path("bookings/<int:booking_id>/", views.booking_detail_view, name="booking_detail"),
    path("bookings/<int:booking_id>/voice-note/", views.download_voice_note_view, name="download_voice_note"),
    path("bookings/<int:booking_id>/status/", views.update_booking_status_view, name="update_booking_status"),
    path("visit-map/", views.live_tracking_view, name="live_tracking"),
]
