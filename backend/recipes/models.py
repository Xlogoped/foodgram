from django.core.validators import (MaxLengthValidator, MaxValueValidator,
                                    MinLengthValidator, MinValueValidator,
                                    RegexValidator)
from django.db import models
from django.db.models import UniqueConstraint

from users.models import CustomUser


class Tag(models.Model):
    name = models.CharField(
        max_length=35,
        validators=[MinLengthValidator(1), MaxLengthValidator(200)],
        verbose_name='Имя тега'
    )
    slug = models.SlugField(
        max_length=200,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[-a-zA-Z0-9_]+$',
                message='Символы латиницы, цифры,/ дефис и подчёркивание.',
            )],
    )

    class Meta:
        verbose_name = 'Тег'
        verbose_name_plural = 'Теги'

    def __str__(self):
        return self.name


class Ingredient(models.Model):
    name = models.CharField(
        max_length=200,
        verbose_name='Название ингредиента'
    )
    measurement_unit = models.CharField(
        max_length=200,
        verbose_name='Единицы измерения'
    )

    class Meta:
        verbose_name = 'Ингредиент'
        verbose_name_plural = 'Ингредиенты'
        ordering = ('name',)

        constraints = (
            models.UniqueConstraint(
                fields=('name', 'measurement_unit',),
                name='unique_name_measurement_unit'
            ),
        )

    def __str__(self) -> str:
        return f"""{self.name}, {self.measurement_unit}"""


class Recipe(models.Model):
    author = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        verbose_name='Автор рецепта'
    )
    name = models.CharField(max_length=200, verbose_name='Назнвание рецепта')
    image = models.ImageField(
        null=True,
        upload_to='recipes/images/',
        default=None,
        blank=True,
        verbose_name='Картинка',

    )
    text = models.TextField(verbose_name='Описание')
    cooking_time = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(220)],
        verbose_name='Время приготовления'
    )
    tags = models.ManyToManyField(Tag, verbose_name='Теги')
    ingredients = models.ManyToManyField(
        Ingredient,
        through='RecipeIngredient'
    )
    short_link = models.CharField(
        verbose_name='Короткий URL',
        max_length=260,
        blank=True,
    )

    class Meta:
        default_related_name = 'recipes'
        verbose_name = 'Рецепт'
        verbose_name_plural = 'Рецепты'
        ordering = ['-id']

    def __str__(self):
        return self.name


class RecipeIngredient(models.Model):
    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        verbose_name='Рецепт',
        related_name='recipe_ingredients'
    )
    ingredient = models.ForeignKey(
        Ingredient,
        on_delete=models.CASCADE,
        verbose_name='Ингредиент',
        related_name='recipe_ingredients'
    )
    amount = models.IntegerField(verbose_name='Количество')

    class Meta:
        verbose_name = 'Ингредиент для рецепта'
        verbose_name_plural = 'Ингредиенты для рецепта'
        constraints = [
            UniqueConstraint(
                fields=['recipe', 'ingredient'],
                name='unique_recipe_ingredient'
            )
        ]

    def __str__(self):
        return f'{self.recipe}, {self.ingredient}'


class FavouriteAndShopping(models.Model):
    """Модель для избранных рецептов и списка покупок."""

    user = models.ForeignKey(
        CustomUser,
        verbose_name='Пользователь',
        on_delete=models.CASCADE
    )
    recipe = models.ForeignKey(
        to=Recipe,
        verbose_name='Избранный рецепт',
        on_delete=models.CASCADE
    )

    class Meta:
        abstract = True
        ordering = ('user',)


class FavoriteRecipe(FavouriteAndShopping):
    """Модель для избранных рецептов."""

    class Meta(FavouriteAndShopping.Meta):
        default_related_name = 'favorites'
        verbose_name = 'Избранный рецепт'
        verbose_name_plural = 'Избранные рецепты'
        constraints = (
            models.UniqueConstraint(
                fields=('user', 'recipe'),
                name='unique_favourite_recipe',
            ),
        )

    def __str__(self) -> str:
        return (
            f'{self.user}, {self.recipe}'
        )


class ShoppingCard(FavouriteAndShopping):
    """Модель для хранения списка покупок."""

    class Meta(FavouriteAndShopping.Meta):
        default_related_name = 'shopping_lists'
        verbose_name = 'Список покупок'
        verbose_name_plural = 'Списки покупок'
        constraints = (
            models.UniqueConstraint(
                fields=('user', 'recipe'),
                name='unique_shopping_list_user',
            ),
        )

    def __str__(self) -> str:
        return (
            f'{self.user}, {self.recipe}'
        )


class RecipeTag(models.Model):
    """Модель для связи рецепта и тега."""

    recipe = models.ForeignKey(
        to=Recipe,
        verbose_name='Рецепт',
        on_delete=models.CASCADE,
    )
    tag = models.ForeignKey(
        to=Tag,
        verbose_name='Тег',
        on_delete=models.CASCADE,
    )

    class Meta:
        default_related_name = 'recipe_tags'
        verbose_name = 'Рецепт и тег'
        verbose_name_plural = 'Рецепт и тег'
        ordering = ('recipe',)
        constraints = (
            models.UniqueConstraint(
                fields=('recipe', 'tag',),
                name='unique_recipe_tag',
            ),
        )

    def __str__(self) -> str:
        return (
            f'{self.recipe}, {self.tag}.'
        )
