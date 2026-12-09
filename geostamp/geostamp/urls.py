from django.contrib import admin
from django.urls import path, include
from places import views
from django.conf.urls.static import static
from django.conf import settings
from users.views import (
    verify_email,
    account_view,
    confirm_email_change,
)
from places.views import (
    places_api,
    place_detail_api,
    checkin_place_api,
    add_review_api,
    home_view,
)
from users.views import (
    register_view,
    login_view,
    logout_view,
    verify_email,
    account_view,
    confirm_email_change
)
from users.views import register_view, login_view, logout_view
from users.views_profile import profile_view
from users.views_leaderboard import leaderboard_view
urlpatterns = [
    path('', home_view, name='home'),
    path('login/', login_view, name='login_view'),
    path('profile/', profile_view, name='profile_view'),
    path('register/', register_view, name='register_view'),
    path('logout/', logout_view, name='logout_view'),
    path('admin/', admin.site.urls),
    path('api/places/', views.places_api, name='places_api'),
    path('api/places/<int:pk>/', place_detail_api, name='place_detail_api'),
    path('api/places/<int:pk>/checkin/', checkin_place_api, name='checkin_place_api'),
    path('api/places/<int:pk>/reviews/', add_review_api, name='add_review_api'),
    path('account/', account_view, name='account'),
    path('change-email/<str:token>/', confirm_email_change, name='confirm_email_change'),
    path('verify-email/<str:token>/', verify_email, name='verify_email'),
    path('account/', account_view, name='account'),
    path('change-email/<str:token>/', confirm_email_change, name='confirm_email_change'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)