
from django_filters.rest_framework import DjangoFilterBackend
import django_filters

from recipes.models import Recipe, Tag


class IngredientFilterBackend(DjangoFilterBackend):
    def filter_queryset(self, request, queryset, view):
        name = request.query_params.get('name')
        if name:
            return queryset.filter(name__istartswith=name)
        return queryset


class RecipeFilter(django_filters.FilterSet):
    """Фильтр для рецептов: автор, теги, избранное и список покупок."""

    tags = django_filters.ModelMultipleChoiceFilter(
        field_name="tags__slug",
        to_field_name="slug",
        queryset=Tag.objects.all()
    )
    author = django_filters.NumberFilter(field_name="author__id")
    is_favorited = django_filters.BooleanFilter(method="filter_favorited")
    is_in_shopping_cart = django_filters.BooleanFilter(
        method="filter_in_shopping_cart")

    def filter_favorited(self, queryset, name, value):
        if value and self.request.user.is_authenticated:
            return queryset.filter(favorite_recipes__user=self.request.user)
        return queryset

    def filter_in_shopping_cart(self, queryset, name, value):
        if value and self.request.user.is_authenticated:
            return queryset.filter(shopping_cart__user=self.request.user)
        return queryset

    class Meta:
        model = Recipe
        fields = ["author", "tags"]
