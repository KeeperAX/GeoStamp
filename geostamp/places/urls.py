from django.urls import path

from places import views
from places.views import (
    place_detail_api,
    #checkin_place_api,
    #add_review_api,
    home_view,
)
urlpatterns =[
    path('', home_view, name='home'),

    path('api/places/', views.places_api, name='places_api'),
    path('api/places/<int:pk>/', place_detail_api, name='place_detail_api'),
    #path('api/places/<int:pk>/checkin/', checkin_place_api, name='checkin_place_api'),  # JSON: сайт подтверждает посещение через HTML-форму.
    #path('api/places/<int:pk>/reviews/', add_review_api, name='add_review_api'),  # JSON: сайт отправляет отзыв через HTML-форму.
    path("places/<int:pk>/checkin/", views.checkin_place_form, name="checkin_place_form"),
    path("places/<int:pk>/reviews/", views.add_review_form, name="add_review_form",),
]