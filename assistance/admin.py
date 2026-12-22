from django.contrib import admin
from .models import Booking, ServiceRequest

admin.site.register(ServiceRequest)
admin.site.register(Booking)
