from django import forms
from django.contrib import admin
from django.contrib.auth.hashers import make_password

from .models import User


class AdminUserForm(forms.ModelForm):
    new_password = forms.CharField(
        label="Новый пароль", strip=False, min_length=8, max_length=30,
        required=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:
        model = User
        exclude = ("password",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password"].required = self.instance._state.adding

    def save(self, commit=True):
        if self.cleaned_data["new_password"]:
            self.instance.password = make_password(self.cleaned_data["new_password"])
        return super().save(commit=commit)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    form = AdminUserForm
    exclude = ("password",)
