from django import forms
from .models import User

class LoginForm(forms.Form):                                                #Форма входа (Не привязана к сохранению в БД из-за Form)
    email = forms.EmailField(label="Почта")                                              #Поле ввода почты (автоматическая форма)
    password = forms.CharField(widget=forms.PasswordInput, label = "Пароль")                  #Поле ввода пароля (автоматическая форма)
    widget = forms.PasswordInput,
    class Meta:                                                             #Вложенный класс метаданных (для обычной forms.Form он не работает Meta используется только в ModelForm)
        model = User                                                        #Указатель модели (игнорируют Forms.Form)
        fields = ('email', 'password')                                      #Список полей модели (также игнорируется в forms.Form)
        labels = {                                                          #Словарь полей
            'email': 'Почта',
            'password': 'Пароль',
        }


class UserRegisterForm(forms.ModelForm):                                    #Создает форму регистрации, напрямую связанную с моделью БД
    agreement = forms.BooleanField(                                         #Поле чек бокса
        label='Согласие на обработку персональных данных',
        required=True,                                                      #Делаем это поле обязательным
        error_messages={'required': 'Необходимо дать согласие'}
    )
    password = forms.CharField(
        label="Пароль",
        min_length=8,
        widget=forms.PasswordInput,
        error_messages={"min_length": "Пароль должен содержать не менее 8 символов.",},
    )
    confirm_password = forms.CharField(
        label="Повторите пароль",
        widget=forms.PasswordInput,
    )

    def clean(self):
        data = super().clean()
        password = data.get("password")
        confirmation = data.get("confirm_password")

        if password is not None and confirmation is not None:
            if password != confirmation:
                self.add_error("confirm_password", "Пароли не совпадают.")

        return data

    class Meta:
        model = User
        fields = ("name", "email", "password", "confirm_password", "agreement")
        labels = {
            'name': 'Ник',
            'email': 'Почта',
            'password': 'Пароль',
        }

