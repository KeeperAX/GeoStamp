from django.contrib import admin
from django.urls import path, include
from places import views
from django.conf.urls.static import static
from django.conf import settings
from places.views import (
    places_api,
    place_detail_api,
    checkin_place_api,
    add_review_api,
    home_view,
)
from users.views import register_view, login_view, logout_view
from users.views_profile import profile_view, upload_avatar_view
from users.views_leaderboard import leaderboard_view

urlpatterns = [
    path('', home_view, name='home'),
    path('login/', login_view, name='login_view'),
    path('profile/', profile_view, name='profile_view'),
    path("profile/avatar/", upload_avatar_view, name="upload_avatar"),
    path('register/', register_view, name='register_view'),
    path('logout/', logout_view, name='logout_view'),
    path('admin/', admin.site.urls),
    path('api/places/', views.places_api, name='places_api'),
    path('api/places/<int:pk>/', place_detail_api, name='place_detail_api'),
    path('api/places/<int:pk>/checkin/', checkin_place_api, name='checkin_place_api'),
    path('api/places/<int:pk>/reviews/', add_review_api, name='add_review_api'),
    path("places/<int:pk>/checkin/", views.checkin_place_form, name="checkin_place_form"),
    path("places/<int:pk>/reviews/", views.add_review_form, name="add_review_form",),
    path("leaderboard/", leaderboard_view, name="leaderboard"),

]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)