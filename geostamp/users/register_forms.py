from django import forms
from .models import User
from django.contrib.auth.hashers import check_password

class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(
        widget=forms.PasswordInput,
        strip=False
    )

    class Meta:
        model = User
        fields = ('email', 'password')
        labels = {
            'email': 'Почта',
            'password': 'Пароль',
        }


class UserRegisterForm(forms.ModelForm):                                    #Создает форму регистрации, напрямую связанную с моделью БД
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput,
        strip=False
    )

    password_confirm = forms.CharField(
        label='Повторите пароль',
        widget=forms.PasswordInput,
        strip=False
    )

    agreement = forms.BooleanField(                                         #Поле чек бокса
        label='Согласие на обработку персональных данных',
        required=True,                                                      #Делаем это поле обязательным
        error_messages={'required': 'Необходимо дать согласие'}
    )
    class Meta:
        model = User
        fields = (
            'name',
            'email',
            'password',
            'password_confirm',
            'agreement'
        )
        labels = {
            'name': 'Ник',
            'email': 'Почта',
        }

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')

        if password and password_confirm:
            if password != password_confirm:
                self.add_error(
                    'password_confirm',
                    'Пароли не совпадают'
                )

        return cleaned_data

    class ChangeEmailForm(forms.Form):
        new_email = forms.EmailField(
            label='Новая почта',
            max_length=50
        )

        current_password = forms.CharField(
            label='Текущий пароль',
            widget=forms.PasswordInput,
            strip=False
        )

        def __init__(self, *args, user, **kwargs):
            super().__init__(*args, **kwargs)
            self.user = user

        def clean_new_email(self):
            email = self.cleaned_data['new_email']

            if email.lower() == self.user.email.lower():
                raise forms.ValidationError(
                    'Введите новую почту'
                )

            if User.objects.filter(email__iexact=email).exists():
                raise forms.ValidationError(
                    'Данная почта уже используется'
                )

            return email

        def clean_current_password(self):
            password = self.cleaned_data['current_password']

            if not check_password(password, self.user.password):
                raise forms.ValidationError(
                    'Неверный текущий пароль'
                )

            return password


class ChangeEmailForm(forms.Form):
    new_email = forms.EmailField(
        label='Новая почта',
        max_length=50
    )

    current_password = forms.CharField(
        label='Текущий пароль',
        widget=forms.PasswordInput,
        strip=False
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_new_email(self):
        email = self.cleaned_data['new_email']

        if email.lower() == self.user.email.lower():
            raise forms.ValidationError(
                'Введите новую почту'
            )

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'Данная почта уже используется'
            )

        return email

    def clean_current_password(self):
        password = self.cleaned_data['current_password']

        if not check_password(password, self.user.password):
            raise forms.ValidationError(
                'Неверный текущий пароль'
            )

        return password


class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(
        label='Текущий пароль',
        widget=forms.PasswordInput,
        strip=False
    )

    new_password = forms.CharField(
        label='Новый пароль',
        widget=forms.PasswordInput,
        strip=False
    )

    password_confirm = forms.CharField(
        label='Повторите новый пароль',
        widget=forms.PasswordInput,
        strip=False
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_current_password(self):
        password = self.cleaned_data['current_password']

        if not check_password(password, self.user.password):
            raise forms.ValidationError(
                'Неверный текущий пароль'
            )

        return password

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get('new_password')
        password_confirm = cleaned_data.get(
            'password_confirm'
        )

        if password and password_confirm:
            if password != password_confirm:
                self.add_error(
                    'password_confirm',
                    'Пароли не совпадают'
                )

        return cleaned_data