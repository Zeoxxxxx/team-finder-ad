import pytest


@pytest.fixture(autouse=True)
def temporary_media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path


@pytest.fixture
def registration_data():
    return {
        "email": "anna@example.com",
        "name": "Анна",
        "surname": "Смирнова",
        "password": "Secret123!",
    }


@pytest.fixture
def user(db, django_user_model, registration_data):
    return django_user_model.objects.create_user(**registration_data)


@pytest.fixture
def other_user(db, django_user_model):
    return django_user_model.objects.create_user(
        email="stas@example.com", name="Стас", surname="Басов"
    )


@pytest.fixture
def user_client(client, user):
    client.force_login(user)
    return client


@pytest.fixture
def admin_user(db, django_user_model):
    """менеджер TeamFinder требует имя и фамилию администратора"""
    return django_user_model.objects.create_superuser(
        email="admin@example.com",
        name="Алексей",
        surname="Иванов",
        password="Admin123",
    )
