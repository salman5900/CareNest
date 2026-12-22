from django.contrib import admin
from .models import Notification, SOSAlert

admin.site.register(SOSAlert)
admin.site.register(Notification)
