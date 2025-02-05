from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.urls import reverse
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import (AllowAny, IsAuthenticated,
                                        IsAuthenticatedOrReadOnly)
from rest_framework.response import Response

from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    RegistrationSerializer,
    TokenSerializer,
    CustomUserSerializer,
    UserAvatarSerializer,
)

from recipes.models import (Subscription, CustomUser, Tag, Ingredient, Recipe,
                            Favorite, ShoppingList)
from .serializers import (RegistrationSerializer, TokenSerializer,
                          CustomUserSerializer, UserAvatarSerializer,
                          TagSerializer, IngredientSerializer,
                          RecipeSerializer, CreateRecipeSerializer,
                          FavoriteSerializer, ShoppingListSerializer)


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet для работы с пользователями.
    Включает регистрацию, получение токена, управление профилем и подписки.
    """
    queryset = CustomUser.objects.all()
    serializer_class = CustomUserSerializer

    def get_permissions(self):
        """
        Определяет уровни доступа для разных действий.
        """
        if self.action in ['create', 'token']:
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        """
        Определяет сериализатор для разных действий.
        """
        if self.action == 'create':
            return RegistrationSerializer
        elif self.action == 'token':
            return TokenSerializer
        elif self.action == 'partial_update' and 'avatar' in self.request.data:
            return UserAvatarSerializer
        return CustomUserSerializer

    @action(detail=False, methods=['post'])
    def token(self, request):
        """
        Получение JWT-токена.
        """
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            validated_data = serializer.validated_data
            username = validated_data['username']
            confirmation_code = validated_data.get('confirmation_code')

            if confirmation_code is None:
                return Response(
                    {"error": "confirmation_code is required"},
                    status=status.HTTP_400_BAD_REQUEST)

            user = CustomUser.objects.get(username=username)
            refresh = RefreshToken.for_user(user)
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[IsAuthenticated])
    def subscribe(self, request, pk=None):
        """
        Подписка на пользователя.
        """
        user = request.user
        author = self.get_object()

        if user == author:
            return Response(
                {'error': 'Нельзя подписаться на самого себя.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if request.method == 'POST':
            subscription, created = Subscription.objects.get_or_create(
                user=user, author=author)
            if not created:
                return Response(
                    {'error': 'Вы уже подписаны на этого пользователя.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            return Response(
                {'message': 'Вы успешно подписались на пользователя.'},
                status=status.HTTP_201_CREATED
            )
        elif request.method == 'DELETE':
            Subscription.objects.filter(user=user, author=author).delete()
            return Response(
                {'message': 'Вы отписались от пользователя.'},
                status=status.HTTP_204_NO_CONTENT
            )

    @action(
        detail=False,
        methods=['get'],
        permission_classes=[IsAuthenticated])
    def me(self, request):
        """
        Получение информации о текущем пользователе.
        """
        user = request.user
        serializer = self.get_serializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class TagViewSet(viewsets.ModelViewSet):
    """
    ViewSet для работы с тегами.
    """
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    pagination_class = None


class IngredientViewSet(viewsets.ModelViewSet):
    """
    ViewSet для работы с ингредиентами.
    """
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    pagination_class = None


class RecipeViewSet(viewsets.ModelViewSet):
    """
    ViewSet для работы с рецептами, избранным и списком покупок.
    """
    queryset = Recipe.objects.all()
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CreateRecipeSerializer
        return RecipeSerializer

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[IsAuthenticated])
    def favorite(self, request, pk=None):
        """
        Добавление/удаление рецепта в избранное.
        """
        recipe = self.get_object()
        if request.method == 'POST':
            serializer = FavoriteSerializer(
                data={'user': request.user.id,
                      'recipe': recipe.id})
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        elif request.method == 'DELETE':
            Favorite.objects.filter(user=request.user, recipe=recipe).delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=True,
        methods=['post', 'delete'],
        permission_classes=[IsAuthenticated])
    def shopping_list(self, request, pk=None):
        """
        Добавление/удаление рецепта в список покупок.
        """
        recipe = self.get_object()
        if request.method == 'POST':
            serializer = ShoppingListSerializer(
                data={'user': request.user.id, 'recipe': recipe.id})
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        elif request.method == 'DELETE':
            ShoppingList.objects.filter(
                user=request.user, recipe=recipe).delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['get'])
    def get_link(self, request, pk=None):
        """
        Получение короткой ссылки на рецепт.
        """
        recipe = get_object_or_404(Recipe, pk=pk)
        short_link = request.build_absolute_uri(
            reverse('recipe-short-link', args=[recipe.id]))
        return Response({'short-link': short_link})
