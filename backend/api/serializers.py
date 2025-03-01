from django.core.validators import MinValueValidator, MaxValueValidator
from djoser.serializers import UserCreateSerializer, UserSerializer
from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
from rest_framework.serializers import (ModelSerializer, ValidationError)

from recipes.models import (FavoriteRecipe, Ingredient, Recipe,
                            RecipeIngredient, ShoppingCard, Tag)
from users.models import CustomUser, Subscribe
from .utils import generate_short_url
from .fields import Base64ImageField

MIN_PASSWORD = 8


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
        user = self.context['request'].user
        if user.is_authenticated:
            return Subscribe.objects.filter(
                subscriber=user,
                subscribed_to=obj
            ).exists()
        return False


class ChangePasswordSerializer(serializers.Serializer):
    """
    Сериализатор для смены пароля пользователя.
    """
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True)

    def validate_new_password(self, value):
        if len(value) < MIN_PASSWORD:
            raise ValidationError(
                "Пароль должен содержать минимум 8 символов.")
        return value

    def validate_old_password(self, value):
        """
        Проверяет, что старый пароль верный.
        """
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Неверный пароль.")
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
        Возвращает список рецептов пользователя с учетом лимита.
        """
        queryset = Recipe.objects.filter(author=obj.id)
        recipes_limit = self.context.get('recipes_limit', None)
        if recipes_limit is not None:
            queryset = queryset[:int(recipes_limit)]
        return RecipeSubscribeSerializer(queryset, many=True).data

    def get_recipes_count(self, obj):
        """
        Возвращает количество рецептов пользователя.
        """
        return Recipe.objects.filter(author=obj.id).count()

    @staticmethod
    def _check_is_subscribed(user, author: CustomUser) -> bool:
        """
        Вспомогательный метод для проверки подписки.
        """
        if user.is_authenticated:
            return Subscribe.objects.filter(
                subscriber=user,
                subscribed_to=author
            ).exists()
        return False

    def get_is_subscribed(self, obj):
        """
        Проверяет, подписан ли текущий пользователь на данного пользователя.
        """
        request = self.context.get('request', None)
        if request is not None:
            return self._check_is_subscribed(request.user, obj)
        return False


class TagSerializer(serializers.ModelSerializer):
    """
    Сериализатор для тегов.
    """

    class Meta:
        model = Tag
        fields = ('id', 'name', 'slug')


class IngredientSerializer(serializers.ModelSerializer):
    """
    Сериализатор для ингредиентов.
    """

    class Meta:
        model = Ingredient
        fields = ('id', 'name', 'measurement_unit')


class RecipeIngredientSerializer(serializers.ModelSerializer):
    """
    Сериализатор для связи рецепта и ингредиента.
    """

    id = serializers.ReadOnlyField(
        source='ingredient.id',
        read_only=True
    )
    name = serializers.ReadOnlyField(
        source='ingredient.name',
        read_only=True
    )
    measurement_unit = serializers.ReadOnlyField(
        source='ingredient.measurement_unit',
        read_only=True
    )

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')
        validators = [
            UniqueTogetherValidator(
                queryset=RecipeIngredient.objects.all(),
                fields=['ingredient', 'recipes']
            )
        ]


class RecipeSerializer(serializers.ModelSerializer):
    """
    Сериализатор для рецептов.
    Включает информацию об ингредиентах, тегах, авторе, а также
    поля для проверки, добавлен ли рецепт в избранное или список покупок.
    """

    ingredients = RecipeIngredientSerializer(
        many=True,
        source='recipe_ingredients',
        read_only=True
    )
    author = CustomUserSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    is_favorited = serializers.SerializerMethodField()
    is_in_shopping_cart = serializers.SerializerMethodField()
    image = Base64ImageField(
        required=True,
        allow_null=True,
    )
    cooking_time = serializers.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(999)]
    )
    short_url = serializers.SerializerMethodField()

    class Meta:
        model = Recipe
        fields = (
            'id',
            'tags',
            'author',
            'ingredients',
            'is_favorited',
            'is_in_shopping_cart',
            'name',
            'image',
            'text',
            'cooking_time',
            'short_url',
        )

    def _is_related_to_user(self, obj, model):
        """
        Вспомогательный метод для проверки, связан ли рецепт с пользователем
        через указанную модель (например, избранное или список покупок).
        """
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return model.objects.filter(
                recipe=obj,
                user=request.user
            ).exists()
        return False

    def get_is_favorited(self, obj):
        """ Проверяет, добавлен ли рецепт в избранное пользователем. """
        return self._is_related_to_user(obj, FavoriteRecipe)

    def get_is_in_shopping_cart(self, obj):
        """ Проверяет, добавлен ли рецепт в список покупок пользователем. """
        return self._is_related_to_user(obj, ShoppingCard)

    def get_short_url(self, obj):
        """ Генерирует короткую ссылку для рецепта на лету. """
        return generate_short_url(obj.id)

    def validate_ingredients(self, ingredients_data: list) -> list:
        """
        Валидирует список ингредиентов.
        Оптимизировано для предотвращения лишних запросов в БД.
        """
        if not ingredients_data:
            raise serializers.ValidationError({
                'ingredients': 'Добавьте хотя бы один ингредиент!'
            })

        ingredient_ids = [ingredient['id'] for ingredient in ingredients_data]
        ingredients = Ingredient.objects.filter(id__in=ingredient_ids)

        # Словарь для быстрого доступа к ингредиентам по их ID
        ingredients_by_id = {
            ingredient.id: ingredient for ingredient in ingredients}
        ingredient_ids_set = set(ingredient_ids)

        # Проверка, что все ингредиенты существуют
        if len(ingredients_by_id) != len(ingredient_ids_set):
            raise serializers.ValidationError({
                'ingredients': 'Некоторые ингредиенты не существуют!'
            })

        seen_ingredient_ids = set()
        for ingredient_data in ingredients_data:
            ingredient_id = ingredient_data.get('id')

            # Проверка на уникальность ингредиентов
            if ingredient_id in seen_ingredient_ids:
                raise serializers.ValidationError({
                    'ingredients': 'Ингредиенты должны быть уникальными!'
                })
            seen_ingredient_ids.add(ingredient_id)

            # Валидация количества ингредиента
            amount = ingredient_data.get('amount')
            try:
                amount = int(amount)
            except (ValueError, TypeError):
                raise serializers.ValidationError({
                    'ingredients': 'Количество должно быть числом!'
                })
            if amount < 1:
                raise serializers.ValidationError({
                    'ingredients': 'Количество должно быть больше или равно 1!'
                })

            # Добавляем объект ингредиента в данные
            ingredient_data['ingredient_obj'] = ingredients_by_id[
                ingredient_id]

        return ingredients_data

    def validate_tags(self, tags_data: list) -> list:
        """
        Валидирует список тегов.
        """
        if not tags_data:
            raise serializers.ValidationError({
                'tags': 'Добавьте хотя бы один тег!'
            })

        tag_ids = set(tags_data)
        tags = Tag.objects.filter(id__in=tag_ids)

        # Словарь для быстрого доступа к тегам по их ID
        tags_by_id = {tag.id: tag for tag in tags}

        # Проверка, что все теги существуют
        if len(tags_by_id) != len(tag_ids):
            raise serializers.ValidationError({
                'tags': 'Некоторые теги не существуют!'
            })

        return list(tags_by_id.keys())

    def create_recipe_ingredients(self, recipe, ingredients):
        """ Создаёт связь рецепта с ингредиентами """
        recipe_ingredients = []
        for ingredient_data in ingredients:
            ingredient_obj = ingredient_data['ingredient_obj']
            amount = ingredient_data.get('amount')
            recipe_ingredients.append(RecipeIngredient(
                recipe=recipe,
                amount=amount,
                ingredient=ingredient_obj,
            ))
        RecipeIngredient.objects.bulk_create(recipe_ingredients)

    def create(self, validated_data):
        """ Создает новый рецепт на основе валидированных данных. """
        tags = validated_data.pop('tags')
        ingredients = validated_data.pop('ingredients')

        recipe = Recipe.objects.create(**validated_data)
        recipe.tags.set(tags)

        self.create_recipe_ingredients(recipe, ingredients)
        return recipe

    def update(self, instance, validated_data):
        """ Обновляет существующий рецепт на основе валидированных данных. """
        instance = super().update(instance, validated_data)

        if 'ingredients' in validated_data:
            ingredients = validated_data.pop('ingredients')
            RecipeIngredient.objects.filter(recipe=instance).delete()
            self.create_recipe_ingredients(instance, ingredients)

        if 'tags' in validated_data:
            tags = validated_data.pop('tags')
            instance.tags.set(tags)

        instance.save()
        return instance


class RecipeFavoriteSerializer(serializers.ModelSerializer):
    """
    Сериализатор для краткого отображения рецепта в избранном.
    """

    class Meta:
        model = Recipe
        fields = (
            'id',
            'name',
            'image',
            'cooking_time',
        )
