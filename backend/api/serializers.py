from django.core.validators import MaxValueValidator, MinValueValidator
from djoser.serializers import UserCreateSerializer, UserSerializer
from rest_framework import serializers
from rest_framework.serializers import ModelSerializer, ValidationError

from users.models import CustomUser
from recipes.models import (Ingredient, Recipe,
                            RecipeIngredient, Tag,
                            ShoppingCard, FavoriteRecipe,
                            RecipeTag)
from .fields import Base64ImageField
from .mixin import SubscriptionMixin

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


class CustomUserSerializer(UserSerializer, SubscriptionMixin):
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

    def get_subscribe_status(self, author):
        """Проверяет подписку пользователя."""
        user = self.context.get('request').user
        return (
            user.is_authenticated
            and user.follower.filter(following=author).exists()
        )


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
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = [
            'id',
            'name',
            'image',
            'cooking_time',
        ]


class SubscriptionSerializer(ModelSerializer, SubscriptionMixin):
    """
    Сериализатор для отображения информации о подписке на пользователя.
    """
    is_subscribed = serializers.SerializerMethodField()
    recipes_count = serializers.ReadOnlyField(source="recipes.count")
    recipes = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = [
            'email',
            'id',
            'username',
            'first_name',
            'last_name',
            'is_subscribed',
            'avatar',
            'recipes',
            'recipes_count',
        ]

    def get_recipes(self, obj):
        """Возвращает список рецептов подписанного автора"""
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return []

        limit = request.query_params.get("recipes_limit")
        recipes = obj.recipes.all()
        if limit:
            try:
                recipes = recipes[:int(limit)]
            except ValueError:
                pass

        return RecipeSubscribeSerializer(
            recipes, many=True, context={"request": request}
        ).data

    def get_is_subscribed(self, obj):
        """Определяет, подписан ли текущий пользователь"""
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        return request.user.subscriptions.filter(subscribed_to=obj).exists()


class GetRecipeIngredientsSerializer(ModelSerializer):
    """Сериализатор получения связи рецепта и ингредиента."""

    id = serializers.ReadOnlyField(source='ingredient.id')
    name = serializers.ReadOnlyField(source='ingredient.name')
    measurement_unit = serializers.ReadOnlyField(
        source='ingredient.measurement_unit')

    class Meta:
        model = RecipeIngredient
        fields = (
            'id',
            'name',
            'measurement_unit',
            'amount'
        )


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

    id = serializers.PrimaryKeyRelatedField(
        queryset=Ingredient.objects.all(),
        source='ingredient'
    )
    amount = serializers.IntegerField(
        validators=[
            MaxValueValidator(1500),
            MinValueValidator(1)
        ]
    )

    class Meta:
        model = RecipeIngredient
        fields = (
            'id',
            'amount'
        )


class GetRecipeSerializer(ModelSerializer):
    """Сериализатор получения полной информации Рецепта."""

    tags = TagSerializer(
        many=True,
        read_only=True
    )
    author = UserSerializer(
        read_only=True
    )
    ingredients = GetRecipeIngredientsSerializer(
        many=True,
        source='recipe_ingredients'
    )
    is_favorited = serializers.SerializerMethodField(
        method_name='get_is_favorited'
    )
    is_in_shopping_cart = serializers.SerializerMethodField(
        method_name='get_is_in_shopping_cart'
    )
    is_subscribed = serializers.SerializerMethodField(
        method_name="get_is_subscribed")
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = (
            'id',
            'tags',
            'author',
            'ingredients',
            'is_favorited',
            'is_in_shopping_cart',
            'is_subscribed',
            'name',
            'image',
            'text',
            'cooking_time',
        )

    def check_is_favorited_or_in_shopping_list(self, obj, related_name):
        """Проверяет, есть ли рецепт в избранном или в списке покупок."""
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return False

        return getattr(request.user, related_name).filter(recipe=obj).exists()

    def get_is_favorited(self, obj):
        return self.check_is_favorited_or_in_shopping_list(obj, "favorites")

    def get_is_in_shopping_cart(self, obj):
        return self.check_is_favorited_or_in_shopping_list(
            obj, "shopping_lists")

    def get_is_subscribed(self, obj):
        """Определяет, подписан ли текущий пользователь на автора рецепта."""
        request = self.context.get("request")

        if not request or not request.user.is_authenticated:
            return False

        return request.user.subscriptions.filter(
            subscribed_to=obj.author).exists()


