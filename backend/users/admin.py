from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from users.config import LIST_ON_PAGE
from users.models import CustomUser, Subscription


admin.site.site_header = 'Администрирование Foodgram'
admin.site.empty_value_display = '-пусто-'


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = (
        'id',
        'email',
        'username',
        'first_name',
        'last_name',
        'is_staff',
    )
    search_fields = (
        'username',
        'email',
        'first_name',
        'last_name',
    )
    list_editable = (
        'is_staff',
    )
    list_filter = (
        'username',
        'email',
    )
    list_display_links = (
        'username',
    )
    list_per_page = LIST_ON_PAGE

    fieldsets = UserAdmin.fieldsets + (
        (None, {'fields': ('avatar',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets

    @admin.display(description='Количество рецептов')
    def recipe_count(self, obj):
        count = obj.recipes.count()
        return f'{count}'

    @admin.display(description='Количество подписчиков')
    def subscription_count(self, obj):
        count = obj.following.count()
        return f'{count}'


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'following',
        'user',
    )
    search_fields = (
        'user',
        'following',
    )
    list_filter = (
        'user',
        'following',
    )
    list_per_page = LIST_ON_PAGE
