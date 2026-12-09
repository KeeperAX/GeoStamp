
from django.shortcuts import render, redirect
from django.contrib.auth.hashers import make_password, check_password
from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from django.core import signing
from django.http import HttpResponse
from django.contrib import messages
from django.db import IntegrityError
from django.utils.crypto import get_random_string

from .models import User
from .register_forms import (
    UserRegisterForm,
    LoginForm,
    ChangeEmailForm,
    ChangePasswordForm
)
from .email_verification import (
    create_verification_token,
    read_verification_token
)

from places.places_forms import PlaceVisitForm, ReviewForm


# Формирование главной страницы с необходимыми формами
def render_home(request, **extra_context):
    context = {
        'avt': LoginForm(),
        'reg': UserRegisterForm(),
        'visit_form': PlaceVisitForm(),
        'review_form': ReviewForm(),
        'pending_email': request.session.get('pending_email'),
    }

    context.update(extra_context)

    return render(request, 'home.html', context)


# Подтверждение электронной почты после регистрации
def verify_email(request, token):
    try:
        data = read_verification_token(token)

    except signing.SignatureExpired:
        return HttpResponse('Срок действия ссылки истёк.')

    except signing.BadSignature:
        return HttpResponse('Недействительная ссылка.')

    user = User.objects.filter(
        id=data.get('user_id'),
        email=data.get('email'),
        password=data.get('password')
    ).first()

    if user is None:
        return HttpResponse('Недействительная ссылка.')

    if user.email_confirmed:
        return HttpResponse('Почта уже подтверждена.')

    if request.method == 'POST':
        user.email_confirmed = True
        user.save(update_fields=['email_confirmed'])

        request.session.cycle_key()
        request.session['user_id'] = user.id
        request.session['user_name'] = user.name
        request.session.pop('pending_email', None)

        return redirect('home')

    return render(
        request,
        'front/style/verify_email.html'
    )


# Авторизация
def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']

            user = User.objects.filter(email=email).first()

            if user and check_password(password, user.password):

                if not user.email_confirmed:
                    form.add_error(
                        None,
                        'Сначала подтвердите электронную почту.'
                    )

                else:
                    request.session.cycle_key()
                    request.session['user_id'] = user.id
                    request.session['user_name'] = user.name

                    return redirect('home')

            else:
                form.add_error(
                    None,
                    'Неверная почта или пароль'
                )

    else:
        form = LoginForm()

    return render_home(
        request,
        avt=form,
        login_modal_open=True
    )


# Регистрация
def register_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)

            # Хэширование пароля
            user.password = make_password(
                form.cleaned_data['password']
            )

            user.email_confirmed = False
            user.save()

            # Создание токена подтверждения
            token = create_verification_token(user)

            url = request.build_absolute_uri(
                reverse('verify_email', args=[token])
            )

            # Отправка письма
            send_mail(
                'Подтверждение почты GeoStamp',
                f'Перейдите по ссылке для подтверждения:\n{url}',
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False
            )

            if settings.DEBUG:
                print('Ссылка подтверждения:', url)

            request.session['pending_email'] = user.email

            return redirect('home')

    else:
        form = UserRegisterForm()

    return render_home(
        request,
        reg=form,
        register_modal_open=True
    )


# Выход из аккаунта
def logout_view(request):
    request.session.flush()
    return redirect('home')


# Настройки аккаунта
def account_view(request):
    user = User.objects.filter(
        id=request.session.get('user_id'),
        email_confirmed=True
    ).first()

    if user is None:
        return redirect('home')

    email_form = ChangeEmailForm(
        user=user,
        prefix='email'
    )

    password_form = ChangePasswordForm(
        user=user,
        prefix='password'
    )

    if request.method == 'POST':

        # Изменение почты
        if 'change_email' in request.POST:
            email_form = ChangeEmailForm(
                request.POST,
                user=user,
                prefix='email'
            )

            if email_form.is_valid():
                new_email = email_form.cleaned_data['new_email']

                token = signing.dumps(
                    {
                        'user_id': user.id,
                        'email': new_email,
                        'nonce': get_random_string(32)
                    },
                    salt='change-email'
                )

                url = request.build_absolute_uri(
                    reverse(
                        'confirm_email_change',
                        args=[token]
                    )
                )

                send_mail(
                    'Изменение почты GeoStamp',
                    f'Подтвердите новую почту:\n{url}',
                    settings.DEFAULT_FROM_EMAIL,
                    [new_email],
                    fail_silently=False
                )

                if settings.DEBUG:
                    print(
                        'Ссылка подтверждения новой почты:',
                        url
                    )

                request.session['email_change_token'] = token

                messages.success(
                    request,
                    'Подтвердите новую электронную почту'
                )

                return redirect('account')

        # Изменение пароля
        elif 'change_password' in request.POST:
            password_form = ChangePasswordForm(
                request.POST,
                user=user,
                prefix='password'
            )

            if password_form.is_valid():
                user.password = make_password(
                    password_form.cleaned_data['new_password']
                )

                user.save(update_fields=['password'])

                request.session.cycle_key()

                request.session.pop(
                    'email_change_token',
                    None
                )

                messages.success(
                    request,
                    'Пароль успешно изменён'
                )

                return redirect('account')

    return render(
        request,
        'front/account.html',
        {
            'user': user,
            'email_form': email_form,
            'password_form': password_form
        }
    )


# Подтверждение изменения почты
def confirm_email_change(request, token):

    if request.session.get('email_change_token') != token:
        return HttpResponse('Недействительная ссылка.')

    try:
        data = signing.loads(
            token,
            salt='change-email',
            max_age=86400
        )

    except signing.SignatureExpired:
        return HttpResponse('Срок действия ссылки истёк.')

    except signing.BadSignature:
        return HttpResponse('Недействительная ссылка.')

    user = User.objects.filter(
        id=request.session.get('user_id'),
        email_confirmed=True
    ).first()

    if user is None or user.id != data.get('user_id'):
        return HttpResponse('Необходимо войти в аккаунт.')

    if request.method == 'POST':
        new_email = data.get('email')

        if not new_email:
            return HttpResponse('Недействительная ссылка.')

        if User.objects.filter(
            email__iexact=new_email
        ).exclude(id=user.id).exists():
            return HttpResponse('Почта уже используется.')

        user.email = new_email

        try:
            user.save(update_fields=['email'])

        except IntegrityError:
            return HttpResponse('Почта уже используется.')

        request.session.pop('email_change_token', None)

        messages.success(
            request,
            'Почта успешно изменена'
        )

        return redirect('account')

    return render(
        request,
        'front/style/verify_email.html'
    )
