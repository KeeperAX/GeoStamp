from django.http.response import JsonResponse
from .models import Place, Review, Visit
from users.models import User
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from users.register_forms import LoginForm, UserRegisterForm
from .services import create_review, create_place_visit, update_place_rating
from django.contrib import messages
from django.shortcuts import render, get_object_or_404, redirect
from django.db import transaction
from django.db.models import F, Window
from django.db.models.functions import Rank
from django.urls import reverse
from .places_forms import PlaceVisitForm, ReviewForm
from django.template.loader import render_to_string
from django.conf import settings

def serialize_place(place):                                                     # Собирает словарь с данными заведения
    return {
        "id": place.id,
        "name": place.name,
        "address": place.address,
        "description": place.description,
        "rating": place.rating,
        "lat": place.latitude,
        "lon": place.longitude,
        "stamp_image": (place.stamp_image.url if place.stamp_image else None),
        "photos": [
            {
                "id": photo.id,
                "url": photo.image.url,
                "description": photo.description,
                "order": photo.order
            }
            for photo in place.photos.all()
            if photo.image
        ]
    }

def places_api(request):                                                        # Отдаёт список заведений для меток на карте
    places = Place.objects.prefetch_related('photos')                           # Загружаем фото заранее, чтобы не запрашивать их отдельно для каждого заведения
    data = [serialize_place(p) for p in places]
    return JsonResponse(data, safe=False)

def place_detail_api(request, pk):                                              # Отдаёт данные и отзывы для карточки заведения
    place = get_object_or_404(Place.objects.prefetch_related('photos'), pk=pk)
    data = serialize_place(place)

    # reviews = Review.objects.filter(place=place).select_related()
    # data['reviews'] = [{
    #     "user_name": r.user.name,
    #     "rating": r.rating,
    #     "text": r.text,
    #     'created_at': r.created_at.strftime('%d.%m.%Y %H:%M')
    # } for r in reviews]
    
    # Проверяем сессию текущего пользователя
    user_id = request.session.get('user_id')
    data['is_authenticated'] = bool(user_id)
    if user_id:
        data['has_visited'] = Visit.objects.filter(user_id=user_id, place=place).exists()
        data['has_reviewed'] = Review.objects.filter(user_id=user_id, place=place).exists()
    else:
        data['has_visited'] = False
        data['has_reviewed'] = False
    reviews = Review.objects.filter(place=place).select_related("user").order_by(
        "-created_at", "-pk"
    )

    own_review = None
    if user_id:
        own_review = reviews.filter(user_id=user_id).first()

    other_reviews = reviews
    if own_review is not None:
        other_reviews = reviews.exclude(pk=own_review.pk)                       # Свой отзыв показываем отдельно и не дублируем в общем списке

    review_form = None
    if own_review is not None:
        review_form = ReviewForm(initial={
            "rating": own_review.rating,
            "text": own_review.text,
        })
    elif user_id and data["has_visited"]:
        review_form = ReviewForm()

    data["reviews_html"] = render_to_string(                                    # Готовит HTML-блок отзывов для карточки
        "reviews.html",
        {
            "place": place,
            "own_review": own_review,
            "other_reviews": other_reviews,
            "review_count": reviews.count(),
            "review_form": review_form,
            "signed_in": bool(user_id),
        },
        request=request,
    )
    return JsonResponse(data)                                                   # Возвращаем всю собранную информацию в виде JSON


@require_POST
def checkin_place_form(request, pk):                                            # Обрабатывает форму подтверждения посещения
    user_id = request.session.get("user_id")
    if not user_id:
        messages.error(request, "Войдите в аккаунт для подтверждения посещения.")
        return redirect("home")

    user = get_object_or_404(User, pk=user_id)
    place = get_object_or_404(Place, pk=pk)
    form = PlaceVisitForm(request.POST)                                         # Проверяет формат кода из формы

    if not form.is_valid():
        messages.error(request, form.errors["secret_key"][0])
        return redirect("home")

    code = form.cleaned_data["secret_key"]

    try:
        _, stamp_created = create_place_visit(
            place=place, user=user, secret_key=code
        )
    except ValidationError as error:
        messages.error(request, error.messages[0])
    else:
        text = f"Посещение «{place.name}» подтверждено."
        messages.success(request, text)

    return redirect("home")
@require_POST
def add_review_form(request, pk):                                               # Публикует новый отзыв или обновляет свой
    place = get_object_or_404(Place, pk=pk)
    card_url = f"{reverse('home')}?place={place.pk}"                            # После отправки формы открываем ту же карточку

    user_id = request.session.get("user_id")
    if not user_id:
        messages.error(request, "Войдите в аккаунт, чтобы оставить отзыв.")
        return redirect(card_url)

    user = get_object_or_404(User, pk=user_id)
    form = ReviewForm(request.POST)                                             # Проверяет оценку и текст из формы

    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect(card_url)

    rating = form.cleaned_data["rating"]
    text = form.cleaned_data["text"]

    try:
        with transaction.atomic():                                              # Сохраняет отзыв и рейтинг вместе
            place = Place.objects.select_for_update().get(pk=pk)
            own_review = Review.objects.filter(user=user, place=place).first()  # Ищет существующий отзыв автора

            if own_review is None:
                create_review(user=user, place=place, rating=rating, text=text)
                message = "Ваш отзыв опубликован."
            else:
                own_review.rating = rating
                own_review.text = text
                own_review.full_clean()
                own_review.save(update_fields=["rating", "text"])
                update_place_rating(place)
                message = "Ваш отзыв обновлён."

    except ValidationError as error:
        messages.error(request, error.messages[0])
    else:
        messages.success(request, message)

    return redirect(card_url)
def home_view(request):                                                         # Открывает карту и передаёт формы и рейтинг
    if settings.DEBUG:
        print("Коды заведений:", flush=True)
        for name, code in Place.objects.order_by("name").values_list("name", "secret_key"):
            print(f"{name}: {code}", flush=True)
    leaders = (
        User.objects.values("name", "points")
        .annotate(
            rank=Window(                                                        # Пользователи с одинаковыми баллами получают одинаковое место
                expression=Rank(),
                order_by=F("points").desc(),
            )
        )
        .order_by("-points", "pk")[:100]
    )
    return render(request, "home.html", {
        "avt": LoginForm(),
        "reg": UserRegisterForm(),
        "visit_form": PlaceVisitForm(),
        "review_form": ReviewForm(),
        "leaders": leaders,
    })
