from .register_forms import UserRegisterForm, LoginForm
from .models import User
from django.shortcuts import render, redirect
from django.contrib.auth.hashers import check_password, make_password
from django.views.decorators.http import require_POST

def login_view(request):                                        # Выполняет вход по почте и паролю
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = User.objects.filter(email=email).first()

            if user and check_password(password, user.password):
                request.session.cycle_key()                     # Старый ключ не должен давать доступ к сессии после входа
                request.session["user_id"] = user.id
                request.session["user_name"] = user.name
                return redirect("home")

            form.add_error(None, "Неверная почта или пароль")   # Не подсказываем, какой из двух реквизитов неверен
    else:
        form = LoginForm()
    return render(request, 'home.html', {                       # Снова открываем форму входа, чтобы показать ошибки
        'avt': form,
        'reg': UserRegisterForm(),
        'open_login_modal': True
    })


def register_view(request):                                     # Регистрирует пользователя и сразу выполняет вход
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)                      # Откладываем запись в базу, чтобы сначала хэшировать пароль
            user.password = make_password(form.cleaned_data["password"])
            user.save()
            request.session.cycle_key()                         # Обновляем ключ перед автоматическим входом после регистрации
            request.session['user_id'] = user.id
            request.session['user_name'] = user.name
            return redirect('home')
    else:
        form = UserRegisterForm()
    return render(request, 'home.html', {                       # Снова открываем форму регистрации, чтобы показать ошибки
        'avt': LoginForm(),
        'reg': form,
        'open_register_modal': True
    })


@require_POST
def logout_view(request):                                       # Выводит пользователя из аккаунта
    request.session.flush()                                     # Удаляем и данные сессии, и её старый ключ
    return redirect('home')
