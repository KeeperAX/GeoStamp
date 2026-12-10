from django.shortcuts import get_object_or_404, redirect, render

from .models import User
from .profile_forms import ProfileForm, AvatarUploadForm

from django.contrib import messages
from django.views.decorators.http import require_POST


def profile_view(request):
    user_id = request.session.get("user_id")
    if not user_id:
        return redirect("login_view")

    user = get_object_or_404(User, pk=user_id)

    password_form = ProfileForm(
        request.POST if request.method == "POST" else None, user=user,
    )
    if request.method == "POST" and password_form.is_valid() and password_form.save():
        request.session.cycle_key()
        request.session["profile_password_changed"] = True
        return redirect("profile_view")

    stamps = list(
        user.stamps
        .select_related("place")
        .order_by("-received_at", "-pk")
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
        "password_changed": request.session.pop("profile_password_changed", False),
        "places_count": len(stamps),
        "stamps": stamps,
        "earned_achievements": earned_achievements,
    })


@require_POST
def upload_avatar_view(request):
    user_id = request.session.get("user_id")

    if not user_id:
        return redirect("login_view")

    user = get_object_or_404(User, pk=user_id)

    form = AvatarUploadForm(request.POST,request.FILES)

    if form.is_valid():
        user.avatar = form.cleaned_data["avatar"]
        user.save(update_fields=["avatar"])

        messages.success(request,"Фото профиля успешно обновлено!")
    else:
        messages.error(request,"Не удалось загрузить фото. "
        "Проверь формат и размер изображения.")

    return redirect("profile_view")