from django import forms
from django.contrib import admin
from django.contrib.auth.hashers import make_password
from .models import User


class AdminUserForm(forms.ModelForm):                     # Форма создания и редактирования пользователя
    new_password = forms.CharField(                       # Поле для нового пароля, не для хэша
        label="Новый пароль", min_length=8, max_length=30,
        required=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:                                           # Связывает форму с моделью User
        model = User
        exclude = ("password",)                           # Не показывает сохранённый хэш в форме

    def __init__(self, *args, **kwargs):                  # Требует пароль только при создании пользователя
        super().__init__(*args, **kwargs)
        self.fields["new_password"].required = self.instance._state.adding  # Проверяем, новый ли объект, а не заполнено ли поле пароля

    def save(self, commit=True):                          # Оставляет старый пароль, если новый не введён
        if self.cleaned_data["new_password"]:
            self.instance.password = make_password(self.cleaned_data["new_password"])  # Записывает хэш вместо исходного пароля
        return super().save(commit=commit)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):                        # Подключает форму пользователя к админке
    form = AdminUserForm
    exclude = ("password",)                               # Не показывает сохранённый хэш в форме
