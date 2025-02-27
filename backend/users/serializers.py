import base64
from django.core.files.base import ContentFile
from djoser.serializers import UserCreateSerializer, UserSerializer
from rest_framework import serializers
from rest_framework.serializers import (ModelSerializer, ValidationError)
from recipes.models import Recipe
from .models import CustomUser, Subscribe


class Base64ImageField(serializers.ImageField):
    """
    Кастомное поле для обработки изображений, закодированных в base64.
    Преобразует base64-строку в файл изображения.
    """

    def to_internal_value(self, data):

        if isinstance(data, str) and data.startswith('data:image'):
            format, imgstr = data.split(';base64,')
            ext = format.split('/')[-1]
            data = ContentFile(base64.b64decode(imgstr), name='temp.' + ext)
        return super().to_internal_value(data)


class AvatarSerializer(serializers.ModelSerializer):
    """
    Сериализатор для обновления аватарки пользователя.
    """
    avatar = Base64ImageField(required=False, allow_null=True)

    class Meta:
        model = CustomUser
        fields = ['avatar']

    def update(self, instance, validated_data):
        """
        Обновляет аватарку пользователя.
        """
        instance.avatar = validated_data.get('avatar', instance.avatar)
        instance.save()
        return instance


class CustomUserCreateSerializer(UserCreateSerializer):
    """
    Сериализатор для создания пользователя.
    Наследуется от UserCreateSerializer из Djoser.
    """

    class Meta(UserCreateSerializer.Meta):
        model = CustomUser
        fields = [
            'email',
            'id',
            'username',
            'first_name',
            'last_name',
            'password'
        ]
        write_only_fields = ('password',)


class CustomUserSerializer(UserSerializer):
    """
    Сериализатор для отображения информации о пользователе.
    Добавляет поле is_subscribed для проверки подписки на пользователя.
    """
    is_subscribed = serializers.SerializerMethodField()
    avatar = Base64ImageField(required=False, allow_null=True)

    class Meta(UserSerializer.Meta):
        model = CustomUser
        fields = [
            'email',
            'id',
            'username',
            'first_name',
            'last_name',
            'is_subscribed',
            'avatar',
        ]

    def get_is_subscribed(self, obj):
        """
        Проверяет, подписан ли текущий пользователь на данного пользователя.
        """
        if self.context['request'].user.is_authenticated:
            if self.context['request'].path == '/users/me':
                return False
            else:
                subscribed = Subscribe.objects.filter(
                    subscriber=self.context['request'].user,
                    subscribed_to=obj
                )
                return subscribed.exists()
        else:
            return False


class ChangePasswordSerializer(serializers.Serializer):
    """
    Сериализатор для смены пароля пользователя.
    """
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate_new_password(self, value):
        if len(value) < 8:
            raise ValidationError(
                "Пароль должен содержать минимум 8 символов.")
        return value


class RecipeSubscribeSerializer(ModelSerializer):
    """
    Сериализатор для отображения краткой информации о рецепте.
    Используется в подписках.
    """
    image = Base64ImageField(required=False, allow_null=True)

    class Meta:
        model = Recipe
        fields = [
            'id',
            'name',
            'image',
            'cooking_time',
        ]


class SubscriptionSerializer(ModelSerializer):
    """
    Сериализатор для отображения информации о подписке на пользователя.
    Включает список рецептов и их количество.
    """
    recipes = serializers.SerializerMethodField()
    recipes_count = serializers.SerializerMethodField()
    is_subscribed = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = [
            'email',
            'id',
            'username',
            'first_name',
            'last_name',
            'is_subscribed',
            'recipes',
            'recipes_count',
        ]

    def get_recipes(self, obj):
        """
        Возвращает список рецептов пользователя с учетом лимита
        """
        queryset = Recipe.objects.filter(author=obj.id)
        recipes_limit = self.context.get('recipes_limit', None)
        if recipes_limit is not None:
            return RecipeSubscribeSerializer(
                queryset[:int(recipes_limit)],
                many=True
            ).data
        return RecipeSubscribeSerializer(queryset, many=True).data

    def get_recipes_count(self, obj):
        """
        Возвращает количество рецептов пользователя.
        """
        return Recipe.objects.filter(author=obj.id).count()

    def get_is_subscribed(self, obj):
        """
        Проверяет, подписан ли текущий пользователь на данного пользователя.
        """
        request = self.context.get('request', None)
        if request is not None:
            return Subscribe.objects.filter(
                subscriber=request.user,
                subscribed_to=obj.id
            ).exists()
        return False
