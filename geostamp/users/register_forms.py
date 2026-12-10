from django import forms
from django.contrib.auth.hashers import check_password
from django.core.exceptions import ValidationError
from django.contrib.auth.password_validation import validate_password

from .models import User


class LoginForm(forms.Form):
    email = forms.EmailField(label="Почта")
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput,
        strip=False,
    )


class UserRegisterForm(forms.ModelForm):
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput,
        strip=False,
    )
    password_confirm = forms.CharField(
        label="Повторите пароль",
        widget=forms.PasswordInput,
        strip=False,
    )
    agreement = forms.BooleanField(
        label="Согласие на обработку персональных данных",
        required=True,
        error_messages={"required": "Необходимо дать согласие"},
    )

    class Meta:
        model = User
        fields = (
            "name",
            "email",
            "password",
            "password_confirm",
            "agreement",
        )
        labels = {
            "name": "Ник",
            "email": "Почта",
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            self.add_error("password_confirm", "Пароли не совпадают")

        return cleaned_data


class ChangeEmailForm(forms.Form):
    new_email = forms.EmailField(
        label="Новая почта",
        max_length=50,
    )
    current_password = forms.CharField(
        label="Текущий пароль",
        widget=forms.PasswordInput,
        strip=False,
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_new_email(self):
        email = self.cleaned_data["new_email"]

        if email.casefold() == self.user.email.casefold():
            raise forms.ValidationError("Введите новую почту")

        if (
            User.objects
            .filter(email__iexact=email)
            .exclude(pk=self.user.pk)
            .exists()
        ):
            raise forms.ValidationError("Данная почта уже используется")

        return email

    def clean_current_password(self):
        password = self.cleaned_data["current_password"]

        if not check_password(password, self.user.password):
            raise forms.ValidationError("Неверный текущий пароль")

        return password


class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(
        label="Текущий пароль",
        widget=forms.PasswordInput,
        strip=False,
    )
    new_password = forms.CharField(
        label="Новый пароль",
        widget=forms.PasswordInput,
        strip=False,
    )
    password_confirm = forms.CharField(
        label="Повторите новый пароль",
        widget=forms.PasswordInput,
        strip=False,
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_current_password(self):
        password = self.cleaned_data["current_password"]

        if not check_password(password, self.user.password):
            raise forms.ValidationError("Неверный текущий пароль")

        return password

    def clean_new_password(self):
        password = self.cleaned_data["new_password"]

        try:
            validate_password(password, user=self.user)
        except ValidationError as error:
            raise forms.ValidationError(error.messages)

        return password


    def clean_password(self):
        password = self.cleaned_data["password"]

        candidate = User(
            name=self.cleaned_data.get("name", ""),
            email=self.cleaned_data.get("email", ""),
        )

        try:
            validate_password(password, user=candidate)
        except ValidationError as error:
            raise forms.ValidationError(error.messages)

        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("new_password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            self.add_error("password_confirm", "Пароли не совпадают")

        return cleaned_data
