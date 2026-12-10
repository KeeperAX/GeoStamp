from django.core.exceptions import ValidationError
from .models import Review, Visit, Place
from django.db.models import Avg, F
from django.db import transaction
from django.utils import timezone
from users.models import User
from achievements.services import award_stamp_achievements, award_review_achievements, give_stamp

def update_place_rating(place):                         #Среднее значение
    res = Review.objects.filter(place=place)            #Выбираем все отзывы из заведения
    avg = res.aggregate(Avg('rating'))['rating__avg']   #среднее значение рейтинга
    if avg is None:                                     # Если отзывов нет, агрегация вернет None
        place.rating = 0.0
    else:                                               # Округляет средний рейтинг до одного знака после запятой
        place.rating =round(avg, 1)
    place.save(update_fields=["rating"])

@transaction.atomic
def create_place_visit(place, user, secret_key):
    place = Place.objects.select_for_update().get(pk=place.pk)                          #Создание записи о заведения
    if place.secret_key != str(secret_key):                                             #Сравнение секретного кода с заведением
        raise ValidationError('Неверный 8-значный код заведения.')
    today = timezone.localdate()
    if Visit.objects.filter(user=user, place=place, visit_date=today).exists():
        raise ValidationError('Вы уже были в данном заведении сегодня.')

    visit = Visit.objects.create(user=user, place=place, visit_date=today)              #Создание нового объекта посещения
    User.objects.filter(pk=user.pk).update(points=F("points") + 10)
    _, stamp_created = give_stamp(user=user, place=place)
    award_stamp_achievements(user)


    return visit, stamp_created

@transaction.atomic
def create_review(user, place, rating, text=''):                                        #принимает уже готового пользователя
    if not Visit.objects.filter(user=user, place=place).exists():                       #Проверка посещения
        raise ValidationError('Сначала подтвердите посещение заведения.')
    if Review.objects.filter(user=user, place=place).exists():
        raise ValidationError('Вы уже оставляли отзыв об этом заведении.')

    review = Review(user=user, place=place, rating=rating, text=text)                   #Создание нового объекта отзывов
    review.full_clean()                                                                 #Принудительно запускает все валидаторы модели
    review.save()                                                                       #Сохраняет отзыв в БД
    award_review_achievements(user) # Проверка порогов достижений
    update_place_rating(place)                                                          #Пересчитывает и обновляет общий рейтинг заведения
    return review                                                                       #Возвращает созданный объект отзыва

