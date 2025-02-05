from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from recipes.models import (Subscription, CustomUser, Tag, Ingredient, Recipe,
                            Favorite, ShoppingList, RecipeIngredient)


# Модель пользователя
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'first_name', 'last_name')
    search_fields = ('username', 'email')
    list_filter = ('is_staff', 'is_active')


admin.site.register(CustomUser, CustomUserAdmin)


# Модель ингредиентов
class IngredientAdmin(admin.ModelAdmin):
    list_display = ('name', 'measurement_unit')
    search_fields = ('name',)
    list_filter = ('measurement_unit',)


admin.site.register(Ingredient, IngredientAdmin)


# Модель рецептов
class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1


class RecipeAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'pub_date', 'favorites_count')
    search_fields = ('title', 'author__username')
    list_filter = ('tags', 'pub_date')
    filter_horizontal = ('tags',)
    inlines = [RecipeIngredientInline]

    fieldsets = (
        (None, {'fields': (
            'title',
            'author',
            'description',
            'image',
            'cooking_time',
            'tags')}),
        ('Дополнительно', {'fields': ('pub_date',)}),
    )
    readonly_fields = ('pub_date', 'favorites_count')


admin.site.register(Recipe, RecipeAdmin)


# Модель связи рецепта и ингредиента
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = ('recipe', 'ingredient', 'amount')
    search_fields = ('recipe__title', 'ingredient__name')
    list_filter = ('ingredient',)


admin.site.register(RecipeIngredient, RecipeIngredientAdmin)


# Модель избранного
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('user', 'recipe')
    search_fields = ('user__username', 'recipe__title')
    list_filter = ('user', 'recipe')


admin.site.register(Favorite, FavoriteAdmin)


# Модель списка покупок
class ShoppingListAdmin(admin.ModelAdmin):
    list_display = ('user', 'recipe')
    search_fields = ('user__username', 'recipe__title')
    list_filter = ('user', 'recipe')


admin.site.register(ShoppingList, ShoppingListAdmin)


# Модель подписок
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'author')
    search_fields = ('user__username', 'author__username')
    list_filter = ('user', 'author')


admin.site.register(Subscription, SubscriptionAdmin)

# Модель тегов (базовая настройка)
admin.site.register(Tag)


admin.site.site_title = 'Администрирование сервиса Foodgram'
admin.site.site_header = 'Администрирование сервиса Foodgram'
