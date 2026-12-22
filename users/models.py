from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models

from constants import (
    ABOUT_MAX_LENGTH,
    EMAIL_MAX_LENGTH,
    PHONE_MAX_LENGTH,
    USER_NAME_MAX_LENGTH,
)
from service import normalize_phone
from team_finder.validators import validate_github_url

from .avatars import generate_avatar
from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(
        "Электронная почта", max_length=EMAIL_MAX_LENGTH, unique=True
    )
    name = models.CharField("Имя", max_length=USER_NAME_MAX_LENGTH)
    surname = models.CharField("Фамилия", max_length=USER_NAME_MAX_LENGTH)
    avatar = models.ImageField("Аватар", upload_to="avatars/")
    phone = models.CharField(
        "Телефон",
        max_length=PHONE_MAX_LENGTH,
        unique=True,
        null=True,
        error_messages={"unique": "Этот телефон уже используется."},
    )
    github_url = models.URLField(
        "Ссылка на GitHub", blank=True, validators=[validate_github_url]
    )
    about = models.TextField("О себе", max_length=ABOUT_MAX_LENGTH, blank=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Доступ к админ-панели", default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname"]

    class Meta:
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self):
        return f"{self.name} {self.surname} ({self.email})"

    def clean(self):
        super().clean()
        self.email = self.email.lower()
        self.phone = normalize_phone(self.phone)

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        self.phone = normalize_phone(self.phone)
        if not self.avatar:
            self.avatar = generate_avatar(self.name)
        super().save(*args, **kwargs)
