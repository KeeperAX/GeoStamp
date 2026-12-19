from django import forms


class PlaceVisitForm(forms.Form):                         # Проверяет формат кода, а сервис сверяет сам код
    secret_key = forms.RegexField(
        label="Код заведения",
        regex=r"\A[0-9]{8}\Z",                            # Проверяем код как строку, чтобы сохранить нули в начале
        error_messages={
            "required": "Введите код заведения.",
            "invalid": "Код должен состоять из восьми цифр.",
        },
        widget=forms.TextInput(attrs={
            "placeholder": "Введите 8 цифр",
            "inputmode": "numeric",
            "maxlength": "8",
            "pattern": "[0-9]{8}",
        }),
    )
class ReviewForm(forms.Form):                             # Проверяет оценку и текст, а право на отзыв проверяет сервис
    rating = forms.TypedChoiceField(
        label="Ваша оценка",
        choices=[(value, str(value)) for value in range(1, 6)],
        coerce=int,                                       # Форма получает строку из браузера, а сервису передаёт число
        widget=forms.RadioSelect,
        error_messages={
            "required": "Выберите оценку от 1 до 5.",
            "invalid_choice": "Выберите оценку от 1 до 5.",
        },
    )
    text = forms.CharField(
        label="Ваш отзыв",
        max_length=1000,
        required=False,                                   # Отзыв можно оставить без текста
        widget=forms.Textarea(attrs={
            "rows": 3,
            "placeholder": "Что вам понравилось в заведении?",
        }),
    )