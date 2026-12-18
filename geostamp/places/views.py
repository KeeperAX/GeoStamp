import json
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

def serialize_place(place):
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

#API-представление для выдачи списка всех заведений (используется скриптом карты)
def places_api(request):
    places = Place.objects.prefetch_related('photos') #все заведения из базы
    data = [serialize_place(p) for p in places] #берем заведения из базы
    return JsonResponse(data, safe=False)

# API-представление для получения детальной информации об одном заведении и его отзывах
def place_detail_api(request, pk):
    place = get_object_or_404(Place.objects.prefetch_related('photos'), pk=pk) #заведение по пк
    data = serialize_place(place)

    reviews = Review.objects.filter(place=place).select_related()  #поиск всех отзывово к заведению и пользователей к ним
    data['reviews'] = [{
        "user_name": r.user.name,  # Было r_user.name
        "rating": r.rating,  # Было r_rating
        "text": r.text,
        'created_at': r.created_at.strftime('%d.%m.%Y %H:%M')
    }
        for r in reviews]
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
        other_reviews = reviews.exclude(pk=own_review.pk)

    review_form = None
    if own_review is not None:
        review_form = ReviewForm(initial={
            "rating": own_review.rating,
            "text": own_review.text,
        })
    elif user_id and data["has_visited"]:
        review_form = ReviewForm()

    data["reviews_html"] = render_to_string(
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
    return JsonResponse(data)  # Возвращаем всю собранную информацию в виде JSON

#Представление для подтверждения посещения (чекин по 8-значному коду)
# @require_POST
# def checkin_place_api(request, pk):
#     user_id = request.session.get('user_id')
#     if not user_id:
#         return JsonResponse({'error': 'Войдите в аккаунт для подтверждения посещения.'}, status=403)
#
#     user = get_object_or_404(User, pk=user_id)
#     place = get_object_or_404(Place, pk=pk)
#
#     try:
#         body = json.loads(request.body)
#         if not isinstance(body, dict):
#             return JsonResponse({'error': 'Неверный формат запроса.'},status=400)
#         _, stamp_created = create_place_visit(place=place,user=user, secret_key=body.get('secret_key', ''))
#         return JsonResponse({'status': 'ok', 'message': 'Теперь вы можете оставить отзыв.', 'stamp_awarded': stamp_created}, status=201)
#     except ValidationError as e:
#         msg = e.messages[0] if hasattr(e, 'messages') else str(e)
#         return JsonResponse({'error': msg}, status=400)

# @require_POST
# def add_review_api(request, pk):
#     user_id = request.session.get('user_id')
#     if not user_id:
#         return JsonResponse({'error': 'Войдите в аккаунт, чтобы оставить отзыв.'}, status=403)
#
#     user = get_object_or_404(User, pk=user_id)
#     place = get_object_or_404(Place, pk=pk)
#
#     try:
#         body = json.loads(request.body)  # Читаем JSON
#     except (json.JSONDecodeError, UnicodeDecodeError):
#         return JsonResponse({'error': 'Не удалось прочитать JSON.'}, status=400)
#
#     if not isinstance(body, dict):  # Ожидаем объект с полями
#         return JsonResponse({'error': 'Ожидался JSON-объект.'}, status=400)
#
#     rating = body.get('rating')  # Оценка обязательна
#     text = body.get('text', '')  # Текст можно не передавать
#
#     if type(rating) is not int or not 1 <= rating <= 5:
#         return JsonResponse({'error': 'Оценка должна быть целым числом от 1 до 5.'}, status=400)
#
#     if not isinstance(text, str):  # Только теперь можно вызвать strip()
#         return JsonResponse({'error': 'Текст отзыва не соответсвует формату.'}, status=400)
#
#     try:
#         create_review(user=user, place=place, rating=rating, text=text.strip())
#     except ValidationError as error:
#         return JsonResponse({'error': error.messages[0]}, status=400)
#
#     return JsonResponse({'status': 'ok', 'rating': place.rating}, status=201)

@require_POST
def checkin_place_form(request, pk):
    user_id = request.session.get("user_id")
    if not user_id:
        messages.error(request, "Войдите в аккаунт для подтверждения посещения.")
        return redirect("home")

    user = get_object_or_404(User, pk=user_id)
    place = get_object_or_404(Place, pk=pk)
    form = PlaceVisitForm(request.POST)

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
def add_review_form(request, pk):
    place = get_object_or_404(Place, pk=pk)
    card_url = f"{reverse('home')}?place={place.pk}"

    user_id = request.session.get("user_id")
    if not user_id:
        messages.error(request, "Войдите в аккаунт, чтобы оставить отзыв.")
        return redirect(card_url)

    user = get_object_or_404(User, pk=user_id)
    form = ReviewForm(request.POST)

    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect(card_url)

    rating = form.cleaned_data["rating"]
    text = form.cleaned_data["text"]

    try:
        with transaction.atomic():
            place = Place.objects.select_for_update().get(pk=pk)
            own_review = Review.objects.filter(user=user, place=place).first()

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
def home_view(request):
    if settings.DEBUG:
        print("Коды заведений:", flush=True)
        for name, code in Place.objects.order_by("name").values_list("name", "secret_key"):
            print(f"{name}: {code}", flush=True)
    leaders = (
        User.objects.values("name", "points")
        .annotate(
            rank=Window(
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
