from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm
from django.contrib.auth.password_validation import validate_password

from constants import EMAIL_MAX_LENGTH, PHONE_MAX_LENGTH

User = get_user_model()


class RegistrationForm(forms.ModelForm):
    password = forms.CharField(
        label="Пароль", widget=forms.PasswordInput, strip=False
    )

    class Meta:
        model = User
        fields = ("name", "surname", "email", "password")

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password, self.instance)
        return password

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    email = forms.EmailField(
        label="Электронная почта", max_length=EMAIL_MAX_LENGTH
    )
    password = forms.CharField(
        label="Пароль", widget=forms.PasswordInput, strip=False
    )

    def clean(self):
        data = super().clean()
        if "email" in data and "password" in data:
            self.user = authenticate(
                email=data["email"].lower(), password=data["password"]
            )
            if self.user is None:
                raise forms.ValidationError("Неверный имейл или пароль")
        return data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("name", "surname", "avatar", "about", "phone", "github_url")
        widgets = {
            "avatar": forms.FileInput(attrs={"accept": "image/*"}),
            "about": forms.Textarea(attrs={"rows": 4}),
        }


class AdminCreationForm(AdminUserCreationForm):
    class Meta:
        model = User
        fields = ("email", "name", "surname")


class AdminChangeForm(UserChangeForm):
    phone = forms.CharField(
        label="Телефон", required=False, max_length=PHONE_MAX_LENGTH
    )

    class Meta:
        model = User
        fields = "__all__"
