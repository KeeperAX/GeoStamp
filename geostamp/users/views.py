from django.shortcuts import render, redirect
from django.contrib.auth.hashers import make_password, check_password
from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from django.core import signing
from django.http import HttpResponse
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.utils.crypto import get_random_string

from .models import User, PendingEmailChange
from .register_forms import (
    UserRegisterForm,
    LoginForm,
    ChangeEmailForm,
    ChangePasswordForm,
)
from .email_verification import (
    create_verification_token,
    read_verification_token,
)

from places.places_forms import PlaceVisitForm, ReviewForm


def render_home(request, **extra_context):
    context = {
        "avt": LoginForm(),
        "reg": UserRegisterForm(),
        "visit_form": PlaceVisitForm(),
        "review_form": ReviewForm(),
        "pending_email": request.session.get("pending_email"),
    }
    context.update(extra_context)
    return render(request, "home.html", context)


def verify_email(request, token):
    try:
        data = read_verification_token(token)
    except signing.SignatureExpired:
        return HttpResponse("Срок действия ссылки истёк.")
    except signing.BadSignature:
        return HttpResponse("Недействительная ссылка.")

    user = User.objects.filter(
        id=data.get("user_id"),
        email=data.get("email"),
    ).first()

    if user is None:
        return HttpResponse("Недействительная ссылка.")

    if user.email_confirmed:
        return HttpResponse("Почта уже подтверждена.")

    if request.method == "POST":
        user.email_confirmed = True
        user.save(update_fields=["email_confirmed"])

        request.session.cycle_key()
        request.session["user_id"] = user.id
        request.session["user_name"] = user.name
        request.session.pop("pending_email", None)
        messages.success(
            request,
            "Электронная почта успешно подтверждена!"
        )
        return redirect("home")

    return render(request, "front/style/verify_email.html")


def login_view(request):
    if request.method == "POST":
        form = LoginForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]
            user = User.objects.filter(email=email).first()

            if user and check_password(password, user.password):
                if not user.email_confirmed:
                    form.add_error(
                        None,
                        "Сначала подтвердите электронную почту.",
                    )
                else:
                    request.session.cycle_key()
                    request.session["user_id"] = user.id
                    request.session["user_name"] = user.name
                    return redirect("home")
            else:
                form.add_error(None, "Неверная почта или пароль")
    else:
        form = LoginForm()

    return render_home(
        request,
        avt=form,
        login_modal_open=True,
    )


def register_view(request):
    if request.method == "POST":
        form = UserRegisterForm(request.POST)

        if form.is_valid():
            user = form.save(commit=False)
            user.password = make_password(form.cleaned_data["password"])
            user.email_confirmed = False
            user.save()

            token = create_verification_token(user)
            url = request.build_absolute_uri(
                reverse("verify_email", args=[token])
            )

            send_mail(
                "Подтверждение почты GeoStamp",
                f"Перейдите по ссылке для подтверждения:\n{url}",
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
                fail_silently=False,
            )

            if settings.DEBUG:
                print("Ссылка подтверждения:", url, flush=True)

            request.session["pending_email"] = user.email

            messages.success(
                request,
                "Регистрация прошла успешно! "
                "Для входа в аккаунт подтвердите электронную почту."
            )

            return redirect("home")
    else:
        form = UserRegisterForm()

    return render_home(
        request,
        reg=form,
        register_modal_open=True,
    )


def logout_view(request):
    request.session.flush()
    return redirect("home")



