from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

from .forms import AdminChangeForm, AdminCreationForm

User = get_user_model()


@admin.register(User)
class TeamFinderUserAdmin(UserAdmin):
    form = AdminChangeForm
    add_form = AdminCreationForm
    list_display = ("email", "name", "surname", "is_active", "is_staff")
    ordering = ("email",)
    search_fields = ("email", "name", "surname")
    readonly_fields = ("last_login",)
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Профиль",
            {
                "fields": (
                    "name",
                    "surname",
                    "avatar",
                    "phone",
                    "github_url",
                    "about",
                )
            },
        ),
        (
            "Права доступа",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Последний вход", {"fields": ("last_login",)}),
    )
    add_fieldsets = (
        (
            None,
            {
                "fields": (
                    "email",
                    "name",
                    "surname",
                    "usable_password",
                    "password1",
                    "password2",
                )
            },
        ),
    )
