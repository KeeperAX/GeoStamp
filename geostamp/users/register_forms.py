from django import forms
from .models import User

class LoginForm(forms.Form):                                                  # Проверяет поля входа, а пароль сверяется в login_view
    email = forms.EmailField(label="Почта")
    password = forms.CharField(widget=forms.PasswordInput, label = "Пароль")
    widget = forms.PasswordInput,
    class Meta:                                                               # Django не использует Meta для настройки обычной формы
        model = User
        fields = ('email', 'password')
        labels = {
            'email': 'Почта',
            'password': 'Пароль',
        }


class UserRegisterForm(forms.ModelForm):                                      # Проверяет данные перед созданием аккаунта
    agreement = forms.BooleanField(
        label='Согласие на обработку персональных данных',
        required=True,
        error_messages={'required': 'Необходимо дать согласие'}
    )
    password = forms.CharField(
        label="Пароль",
        min_length=8,                                                         # Длина проверяется после обрезки крайних пробелов
        widget=forms.PasswordInput,
        error_messages={"min_length": "Пароль должен содержать не менее 8 символов.",},
    )
    confirm_password = forms.CharField(
        label="Повторите пароль",
        widget=forms.PasswordInput,
    )

    def clean(self):                                                          # Сверяет пароль с его повтором после проверки полей
        data = super().clean()
        password = data.get("password")
        confirmation = data.get("confirm_password")

        if password is not None and confirmation is not None:                 # Сравниваем только поля, которые прошли свою проверку
            if password != confirmation:
                self.add_error("confirm_password", "Пароли не совпадают.")

        return data

    class Meta:                                                               # Определяет поля и подписи формы на основе модели User
        model = User
        fields = ("name", "email", "password", "confirm_password", "agreement")
        labels = {
            'name': 'Ник',
            'email': 'Почта',
            'password': 'Пароль',
        }