def account_view(request):
    user = User.objects.filter(
        id=request.session.get("user_id"),
        email_confirmed=True,
    ).first()

    if user is None:
        return redirect("home")

    email_form = ChangeEmailForm(user=user, prefix="email")
    password_form = ChangePasswordForm(user=user, prefix="password")

    if request.method == "POST":

        # Изменение электронной почты
        if "change_email" in request.POST:
            email_form = ChangeEmailForm(
                request.POST,
                user=user,
                prefix="email",
            )

            if email_form.is_valid():
                new_email = email_form.cleaned_data["new_email"]

                # Создаём уникальный одноразовый идентификатор
                nonce = get_random_string(32)

                # Сохраняем запрос в базе.
                # Если запрос уже существует, обновляем его.
                PendingEmailChange.objects.update_or_create(
                    user=user,
                    defaults={
                        "email": new_email,
                        "nonce": nonce,
                    },
                )

                # Создаём подписанный токен
                token = signing.dumps(
                    {
                        "user_id": user.id,
                        "email": new_email,
                        "nonce": nonce,
                    },
                    salt="change-email",
                )

                url = request.build_absolute_uri(
                    reverse("confirm_email_change", args=[token])
                )

                send_mail(
                    "Изменение почты GeoStamp",
                    f"Подтвердите новую почту:\n{url}",
                    settings.DEFAULT_FROM_EMAIL,
                    [new_email],
                    fail_silently=False,
                )

                if settings.DEBUG:
                    print(
                        "Ссылка подтверждения новой почты:",
                        url,
                        flush=True,
                    )

                messages.success(
                    request,
                    "На новую почту отправлена ссылка подтверждения.",
                )

                return redirect("account")

        # Изменение пароля
        elif "change_password" in request.POST:
            password_form = ChangePasswordForm(
                request.POST,
                user=user,
                prefix="password",
            )

            if password_form.is_valid():
                user.password = make_password(
                    password_form.cleaned_data["new_password"]
                )

                user.save(update_fields=["password"])

                request.session.cycle_key()

                messages.success(
                    request,
                    "Пароль успешно изменён",
                )

                return redirect("account")

    return render(
        request,
        "front/account.html",
        {
            "user": user,
            "email_form": email_form,
            "password_form": password_form,
        },
    )




def confirm_email_change(request, token):
    # Проверяем подпись и срок действия токена
    try:
        data = signing.loads(
            token,
            salt="change-email",
            max_age=86400,
        )
    except signing.SignatureExpired:
        return HttpResponse("Срок действия ссылки истёк.")
    except signing.BadSignature:
        return HttpResponse("Недействительная ссылка.")

    user_id = data.get("user_id")
    new_email = data.get("email")
    nonce = data.get("nonce")

    if not user_id or not new_email or not nonce:
        return HttpResponse("Недействительная ссылка.")

    # Проверяем, существует ли актуальный запрос
    pending_exists = PendingEmailChange.objects.filter(
        user_id=user_id,
        email=new_email,
        nonce=nonce,
    ).exists()

    if not pending_exists:
        return HttpResponse(
            "Запрос на изменение почты не найден или уже использован."
        )

    # Пользователь подтверждает изменение
    if request.method == "POST":

        try:
            with transaction.atomic():

                # Блокируем запрос на время выполнения операции
                pending = (
                    PendingEmailChange.objects
                    .select_for_update()
                    .get(
                        user_id=user_id,
                        email=new_email,
                        nonce=nonce,
                    )
                )

                user = User.objects.select_for_update().get(
                    pk=user_id,
                    email_confirmed=True,
                )

                # Проверяем, не занята ли новая почта
                if (
                    User.objects
                    .filter(email__iexact=new_email)
                    .exclude(pk=user.pk)
                    .exists()
                ):
                    return HttpResponse("Почта уже используется.")

                # Меняем почту
                user.email = new_email
                user.save(update_fields=["email"])

                # Удаляем использованный запрос
                pending.delete()

        except (
            PendingEmailChange.DoesNotExist,
            User.DoesNotExist,
        ):
            return HttpResponse(
                "Запрос на изменение почты недействителен."
            )

        except IntegrityError:
            return HttpResponse("Почта уже используется.")

        # Если подтверждение произошло в своём аккаунте
        if request.session.get("user_id") == user.pk:
            messages.success(
                request,
                "Электронная почта успешно изменена.",
            )
            return redirect("account")

        return HttpResponse(
            "Электронная почта успешно изменена. "
            "Теперь можно войти в GeoStamp с новым адресом."
        )

    return render(
        request,
        "front/style/verify_email.html",
    )