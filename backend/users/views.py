from django.db import transaction
from django.conf import settings
from djoser.views import UserViewSet
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import (NotAuthenticated, NotFound,
                                       ParseError, ValidationError)
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import (IsAuthenticated,
                                        IsAuthenticatedOrReadOnly)
from rest_framework.response import Response
from rest_framework.status import HTTP_204_NO_CONTENT
from django.contrib.auth import update_session_auth_hash

from .models import CustomUser, Subscribe
from .serializers import (
    CustomUserSerializer,
    SubscriptionSerializer,
    AvatarSerializer,
    ChangePasswordSerializer,
    CustomUserCreateSerializer,
)
from api.pagination import CustomPagination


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

    @action(detail=False, methods=["get"])
    def subscriptions_list(self, request):
        """
        Возвращает список пользователей, на которых подписан пользователь.
        """
        if not self.request.user.is_authenticated:
            raise NotAuthenticated(
                "Требуется аутентификация для просмотра подписок.")

        # Получаем подписки текущего пользователя
        subscribe_queryset = Subscribe.objects.filter(
            subscriber=self.request.user)
        if not subscribe_queryset.exists():
            raise NotFound("У вас нет ни одной подписки.")

        # Получаем пользователей, на которых подписан текущий пользователь
        subscribed_users = CustomUser.objects.filter(
            id__in=subscribe_queryset.values_list("subscribed_to", flat=True)
        )

        # Пагинация
        paginator = PageNumberPagination()
        paginator.page_size = settings.REST_FRAMEWORK["PAGE_SIZE"]
        result_page = paginator.paginate_queryset(subscribed_users, request)

        # Сериализация с учётом лимита рецептов
        recipes_limit = request.query_params.get("recipes_limit")
        serializer = SubscriptionSerializer(
            result_page,
            many=True,
            context={"recipes_limit": recipes_limit, "request": request},
        )
        return paginator.get_paginated_response(serializer.data)

    @action(detail=True,
            methods=["post"],
            permission_classes=[IsAuthenticated])
    def subscriptions_detail(self, request, id=None):
        """
        Подписывает текущего пользователя на другого пользователя.
        """
        subscriber = self.request.user
        if subscriber.id == id:
            raise ParseError("Вы не можете подписаться на себя.")

        try:
            subscribed_to = CustomUser.objects.get(pk=id)
        except CustomUser.DoesNotExist:
            raise NotFound("Пользователя с таким ID не существует.")

        # Проверяем, существует ли уже подписка
        if Subscribe.objects.filter(
                subscriber=subscriber, subscribed_to=subscribed_to).exists():
            raise ParseError("Вы уже подписаны на этого пользователя.")

        # Создаём подписку
        with transaction.atomic():
            Subscribe.objects.create(
                subscriber=subscriber, subscribed_to=subscribed_to)

        # Сериализация с учётом лимита рецептов
        recipes_limit = request.query_params.get("recipes_limit")
        serializer = SubscriptionSerializer(
            subscribed_to,
            context={"recipes_limit": recipes_limit, "request": request},
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True,
            methods=["delete"],
            permission_classes=[IsAuthenticated])
    def subscriptions_delete(self, request, id=None):
        """
        Отписывает текущего пользователя от другого пользователя.
        """
        subscriber = self.request.user
        try:
            subscribed_to = CustomUser.objects.get(pk=id)
        except CustomUser.DoesNotExist:
            raise NotFound("Пользователя с таким ID не существует.")

        # Удаляем подписку
        subscribe = Subscribe.objects.filter(
            subscriber=subscriber, subscribed_to=subscribed_to)
        if not subscribe.exists():
            raise ParseError("Вы не подписаны на этого пользователя.")

        subscribe.delete()
        return Response(status=HTTP_204_NO_CONTENT)

    @action(
        detail=False, methods=["put", "post"],
        permission_classes=[IsAuthenticated])
    def update_avatar(self, request):
        """
        Обновляет аватарку текущего пользователя.
        """
        user = request.user
        serializer = AvatarSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(
        detail=False, methods=["post"],
        permission_classes=[IsAuthenticated])
    def change_password(self, request):
        """
        Меняет пароль текущего пользователя.
        """
        user = self.request.user
        serializer = ChangePasswordSerializer(data=request.data)
        if serializer.is_valid():
            old_password = serializer.validated_data.get("old_password")
            new_password = serializer.validated_data.get("new_password")

            # Проверяем, что старый пароль верный
            if not user.check_password(old_password):
                raise ValidationError({"old_password": "Неверный пароль."})

            # Меняем пароль
            user.set_password(new_password)
            user.save()

            # Обновляем сессию, чтобы пользователь не разлогинился
            update_session_auth_hash(request, user)

            return Response(
                {"message": "Пароль успешно изменён."},
                status=status.HTTP_200_OK,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
