from django.shortcuts import get_object_or_404, redirect, render

from .models import User
from .profile_form import ProfileForm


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
