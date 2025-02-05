from django.utils import timezone
from rest_framework import serializers, validators
from rest_framework.validators import UniqueValidator
from rest_framework_simplejwt.tokens import RefreshToken
from drf_extra_fields.fields import Base64ImageField

from recipes.config import (MAX_LENGTH_CODE, MAX_LENGTH_EMAIL,
                            MAX_LENGTH_USERNAME, REGEX_FIELD_USERNAME)
from recipes.models import (
    CustomUser,
    Tag,
    Ingredient,
    Recipe,
    RecipeIngredient,
    Favorite,
    ShoppingList,
    Subscription)
from .mixins import (UniqueEntryMixin, SelfReferenceMixin)


class RegistrationSerializer(serializers.ModelSerializer):
    """
    Сериализатор для регистрации пользователя.
    """
    username = serializers.RegexField(
        regex=REGEX_FIELD_USERNAME,
        max_length=MAX_LENGTH_USERNAME,
        required=True,
        validators=[UniqueValidator(queryset=CustomUser.objects.all())],
        help_text='Имя пользователя. Только буквы, цифры и символы @/./+/-/_.'
    )
    email = serializers.EmailField(
        max_length=MAX_LENGTH_EMAIL,
        required=True,
        validators=[UniqueValidator(queryset=CustomUser.objects.all())],
        help_text='Укажите корректный email.'
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text='Введите пароль.'
    )

    def create(self, validated_data):
        """Создание нового пользователя с хешированным паролем."""
        user = CustomUser.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        return user

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'first_name', 'last_name', 'email')


class TokenSerializer(serializers.Serializer):
    """
    Сериализатор для получения JWT-токена через djoser.
    """
    username = serializers.RegexField(
        regex=REGEX_FIELD_USERNAME,
        max_length=MAX_LENGTH_USERNAME,
        required=True
    )
    confirmation_code = serializers.CharField(
        max_length=MAX_LENGTH_CODE,
        required=True
    )


class CustomUserSerializer(serializers.ModelSerializer):
    """
    Сериализатор для модели пользователя.
    """
    is_subscribed = serializers.SerializerMethodField()

    def get_is_subscribed(self, obj):
        """Проверяем, подписан ли текущий пользователь на данного автора."""
        user = self.context.get('request').user
        if user.is_anonymous or (user == obj):
            return False
        return Subscription.objects.filter(user=user, author=obj).exists()

    class Meta:
        model = CustomUser
        fields = (
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'avatar',
            'is_subscribed')
        extra_kwargs = {
            'avatar': {
                'read_only': True,
                'help_text': 'Формат JPG/PNG. Максимальный размер: 5 МБ.',
            }
        }


class UserAvatarSerializer(serializers.ModelSerializer):
    """
    Сериализатор для изменения аватара.
    """
    avatar = Base64ImageField(max_length=None, use_url=True)

    class Meta:
        model = CustomUser
        fields = ('avatar',)
        extra_kwargs = {
            'avatar': {
                'help_text': 'Формат JPG/PNG. Максимальный размер: 5 МБ.',
            }
        }

    def validate_avatar(self, value):
        """Проверяем размер файла."""
        if value.size > 5 * 1024 * 1024:  # 5 МБ
            raise serializers.ValidationError('Максимальный размер: 5 МБ.')
        return value


class TagSerializer(serializers.ModelSerializer):
    """
    Сериализатор для модели тега.
    """
    class Meta:
        model = Tag
        fields = ('id', 'name', 'color', 'slug')


class IngredientSerializer(serializers.ModelSerializer):
    """
    Сериализатор для модели ингредиента.
    """
    class Meta:
        model = Ingredient
        fields = ('id', 'name', 'measurement_unit')


class RecipeIngredientSerializer(serializers.ModelSerializer):
    """
    Сериализатор для связи ингредиента и рецепта.
    """
    id = serializers.PrimaryKeyRelatedField(queryset=Ingredient.objects.all())
    name = serializers.ReadOnlyField(source='ingredient.name')
    measurement_unit = serializers.ReadOnlyField(
        source='ingredient.measurement_unit')

    class Meta:
        model = RecipeIngredient
        fields = ('id', 'name', 'measurement_unit', 'amount')


