from django.db.models import F, Window
from django.db.models.functions import Rank
from django.shortcuts import render
from .models import User


def leaderboard_view(request):
    leaders = (
        User.objects.values("name", "points")
        .annotate(rank=Window(
            expression=Rank(),
            order_by=F("points").desc(),
        ))
        .order_by("-points", "pk")[:100]  # При равных баллах pk задаёт порядок строк, но не меняет место
    )

    return render(request, "front/leaderboard.html", {"leaders": leaders})