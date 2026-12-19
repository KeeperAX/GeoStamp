from django.core.exceptions import ValidationError
from .models import Review, Visit, Place
from django.db.models import Avg, F
from django.db import transaction
from django.utils import timezone
from users.models import User
from achievements.services import award_stamp_achievements, award_review_achievements, give_stamp

def update_place_rating(place):                                             # Пересчитывает рейтинг по оставшимся отзывам
    res = Review.objects.filter(place=place)                                # Берём отзывы только этого заведения
    avg = res.aggregate(Avg('rating'))['rating__avg']
    if avg is None:
        place.rating = 0.0
    else:
        place.rating =round(avg, 1)
    place.save(update_fields=["rating"])

@transaction.atomic                                                         # Визит, баллы и штамп сохраняются вместе
def create_place_visit(place, user, secret_key):                            # Подтверждает визит и начисляет награды
    place = Place.objects.select_for_update().get(pk=place.pk)              # Блокируем запись до конца транзакции, чтобы два визита не прошли проверку одновременно
    if place.secret_key != str(secret_key):                                 # Сверяем введённый код с кодом заведения
        raise ValidationError('Неверный 8-значный код заведения.')
    today = timezone.localdate()
    if Visit.objects.filter(user=user, place=place, visit_date=today).exists():  # Считаем визиты за местный календарный день, а не за последние 24 часа
        raise ValidationError('Вы уже были в данном заведении сегодня.')

    visit = Visit.objects.create(user=user, place=place, visit_date=today)  # Сохраняем подтверждённое посещение
    User.objects.filter(pk=user.pk).update(points=F("points") + 10)
    _, stamp_created = give_stamp(user=user, place=place)
    award_stamp_achievements(user)


    return visit, stamp_created

@transaction.atomic                                                         # Отзыв, награды и рейтинг сохраняются вместе
def create_review(user, place, rating, text=''):                            # Публикует отзыв после подтверждения визита
    if not Visit.objects.filter(user=user, place=place).exists():           # Без подтверждённого визита отзыв не публикуем
        raise ValidationError('Сначала подтвердите посещение заведения.')
    if Review.objects.filter(user=user, place=place).exists():
        raise ValidationError('Вы уже оставляли отзыв об этом заведении.')

    review = Review(user=user, place=place, rating=rating, text=text)       # Готовим запись отзыва, пока без сохранения
    review.full_clean()                                                     # Вручную запускаем проверку модели, потому что save её не вызывает
    review.save()                                                           # Сохраняем проверенный отзыв
    award_review_achievements(user)                                         # Проверяем, появилось ли новое достижение за отзывы
    update_place_rating(place)                                              # Обновляем рейтинг с учётом нового отзыва
    return review                                                           # Возвращаем сохранённый отзыв

