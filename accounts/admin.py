from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import ElderProfile, FamilyLink, HelperProfile, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "area", "is_staff")
    list_filter = ("role", "is_staff")
    fieldsets = BaseUserAdmin.fieldsets + (("CareNest Role", {"fields": ("role", "phone", "area")}),)


admin.site.register(ElderProfile)
admin.site.register(HelperProfile)
admin.site.register(FamilyLink)
