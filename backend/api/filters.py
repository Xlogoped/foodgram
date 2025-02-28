
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters

from recipes.models import FavoriteRecipe, ShoppingCard


class IngredientFilterBackend(DjangoFilterBackend):
    def filter_queryset(self, request, queryset, view):
        name = request.query_params.get('name')
        if name:
            return queryset.filter(name__istartswith=name)
        return queryset


class RecipeFilter(filters.BaseFilterBackend):
    """
    Кастомный фильтр для рецептов.
    Поддерживает фильтрацию по автору, тегам, избранному и списку покупок.
    """

    def filter_queryset(self, request, queryset, view):

        author_id = request.query_params.get('author')
        if author_id:
            queryset = queryset.filter(author__id=author_id)
        tags = request.query_params.getlist('tags')
        if tags:
            queryset = queryset.filter(tags__slug__in=tags).distinct()

        is_favorited = request.query_params.get('is_favorited')
        if is_favorited and request.user.is_authenticated:
            favorited_recipes = FavoriteRecipe.objects.filter(
                user=request.user
            ).values_list('recipe_id', flat=True)
            queryset = queryset.filter(id__in=favorited_recipes)

        is_in_shopping_cart = request.query_params.get('is_in_shopping_cart')
        if is_in_shopping_cart and request.user.is_authenticated:
            shopping_cart_recipes = ShoppingCard.objects.filter(
                user=request.user
            ).values_list('recipe_id', flat=True)
            queryset = queryset.filter(id__in=shopping_cart_recipes)

        return queryset
