from django.urls import path

from places import views
from places.views import (
    place_detail_api,
    home_view,
)
urlpatterns =[
    path('', home_view, name='home'),

    path('api/places/', views.places_api, name='places_api'),
    path('api/places/<int:pk>/', place_detail_api, name='place_detail_api'),
    path("places/<int:pk>/checkin/", views.checkin_place_form, name="checkin_place_form"),
    path("places/<int:pk>/reviews/", views.add_review_form, name="add_review_form",),
]