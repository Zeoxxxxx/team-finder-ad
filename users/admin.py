from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import User


class AdminCreationForm(AdminUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "name", "surname")


class AdminChangeForm(UserChangeForm):
    phone = forms.CharField(label="Телефон", required=False, max_length=12)

    class Meta:
        model = User
        fields = "__all__"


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
