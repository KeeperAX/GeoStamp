from django.shortcuts import render, redirect
from .register_forms import UserRegisterForm, LoginForm
from .models import User

from django.shortcuts import render, redirect, get_object_or_404
from places.models import Visit
from django.contrib.auth.hashers import check_password, make_password

def login_view(request):                                                #Функция для обработки входа пользователя
    if request.method == 'POST':                                        #Проверяет, была ли отправлена форма (метод POST)
        form = LoginForm(request.POST)                                  #Создает экземпляр входа и заполняет его данными, пришедшими от пользователя
        if form.is_valid():                                             #Валидация формы
            email = form.cleaned_data['email']                          #проверяем форму и проверяем отчищенное значение
            password = form.cleaned_data['password']
            user = User.objects.filter(email=email).first()

            if user and check_password(password, user.password):
                request.session.cycle_key()
                request.session["user_id"] = user.id
                request.session["user_name"] = user.name
                return redirect("home")

            form.add_error(None, "Неверная почта или пароль")
    else:
        form = LoginForm()                                              # Создает пустую форму входа
    return render(request, 'home.html', {           #Для рендеринга
        'avt': form,
        'reg': UserRegisterForm(),
        'open_login_modal': True
    })


def register_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.password = make_password(form.cleaned_data["password"])
            user.save()
            request.session['user_id'] = user.id
            request.session['user_name'] = user.name
            return redirect('home')
    else:
        form = UserRegisterForm()
    return render(request, 'home.html', {
        'avt': LoginForm(),
        'reg': form,
        'open_register_modal': True
    })


def logout_view(request):   # Функцияе для выхода из аккаунта
    request.session.flush() # Полностью очищает данные текущей сессии
    return redirect('home') # Перенаправляет пользователя на главную страницу

