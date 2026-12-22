from django.urls import path
from . import views

app_name = "health"

urlpatterns = [
    path("medicines/", views.medicines_view, name="medicines"),
    path("medicines/<int:medicine_id>/log/", views.log_dose_view, name="log_dose"),
    path("appointments/", views.appointments_view, name="appointments"),
    path("records/", views.records_view, name="records"),
    path("records/<int:record_id>/download/", views.download_record_view, name="download_record"),
]
