from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import AdminLoginForm, SignUpForm
from .models import User

admin.site.login_form = AdminLoginForm


@admin.register(User)
class ReaderAdmin(UserAdmin):
    add_form = SignUpForm
    add_fieldsets = [(None, {"classes": ["wide"], "fields": ["username", "password1", "password2"]})]
    # Django's own lists mention email, which our readers don't have.
    fieldsets = [
        (None, {"fields": ["username", "password"]}),
        ("Reading", {"fields": ["timezone", "daily_goal", "share_library"]}),
        ("Permissions", {"fields": ["is_active", "is_staff", "is_superuser", "groups", "user_permissions"]}),
        ("Dates", {"fields": ["last_login", "date_joined"]}),
    ]
    list_display = ["username", "is_staff", "is_demo", "date_joined"]
    list_filter = ["is_demo", "is_staff"]
    search_fields = ["username"]
