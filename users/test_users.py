from io import BytesIO

import pytest
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from pytest_django.asserts import assertContains, assertRedirects

from service import normalize_phone

User = get_user_model()

pytestmark = pytest.mark.django_db


def test_registration_and_avatar(client, registration_data):
    response = client.post("/users/register/", registration_data)
    assertRedirects(response, "/projects/list/")
    user = User.objects.get()
    assert client.session["_auth_user_id"] == str(user.pk)
    assert user.check_password(registration_data["password"])
    assert user.phone is None
    with Image.open(user.avatar) as avatar:
        assert avatar.format == "PNG"
        assert len(avatar.getcolors(maxcolors=65536)) > 1


def test_duplicate_email(client, user, registration_data):
    registration_data["email"] = user.email.upper()
    response = client.post("/users/register/", registration_data)
    assert "email" in response.context["form"].errors
    assert User.objects.count() == 1


def test_login_logout_and_inactive_user(client, user, registration_data):
    data = {"email": user.email, "password": "wrong"}
    error = "Неверный имейл или пароль"
    assertContains(client.post("/users/login/", data), error)
    data["password"] = registration_data["password"]
    assertRedirects(client.post("/users/login/", data), "/projects/list/")
    assertRedirects(client.get("/users/logout/"), "/projects/list/")
    assert "_auth_user_id" not in client.session
    user.is_active = False
    user.save()
    assertContains(client.post("/users/login/", data), error)


def test_profile_is_prefilled(user_client, user):
    form = user_client.get("/users/edit-profile/").context["form"]
    assert not form.is_bound
    assert form["name"].value() == user.name
    assert form["surname"].value() == user.surname


def test_profile_and_avatar_upload(user_client, user):
    image = BytesIO()
    Image.new("RGB", (50, 50)).save(image, "PNG")
    data = {
        "name": "Алёна",
        "surname": "Петрова",
        "phone": "89123456789",
        "github_url": "https://github.com/django",
        "about": "Описание",
        "avatar": SimpleUploadedFile(
            "test.png", image.getvalue(), "image/png"
        ),
    }
    path = "/users/edit-profile/"
    assertRedirects(user_client.post(path, data), f"/users/{user.pk}/")
    user.refresh_from_db()
    assert user.name == "Алёна"
    assert user.phone == "+79123456789"
    assert user.avatar.name.endswith("test.png")
    del data["avatar"]
    assertRedirects(user_client.post(path, data), f"/users/{user.pk}/")


@pytest.mark.parametrize("phone", ["+79123456789", "89123456789"])
def test_duplicate_phone(user_client, other_user, phone):
    other_user.phone = "89123456789"
    other_user.save()
    data = {"name": "Анна", "surname": "Смирнова", "phone": phone}
    response = user_client.post("/users/edit-profile/", data)
    assert "phone" in response.context["form"].errors


@pytest.mark.parametrize("phone", ["123", "7 9123456789", ""])
def test_invalid_phone(user_client, phone):
    data = {"name": "Анна", "surname": "Смирнова", "phone": phone}
    response = user_client.post("/users/edit-profile/", data)
    assert "phone" in response.context["form"].errors


def test_normalize_phone_rejects_letters():
    with pytest.raises(ValidationError):
        normalize_phone("+79123abc123")


def test_invalid_github_profile(user_client, user):
    data = {
        "name": user.name,
        "surname": user.surname,
        "phone": "89000000000",
        "github_url": "https://github.com.example.org/",
    }
    response = user_client.post("/users/edit-profile/", data)
    assert "github_url" in response.context["form"].errors
    user.refresh_from_db()
    assert user.phone is None


def test_password_change_keeps_session(user_client, user, registration_data):
    path = "/users/change-password/"
    data = {
        "old_password": "wrong",
        "new_password1": "StrongPass123",
        "new_password2": "StrongPass123",
    }
    response = user_client.post(path, data)
    assert "old_password" in response.context["form"].errors
    data["old_password"] = registration_data["password"]
    assertRedirects(user_client.post(path, data), f"/users/{user.pk}/")
    user.refresh_from_db()
    assert user.check_password(data["new_password1"])
    assert user_client.session["_auth_user_id"] == str(user.pk)


def test_public_profiles_sorted_and_paginated(client):
    users = [
        User.objects.create_user(
            email=f"u{index}@example.com", name="Имя", surname=str(index)
        )
        for index in range(13)
    ]
    first = client.get("/users/list/").context["page_obj"]
    second = client.get("/users/list/?page=2").context["page_obj"]
    assert list(first) == users[:12]
    assert list(second) == users[12:]
    assert client.get(f"/users/{users[0].pk}/").context["user"] == users[0]


@pytest.mark.parametrize(
    "path", ["/users/edit-profile/", "/users/change-password/"]
)
def test_guest_redirect(client, path):
    assertRedirects(client.get(path), f"/users/login/?next={path}")


def test_admin_can_create_and_block_user(admin_client):
    path = "/admin/users/user/"
    data = {
        "email": "test@example.com",
        "name": "Иван",
        "surname": "Петров",
        "usable_password": "true",
        "password1": "Strong123!",
        "password2": "Strong123!",
    }
    assert admin_client.post(path + "add/", data).status_code == 302
    user = User.objects.get(email=data["email"])
    assert user.check_password(data["password1"])
    password_url = f"{path}{user.pk}/password/"
    assert admin_client.get(password_url).status_code == 200
    response = admin_client.post(f"{path}{user.pk}/change/", data)
    assert response.status_code == 302
    user.refresh_from_db()
    assert not user.is_active
