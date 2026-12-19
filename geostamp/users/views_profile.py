from django.shortcuts import get_object_or_404, redirect, render
from .models import User
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db import IntegrityError
from .profile_forms import AvatarUploadForm, ChangeEmailForm, ProfileForm

def profile_view(request):                          # Показывает профиль и обрабатывает смену почты или пароля
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login_view")

    user = get_object_or_404(User, pk=user_id)

    data = request.POST if request.method == "POST" else None
    changing_email = data is not None and data.get("action") == "change_email"

    email_form = ChangeEmailForm(data if changing_email else None, user=user)
    password_form = ProfileForm(None if changing_email else data, user=user)

    if changing_email and email_form.is_valid():
        try:
            updated = User.objects.filter(
                pk=user.pk,
                email=user.email,
                password=user.password,             # Не меняем почту, если пароль уже сменился после проверки
            ).update(
                email=email_form.cleaned_data["email"],
                email_confirmed=False,
            )
        except IntegrityError:
            email_form.add_error("email", "Этот адрес уже используется.")
        else:
            if updated:
                messages.success(request, "Почта изменена.")
                return redirect("profile_view")

            email_form.add_error(None, "Данные профиля изменились. Попробуй ещё раз.")

    if password_form.is_bound and password_form.is_valid() and password_form.save():
        request.session.cycle_key()                 # Обновляем ключ сессии, не разлогинивая пользователя
        request.session["profile_password_changed"] = True
        return redirect("profile_view")
    stamps = list(
        user.stamps.select_related("place").order_by("-received_at", "-pk")
    )
    earned_achievements = (
        user.achievements
        .select_related("achievement")
        .order_by("-earned_at", "-pk")
    )
    rank = User.objects.filter(points__gt=user.points).count() + 1

    return render(request, "front/profile.html", {
        "user": user,
        "rank": rank,
        "password_form": password_form,
        "email_form": email_form,
        "password_changed": request.session.pop("profile_password_changed", False),
        "places_count": len(stamps),
        "stamps": stamps,
        "earned_achievements": earned_achievements,
    })


@require_POST
def upload_avatar_view(request):                    # Проверяет и сохраняет новый аватар текущего пользователя
    user_id = request.session.get("user_id")

    if not user_id:
        return redirect("login_view")

    user = get_object_or_404(User, pk=user_id)

    form = AvatarUploadForm(request.POST,request.FILES)

    if form.is_valid():
        user.avatar = form.cleaned_data["avatar"]
        user.save(update_fields=["avatar"])

        messages.success(request,"Фото профиля успешно обновлено.")
    else:
        messages.error(request,"Не удалось загрузить фото."
        "Проверь формат и размер изображения.")

    return redirect("profile_view")