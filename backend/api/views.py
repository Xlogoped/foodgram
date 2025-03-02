from http import HTTPStatus

from django.contrib.auth import update_session_auth_hash
from django.db.models import Sum
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from djoser.views import UserViewSet
from recipes.models import (FavoriteRecipe, Ingredient, Recipe,
                            RecipeIngredient, ShoppingCard, Tag)
from rest_framework import filters, status
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import (AllowAny, IsAuthenticated,
                                        IsAuthenticatedOrReadOnly)
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet, ReadOnlyModelViewSet
from users.models import CustomUser, Subscribe

from .filters import IngredientFilterBackend, RecipeFilter
from .mixin import RecipeActionMixin
from .pagination import CustomPagination
from .permissions import IsAuthorOrReadOnly
from .serializers import (AvatarSerializer, ChangePasswordSerializer,
                          CustomUserCreateSerializer, CustomUserSerializer,
                          IngredientSerializer, RecipeFavoriteSerializer,
                          RecipeSerializer, SubscriptionSerializer,
                          TagSerializer)
from .utils import generate_short_url, get_recipe_id_from_short_url


class CustomUserViewSet(UserViewSet):
    """
    ViewSet для работы с пользователями и подписками.

    Позволяет:
    - Просматривать список пользователей.
    - Просматривать и редактировать профиль текущего пользователя.
    - Просматривать список подписок текущего пользователя.
    - Подписываться и отписываться от других пользователей.
    - Обновлять аватарку пользователя.
    - Менять пароль пользователя.
    """

    queryset = CustomUser.objects.all()
    serializer_class = CustomUserSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = CustomPagination

    def get_serializer_class(self):
        """
        Возвращает сериализатор в зависимости от действия.
        """
        if self.action == "create":
            return CustomUserCreateSerializer
        return super().get_serializer_class()

    def get_permissions(self):
        """
        Определяет права доступа в зависимости от действия.
        """
        if self.action in ["me", "update_avatar", "change_password"]:
            self.permission_classes = [IsAuthenticated]
        return super().get_permissions()

    @action(
        detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def subscriptions_list(self, request):
        """
        Возвращает список пользователей, на которых подписан пользователь.
        """
        subscribe_queryset = Subscribe.objects.filter(
            subscriber=self.request.user)
        if not subscribe_queryset.exists():
            return Response([], status=status.HTTP_200_OK)

        subscribed_users = CustomUser.objects.filter(
            id__in=subscribe_queryset.values_list("subscribed_to", flat=True)
        )

        recipes_limit = request.query_params.get("recipes_limit")
        serializer = SubscriptionSerializer(
            subscribed_users,
            many=True,
            context={"recipes_limit": recipes_limit, "request": request},
        )

        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated]
    )
    def subscriptions_detail(self, request, user_id=None):
        """
        Подписывает текущего пользователя на другого пользователя.
        """
        subscriber = request.user

        if subscriber.id == user_id:
            return Response(
                {"detail": "Вы не можете подписаться на себя."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        subscribed_to = get_object_or_404(CustomUser, pk=user_id)

        if Subscribe.objects.filter(
            subscriber=subscriber, subscribed_to=subscribed_to
        ).exists():
            return Response(
                {"detail": "Вы уже подписаны на этого пользователя."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        Subscribe.objects.create(
            subscriber=subscriber, subscribed_to=subscribed_to)

        recipes_limit = request.query_params.get("recipes_limit")
        serializer = SubscriptionSerializer(
            subscribed_to,
            context={"recipes_limit": recipes_limit, "request": request},
        )

        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(
        detail=True,
        methods=["delete"],
        permission_classes=[IsAuthenticated]
    )
    def subscriptions_delete(self, request, user_id=None):
        """
        Отписывает текущего пользователя от другого пользователя.
        """
        subscriber = request.user

        subscribed_to = get_object_or_404(CustomUser, pk=user_id)

        subscribe = Subscribe.objects.filter(
            subscriber=subscriber, subscribed_to=subscribed_to
        )
        if not subscribe.exists():
            return Response(
                {"detail": "Вы не подписаны на этого пользователя."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        subscribe.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["put", "post"],
            permission_classes=[IsAuthenticated])
    def update_avatar(self, request):
        """
        Обновляет аватарку текущего пользователя.
        """
        user = request.user
        serializer = AvatarSerializer(user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"],
            permission_classes=[IsAuthenticated])
    def change_password(self, request):
        """
        Меняет пароль текущего пользователя.
        """
        user = self.request.user
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        new_password = serializer.validated_data["new_password"]
        user.set_password(new_password)
        user.save()
        update_session_auth_hash(request, user)
        return Response(
            {"message": "Пароль успешно изменён."},
            status=status.HTTP_200_OK,
        )


class TagViewSet(ReadOnlyModelViewSet):
    """
    ViewSet для работы с тегами.
    Поддерживает только чтение (GET-запросы).
    """
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = (AllowAny,)
    pagination_class = None


class IngredientViewSet(ReadOnlyModelViewSet):
    """
    ViewSet для работы с ингредиентами.
    Поддерживает только чтение (GET-запросы) и фильтрацию по названию.
    """
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    filter_backends = (DjangoFilterBackend, filters.SearchFilter)
    filterset_class = IngredientFilterBackend
    search_fields = ('^name',)
    pagination_class = None


class RecipeViewSet(ModelViewSet):
    """
    ViewSet для работы с рецептами.
    Поддерживает создание, чтение, обновление и удаление рецептов.
    Также поддерживает фильтрацию по автору,
    тегам, избранному и списку покупок.
    """
    queryset = Recipe.objects.select_related('author').prefetch_related('tags')
    serializer_class = RecipeSerializer
    filter_backends = (DjangoFilterBackend,)
    filterset_class = RecipeFilter
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly]
    pagination_class = CustomPagination

    def perform_create(self, serializer):
        """
        Создает рецепт и автоматически назначает текущего пользователя автором.
        Также генерирует короткую ссылку для рецепта.
        """
        recipe = serializer.save(author=self.request.user)
        recipe.short_url = generate_short_url(recipe.id)
        recipe.save()

    def destroy(self, request, *args, **kwargs):
        """
        Удаляет рецепт. Только автор рецепта может его удалить.
        """
        instance = self.get_object()
        self.perform_destroy(instance)
        return Response(status=status.HTTP_204_NO_CONTENT)


class RecipeFavoriteViewSet(ModelViewSet, RecipeActionMixin):
    """
    ViewSet для работы с избранными рецептами.
    """

    @action(detail=True, methods=["post"],
            permission_classes=[IsAuthenticated])
    def favorite(self, request, recipe_id=None):
        """
        Добавляет рецепт в избранное.
        """
        data, status_code = self.add_recipe(
            request, recipe_id, FavoriteRecipe, RecipeFavoriteSerializer
        )
        return Response(data, status=status_code)

    @action(detail=True, methods=["delete"],
            permission_classes=[IsAuthenticated])
    def favorite_delete(self, request, recipe_id):
        """
        Удаляет рецепт из избранного.
        """
        data, status_code = self.remove_recipe(
            request, recipe_id, FavoriteRecipe)
        return Response(data, status=status_code)


class DownloadShoppingCartView(APIView):
    """
    APIView для скачивания списка покупок в виде текстового файла.
    """

    def get(self, request):
        """
        Возвращает текстовый файл со списком покупок.
        """
        user = self.request.user

        ingredients_data = (
            RecipeIngredient.objects
            .filter(recipe__shoppingcard__user=user)
            .values(
                'ingredient__name',
                'ingredient__measurement_unit'
            )
            .annotate(total_amount=Sum('amount'))
        )

        content = ""
        for ingredient in ingredients_data:
            name = ingredient['ingredient__name']
            amount = ingredient['total_amount']
            measurement_unit = ingredient['ingredient__measurement_unit']
            content += f"{name}: {amount} {measurement_unit}\n"

        response = HttpResponse(content, content_type='text/plain')
        response['Content-Disposition'] = (
            'attachment; filename="shopping_cart.txt"')
        return response


class RecipeShoppingCartView(APIView, RecipeActionMixin):
    """
    APIView для работы со списком покупок.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request, recipe_id):
        """
        Добавляет рецепт в список покупок.
        """
        data, status_code = self.add_recipe(
            request, recipe_id, ShoppingCard, RecipeFavoriteSerializer
        )
        return Response(data, status=status_code)

    def delete(self, request, recipe_id):
        """
        Удаляет рецепт из списка покупок.
        """
        data, status_code = self.remove_recipe(
            request, recipe_id, ShoppingCard)
        return Response(data, status=status_code)


class RecipeShortURLView(APIView):
    """
    APIView для генерации короткой ссылки на рецепт.
    """

    def get(self, request, recipe_id):
        """
        Генерирует короткую ссылку для рецепта и возвращает его данные.
        """

        recipe = get_object_or_404(Recipe, id=recipe_id)

        serializer = RecipeSerializer(recipe, context={'request': request})

        return Response({
            "short_url": serializer.data.get('short_url'),
            **serializer.data,
        }, status=HTTPStatus.OK)


class RecipeShortLinkView(APIView):
    """
    APIView для обработки короткой ссылки на рецепт.
    """

    def get(self, request, token):
        """
        Возвращает информацию о рецепте по короткой ссылке.
        """
        recipe_id = get_recipe_id_from_short_url(token)
        if not recipe_id:
            return Response(
                {"error": "Ссылка недействительна или истекла"},
                status=HTTPStatus.NOT_FOUND
            )

        recipe = get_object_or_404(Recipe, id=recipe_id)

        serializer = RecipeSerializer(recipe, context={'request': request})

        return Response(serializer.data, status=HTTPStatus.OK)
