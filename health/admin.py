from django.contrib import admin
from .models import Appointment, DoseLog, HealthRecord, Medicine

admin.site.register(Medicine)
admin.site.register(DoseLog)
admin.site.register(Appointment)
admin.site.register(HealthRecord)
