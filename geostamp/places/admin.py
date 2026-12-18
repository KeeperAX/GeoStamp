from django.contrib import admin
from .models import Place, Visit, Review, PlacePhoto
from .services import update_place_rating




class PlacePhotoInline(admin.TabularInline): # табличное представление
    model = PlacePhoto
    extra = 1                               # доп. пустые строки
    fields = ('image', 'description', 'order')

@admin.register(Place)
class PlacesAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "latitude", "longitude")
    search_fields = ("name", "address")
    inlines = [PlacePhotoInline]

@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_name', 'place', 'visit_date', 'visited_at')
    readonly_fields = ('user', 'place', 'visit_date', 'visited_at')

    @admin.display(description='Пользователь')
    def user_name(self, obj):
        return obj.user.name

    def has_add_permission(self, request):
        return False


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'user_name', 'place', 'rating', 'created_at')
    readonly_fields = ('user', 'place', 'rating', 'text', 'created_at')

    def delete_model(self, request, obj):
        place = obj.place                                                       # Запоминаем заведение до удаления
        super().delete_model(request, obj)                                      # Удаляем отзыв штатным способом
        update_place_rating(place)                                              # Считаем среднее по оставшимся

    def delete_queryset(self, request, queryset):
        place_ids = set(queryset.values_list("place_id", flat=True))
        super().delete_queryset(request, queryset)                              # Удаляем выбранные отзывы
        for place in Place.objects.filter(pk__in=place_ids):
            update_place_rating(place)                                          # Один пересчёт на заведение

    @admin.display(description='Пользователь')
    def user_name(self, obj):
        return obj.user.name

    def has_add_permission(self, request):
        return False