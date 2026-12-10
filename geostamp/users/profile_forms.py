from django import forms
from django.contrib.auth.hashers import check_password, make_password

from .models import User

class ChangeEmailForm(forms.Form):
    email = forms.EmailField(label="Новая почта", max_length=50)
    current_password = forms.CharField(
        label="Текущий пароль",
        widget=forms.PasswordInput,
        strip=False,
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_email(self):
        email = self.cleaned_data["email"]

        if email == self.user.email:
            raise forms.ValidationError("Этот адрес уже указан в профиле.")
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("Этот адрес уже используется.")

        return email

    def clean_current_password(self):
        password = self.cleaned_data["current_password"]
        if not check_password(password, self.user.password):
            raise forms.ValidationError("Текущий пароль введён неверно.")
        return password

class ProfileForm(forms.Form):
    old_password = forms.CharField(
        label="Старый пароль", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    new_password = forms.CharField(
        label="Новый пароль", min_length=8, max_length=30, strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    confirm_password = forms.CharField(
        label="Повторите новый пароль", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_old_password(self):
        old_password = self.cleaned_data["old_password"]
        if not check_password(old_password, self.user.password):
            raise forms.ValidationError("Старый пароль введён неверно.")
        return old_password

    def clean(self):
        data = super().clean()
        new = data.get("new_password")
        confirmation = data.get("confirm_password")
        if new and confirmation and new != confirmation:
            self.add_error("confirm_password", "Новые пароли не совпадают.")
        return data

    def save(self):
        # If another request changed the password first, the old check is stale.
        updated = type(self.user).objects.filter(
            pk=self.user.pk, password=self.user.password,
        ).update(password=make_password(self.cleaned_data["new_password"]))
        if not updated:
            self.add_error(None, "Пароль уже изменился. Введите текущий пароль ещё раз.")
        return bool(updated)

class AvatarUploadForm(forms.Form):
    avatar = forms.ImageField(
        label="Фото профиля", required=True,
        widget=forms.ClearableFileInput(
            attrs={"accept": "image/jpeg,image/png,image/webp"}
        ),
    )

    def clean_avatar(self):
        avatar = self.cleaned_data["avatar"]

        if avatar.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Размер изображения не должен превышать 5 МБ.")

        if avatar.image.format not in {"JPEG", "PNG", "WEBP"}:
            raise forms.ValidationError("Допустимы только JPG, PNG и WEBP.")

        return avatar