class RecipeSerializer(serializers.ModelSerializer):
    """
    Сериализатор для отображения рецептов.
    """
    ingredients = RecipeIngredientSerializer(
        many=True,
        source='recipeingredient_set')
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = (
            'id',
            'ingredients',
            'tags', 'image',
            'name',
            'text',
            'cooking_time'
        )


class CreateRecipeSerializer(serializers.ModelSerializer):
    """
    Сериализатор для создания и обновления рецептов.
    """
    ingredients = RecipeIngredientSerializer(many=True)
    image = Base64ImageField()

    class Meta:
        model = Recipe
        fields = (
            'ingredients',
            'tags',
            'image',
            'name',
            'text',
            'cooking_time')

    def validate_ingredients(self, value):
        """Проверяем ингредиенты на дублирование."""
        if not value:
            raise serializers.ValidationError(
                'Добавьте хотя бы один ингредиент.')
        ingredient_ids = [item['id'] for item in value]
        if len(ingredient_ids) != len(set(ingredient_ids)):
            raise serializers.ValidationError(
                'Ингредиенты не должны повторяться.')
        return value

    def create(self, validated_data):
        """Создаём рецепт с ингредиентами."""
        ingredients = validated_data.pop('ingredients')
        recipe = Recipe.objects.create(**validated_data)
        for ingredient in ingredients:
            RecipeIngredient.objects.create(
                recipe=recipe,
                ingredient=ingredient['id'],
                amount=ingredient['amount']
            )
        return recipe

    def update(self, instance, validated_data):
        """Обновляем рецепт и его ингредиенты."""
        ingredients = validated_data.pop('ingredients', None)
        instance = super().update(instance, validated_data)
        if ingredients is not None:
            instance.recipeingredient_set.all().delete()
            for ingredient in ingredients:
                RecipeIngredient.objects.create(
                    recipe=instance,
                    ingredient=ingredient['id'],
                    amount=ingredient['amount']
                )
        return instance

    def to_representation(self, instance):
        """Возвращаем данные рецепта после создания/обновления."""
        return RecipeSerializer(instance, context=self.context).data


class FavoriteSerializer(UniqueEntryMixin, serializers.ModelSerializer):
    """
    Сериализатор для избранных рецептов.
    """
    class Meta:
        model = Favorite
        fields = ('id', 'user', 'recipe')
        extra_kwargs = {'user': {'read_only': True}}

    def validate(self, data):
        """Запрещаем добавлять один рецепт дважды в избранное."""
        return self.validate_unique_entry(
            Favorite,
            'recipe', 'Этот рецепт уже в избранном.')


class ShoppingListSerializer(UniqueEntryMixin, serializers.ModelSerializer):
    """
    Сериализатор для списка покупок.
    """
    class Meta:
        model = ShoppingList
        fields = ('id', 'user', 'recipe')
        extra_kwargs = {'user': {'read_only': True}}

    def validate(self, data):
        """Запрещаем добавлять один рецепт дважды в список покупок."""
        return self.validate_unique_entry(
            ShoppingList,
            'recipe',
            'Этот рецепт уже в списке покупок.')


class SubscriptionSerializer(
    UniqueEntryMixin,
    SelfReferenceMixin,
    serializers.ModelSerializer):
    """
    Сериализатор для подписок.
    """
    class Meta:
        model = Subscription
        fields = ('id', 'user', 'author')
        extra_kwargs = {'user': {'read_only': True}}

    def validate(self, data):
        """Запрещаем подписываться на самого себя и дублировать подписки."""
        self.validate_self_reference(
            'author', 'Нельзя подписаться на самого себя.')
        return self.validate_unique_entry(
            Subscription,
            'author', 'Вы уже подписаны на этого автора.')
