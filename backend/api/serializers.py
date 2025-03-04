from django.core.validators import MaxValueValidator, MinValueValidator
from djoser.serializers import UserCreateSerializer, UserSerializer
from rest_framework import serializers
from rest_framework.serializers import ModelSerializer, ValidationError
from rest_framework.validators import UniqueTogetherValidator

from users.models import CustomUser
from recipes.models import (Ingredient, Recipe,
                            RecipeIngredient, Tag,
                            ShoppingCard, FavoriteRecipe)
from .fields import Base64ImageField
from .mixin import SubscriptionMixin
# from .utils import generate_short_url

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

    def get_is_subscribed(self, obj):
        """Определяет, подписан ли текущий пользователь"""
        request = self.context.get('request')
        return self.is_subscribed(request.user, obj) if request else False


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


class SubscriptionSerializer(ModelSerializer, SubscriptionMixin):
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

    def get_is_subscribed(self, obj):
        """Определяет, подписан ли текущий пользователь"""
        request = self.context.get('request')
        return self.is_subscribed(request.user, obj) if request else False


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
                fields=['ingredient', 'recipe']
            )
        ]


class RecipeSerializer(serializers.ModelSerializer):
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
        )

    def _is_related_to_user(self, obj, model):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return model.objects.filter(
                recipe=obj,
                user=request.user
            ).exists()
        return False

    def get_is_favorited(self, obj):
        return self._is_related_to_user(obj, FavoriteRecipe)

    def get_is_in_shopping_cart(self, obj):
        return self._is_related_to_user(obj, ShoppingCard)

    def validate_ingredients(self, data):
        ingredients_data = self.initial_data.get('ingredients', [])
        if not ingredients_data:
            raise serializers.ValidationError({
                'ingredients': 'Добавьте хотя бы один ингредиент!'
            })

        ingredient_ids = []
        for ingredient_data in ingredients_data:
            ingredient_id = ingredient_data.get('id')
            if ingredient_id in ingredient_ids:
                raise serializers.ValidationError({
                    'ingredients': 'Ингредиенты должны быть уникальными!'
                })
            ingredient_ids.append(ingredient_id)

            try:
                Ingredient.objects.get(pk=ingredient_id)
            except Ingredient.DoesNotExist:
                raise serializers.ValidationError({
                    'ingredients': (f'Ингредиент с '
                                    f'id={ingredient_id} не существует!')
                })
            amount = ingredient_data.get('amount', 0)
            if amount < 1:
                raise serializers.ValidationError({
                    'ingredients': ('Значение measurement_unit должно быть '
                                    'больше или равно 1!')
                })
            ingredient_data['measurement_unit'] = amount
        return ingredients_data

    def validate_tags(self, data):
        tags_data = self.initial_data.get('tags', [])
        if not tags_data:
            raise serializers.ValidationError({
                'tags': 'Добавьте хотя бы один тег!'
            })

        tag_ids = []
        for tag_id in tags_data:
            if tag_id in tag_ids:
                raise serializers.ValidationError({
                    'tags': 'Теги должны быть уникальными!'
                })
            tag_ids.append(tag_id)

            try:
                Tag.objects.get(pk=tag_id)
            except Tag.DoesNotExist:
                raise serializers.ValidationError({
                    'tags': f'Тег с id={tag_id} не существует!'
                })
        return tags_data

    def validate(self, data):
        ingredients = self.validate_ingredients(data)
        tags = self.validate_tags(data)
        data['ingredients'] = ingredients
        data['tags'] = tags
        return data

    def create(self, validated_data):
        tags = validated_data.pop('tags')
        ingredients = validated_data.pop('ingredients')
        recipe = Recipe.objects.create(**validated_data)
        recipe.tags.set(tags)
        recipe_ingredients = []
        ingredient_ids = [ingredient['id'] for ingredient in ingredients]
        ingredient_objs = Ingredient.objects.in_bulk(ingredient_ids)
        for ingredient in ingredients:
            ingredient_obj = ingredient_objs.get(ingredient['id'])
            if ingredient_obj:
                recipe_ingredients.append(RecipeIngredient(
                    recipe=recipe,
                    amount=ingredient['amount'],
                    ingredient=ingredient_obj,
                ))

        RecipeIngredient.objects.bulk_create(recipe_ingredients)

        return recipe

    def update(self, instance, validated_data):
        instance.name = validated_data.get('name', instance.name)
        instance.text = validated_data.get('text', instance.text)
        instance.cooking_time = validated_data.get(
            'cooking_time', instance.cooking_time
        )
        if 'ingredients' in validated_data:
            ingredients = self.validate_ingredients(validated_data)
            RecipeIngredient.objects.filter(recipe=instance).delete()
            ingredient_ids = [ingredient['id'] for ingredient in ingredients]
            ingredient_objs = Ingredient.objects.in_bulk(ingredient_ids)
            for ingredient in ingredients:
                ingredient_obj = ingredient_objs.get(ingredient['id'])
                if ingredient_obj:
                    RecipeIngredient.objects.create(
                        recipe=instance,
                        amount=ingredient['amount'],
                        ingredient=ingredient_obj,
                    )
        if 'tags' in validated_data:
            tags = self.validate_tags(validated_data)
            instance.tags.clear()
            for tag_id in tags:
                tag = Tag.objects.get(pk=tag_id)
                instance.tags.add(tag)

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
