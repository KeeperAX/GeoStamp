from django.contrib import admin
from .models import Place, Visit, Review, PlacePhoto
from .services import update_place_rating


class PlacePhotoInline(admin.TabularInline):              # Показывает фото таблицей в карточке заведения
    model = PlacePhoto
    extra = 1
    fields = ('image', 'description', 'order')

@admin.register(Place)
class PlacesAdmin(admin.ModelAdmin):                      # Настраивает список и редактирование заведений
    list_display = ("name", "address", "latitude", "longitude")
    search_fields = ("name", "address")
    inlines = [PlacePhotoInline]

@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):                       # Показывает подтверждённые посещения
    list_display = ('id', 'user_name', 'place', 'visit_date', 'visited_at')
    readonly_fields = ('user', 'place', 'visit_date', 'visited_at')

    @admin.display(description='Пользователь')
    def user_name(self, obj):                             # Показывает имя посетителя в списке
        return obj.user.name

    def has_add_permission(self, request):                # Запрещает добавлять посещения вручную
        return False


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):                      # Показывает отзывы и управляет их удалением
    list_display = ('id', 'user_name', 'place', 'rating', 'created_at')
    readonly_fields = ('user', 'place', 'rating', 'text', 'created_at')

    def delete_model(self, request, obj):                 # Удаляет один отзыв и обновляет рейтинг
        place = obj.place                                 # Запоминаем заведение до удаления
        super().delete_model(request, obj)                # Удаляем отзыв штатным способом
        update_place_rating(place)                        # Считаем среднее по оставшимся

    def delete_queryset(self, request, queryset):         # Удаляет выбранные отзывы и обновляет рейтинги
        place_ids = set(queryset.values_list("place_id", flat=True))  # Собираем ID до удаления, чтобы пересчитать рейтинг каждого места один раз
        super().delete_queryset(request, queryset)                              # Удаляем выбранные отзывы
        for place in Place.objects.filter(pk__in=place_ids):
            update_place_rating(place)

    @admin.display(description='Пользователь')
    def user_name(self, obj):                             # Показывает имя автора отзыва в списке
        return obj.user.name

    def has_add_permission(self, request):                # Запрещает добавлять отзывы вручную
        return False