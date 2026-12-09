from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from places.views import (
    home_view,
    places_api,
    place_detail_api,
    checkin_place_api,
    add_review_api,
    checkin_place_form,
    add_review_form,
)
from users.views import (
    login_view,
    register_view,
    logout_view,
    verify_email,
    account_view,
    confirm_email_change,
)
from users.views_profile import profile_view, upload_avatar_view
from users.views_leaderboard import leaderboard_view


urlpatterns = [
    path("", home_view, name="home"),

    # Авторизация и страницы пользователя.
    path("login/", login_view, name="login_view"),
    path("register/", register_view, name="register_view"),
    path("logout/", logout_view, name="logout_view"),
    path("profile/", profile_view, name="profile_view"),
    path("profile/avatar/", upload_avatar_view, name="upload_avatar"),
    path("account/", account_view, name="account"),
    path("leaderboard/", leaderboard_view, name="leaderboard"),

    # Подтверждение электронной почты.
    path("verify-email/<str:token>/", verify_email, name="verify_email"),
    path(
        "change-email/<str:token>/",
        confirm_email_change,
        name="confirm_email_change",
    ),

    # API карты, посещений и отзывов.
    path("api/places/", places_api, name="places_api"),
    path("api/places/<int:pk>/", place_detail_api, name="place_detail_api"),
    path(
        "api/places/<int:pk>/checkin/",
        checkin_place_api,
        name="checkin_place_api",
    ),
    path(
        "api/places/<int:pk>/reviews/",
        add_review_api,
        name="add_review_api",
    ),

    # HTML-обработчики форм.
    path(
        "places/<int:pk>/checkin/",
        checkin_place_form,
        name="checkin_place_form",
    ),
    path(
        "places/<int:pk>/reviews/",
        add_review_form,
        name="add_review_form",
    ),

    path("admin/", admin.site.urls),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
