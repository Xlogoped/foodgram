from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response

from users.models import Subscribe
from recipes.models import CustomUser, Recipe


class RecipeActionMixin:
    """
    Миксин для добавления и удаления рецептов в избранное или список покупок.
    Возвращает данные, которые можно использовать для формирования Response.
    """

    def add_recipe(self, request, id, model, serializer_class):
        """
        Добавляет рецепт в указанную модель (избранное или список покупок).
        Возвращает данные для формирования Response.
        """
        recipe = get_object_or_404(Recipe, pk=id)
        user = request.user

        # Исправлено: model.objects.filter(recipe=recipe, user=user)
        if model.objects.filter(recipe=recipe, user=user).exists():
            return Response(status=status.HTTP_400_BAD_REQUEST)

        model.objects.create(recipe=recipe, user=user)  # Исправлено
        serializer = serializer_class(recipe)
        return serializer.data, status.HTTP_201_CREATED

    def remove_recipe(self, request, id, model):
        """
        Удаляет рецепт из указанной модели (избранное или список покупок).
        Возвращает данные для формирования Response.
        """
        recipe = get_object_or_404(Recipe, pk=id)
        user = request.user
        obj = model.objects.filter(recipe=recipe, user=user)
        if not obj.exists():
            return Response(status=status.HTTP_400_BAD_REQUEST)
        obj.delete()

        return None, status.HTTP_204_NO_CONTENT


class SubscriptionMixin:
    """Миксин для проверки подписки пользователя."""

    @staticmethod
    def is_subscribed(user, author: CustomUser) -> bool:
        """Возвращает True, если `user` подписан на `author`."""
        return user.is_authenticated and Subscribe.objects.filter(
            subscriber=user,
            subscribed_to=author
        ).exists()