class RecipeSerializer(serializers.ModelSerializer):
    """
    Сериализатор для рецептов.
    Включает информацию об ингредиентах, тегах, авторе, а также
    поля для проверки, добавлен ли рецепт в избранное или список покупок.
    """

    tags = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Tag.objects.all()
    )
    ingredients = RecipeIngredientSerializer(
        many=True,
        source='recipes_ingredients'
    )
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = (
            'ingredients',
            'tags',
            'image',
            'name',
            'text',
            'cooking_time',
        )

    def validate(self, data):
        tags = data.get('tags')
        ingredients = data.get('recipes_ingredients')
        if not tags:
            raise ValidationError(
                'Отсутствует обязательное поле tags.'
            )
        if not ingredients:
            raise ValidationError(
                'Отсутствует обязательное поле ingredients.'
            )

        ingredients_length = len(ingredients)
        if not ingredients_length:
            raise ValidationError('Не может быть пустым.')
        ingredients_id = [
            ingredient['ingredient'].id for ingredient in ingredients
        ]
        if len(set(ingredients_id)) != ingredients_length:
            raise ValidationError(
                'Данные должны быть уникальными.'
            )
        tags_length = len(tags)
        if not tags_length:
            raise ValidationError('Не может быть пустым.')
        if len(set(tags)) != tags_length:
            raise ValidationError(
                'Данные должны быть уникальными.'
            )

        return data

    def validate_image(self, value):
        if value:
            return value
        raise ValidationError(
            'Не может быть пустым.'
        )

    def add_ingredients(self, model, recipe, ingredients):
        model.objects.bulk_create(
            (
                model(
                    recipe=recipe,
                    ingredient=ingredient['ingredient'],
                    amount=ingredient['amount']
                )
                for ingredient in ingredients
            )
        )

    def create(self, validated_data):
        tags = validated_data.pop('tags')
        ingredients = validated_data.pop('recipes_ingredients')
        user = self.context.get('request').user
        recipe = Recipe.objects.create(**validated_data, author=user)
        self.add_ingredients(RecipeIngredient, recipe, ingredients)
        recipe.tags.set(tags)
        return recipe

    def update(self, instance, validated_data):
        tags = validated_data.pop('tags')
        ingredients = validated_data.pop('recipes_ingredients')
        recipes_ingredients = RecipeIngredient.objects.filter(recipe=instance)
        recipe_tags = RecipeTag.objects.filter(recipe=instance)
        recipe_tags.delete()
        recipes_ingredients.delete()
        instance.tags.set(tags)
        self.add_ingredients(RecipeIngredient, instance, ingredients)

        return super().update(instance, validated_data)

    def to_representation(self, instance):
        return GetRecipeSerializer(
            instance,
            context={'request': self.context.get('request')}
        ).data


class RecipeFavoriteSerializer(serializers.ModelSerializer):
    """
    Сериализатор для краткого отображения рецепта в избранном.
    """
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = (
            'id',
            'name',
            'image',
            'cooking_time',
        )


class ShoppingCardRecipeSerializer(ModelSerializer):
    """Добавления рецептов в список покупок."""

    class Meta:
        model = ShoppingCard
        fields = ('user', 'recipe')
        extra_kwargs = {
            'user': {'write_only': True},
            'recipe': {'write_only': True},
        }

    def validate(self, data):
        """
        Проверяет, не добавлен ли рецепт уже в список покупок.
        """
        user = data['user']
        recipe = data['recipe']
        if ShoppingCard.objects.filter(user=user, recipe=recipe).exists():
            raise ValidationError(
                f' "{recipe.name}" уже добавлен в список покупок.'
            )
        return data

    def get_shopping_data(self, instance):
        """
        Возвращает данные.
        """
        return RecipeFavoriteSerializer(
            instance.recipe,
            context={'request': self.context.get('request')}).data


class FavoriteRecipeSerializer(ModelSerializer):
    """Добавления рецептов в избранное."""

    class Meta:
        model = FavoriteRecipe
        fields = ('user', 'recipe')
        extra_kwargs = {
            'user': {'write_only': True},
            'recipe': {'write_only': True},
        }

    def validate(self, data):
        """
        Проверяет, не добавлен ли рецепт уже в избранное.
        """
        user = data['user']
        recipe = data['recipe']
        if FavoriteRecipe.objects.filter(user=user, recipe=recipe).exists():
            raise ValidationError(
                f'Рецепт "{recipe.name}" уже добавлен в избранное.'
            )
        return data

    def get_recipe_data(self, instance):
        """
        Возвращает данные.
        """
        return RecipeFavoriteSerializer(
            instance.recipe).data
