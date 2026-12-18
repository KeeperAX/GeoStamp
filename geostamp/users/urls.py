from django.urls import path

from users.views import register_view, login_view, logout_view
from users.views_profile import profile_view, upload_avatar_view
from users.views_leaderboard import leaderboard_view

urlpatterns = [
    path('login/', login_view, name='login_view'),
    path('register/', register_view, name='register_view'),
    path('logout/', logout_view, name='logout_view'),

    path('profile/', profile_view, name='profile_view'),
    path("profile/avatar/", upload_avatar_view, name="upload_avatar"),

    path("leaderboard/", leaderboard_view, name="leaderboard"),
]