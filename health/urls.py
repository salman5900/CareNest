from django.urls import path
from . import views

app_name = "health"

urlpatterns = [
    path("medicines/", views.medicines_view, name="medicines"),
    path("medicines/<int:medicine_id>/log/", views.log_dose_view, name="log_dose"),
    path("medicines/<int:medicine_id>/delete/", views.delete_medicine_view, name="delete_medicine"),
    path("appointments/", views.appointments_view, name="appointments"),
    path("appointments/<int:appointment_id>/delete/", views.delete_appointment_view, name="delete_appointment"),
    path("records/", views.records_view, name="records"),
    path("records/<int:record_id>/download/", views.download_record_view, name="download_record"),
    path("records/<int:record_id>/delete/", views.delete_record_view, name="delete_record"),
]
