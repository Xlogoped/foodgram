from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.core.validators import EmailValidator, RegexValidator


class CustomUserManager(BaseUserManager):
    """Кастомный менеджер для модели CustomUser."""

    def create_user(
            self, email, username,
            first_name, last_name, password=None, **extra_fields):
        """
        Создает и сохраняет пользователя с указанными данными.
        """
        if not email:
            raise ValueError("Поле 'email' обязательно для заполнения.")
        if not username:
            raise ValueError("Поле 'username' обязательно для заполнения.")
        if not first_name:
            raise ValueError("Поле 'first_name' обязательно для заполнения.")
        if not last_name:
            raise ValueError("Поле 'last_name' обязательно для заполнения.")

        email = self.normalize_email(email)
        user = self.model(
            email=email, username=username,
            first_name=first_name, last_name=last_name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
            self, email, username,
            first_name, last_name, password=None, **extra_fields):
        """
        Создает и сохраняет суперпользователя с указанными данными.
        """
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError(
                "Суперпользователь должен иметь is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError(
                "Суперпользователь должен иметь is_superuser=True.")

        return self.create_user(
            email, username, first_name,
            last_name, password, **extra_fields)


class CustomUser(AbstractUser):
    """
    Кастомная модель пользователя.

    Использует email для аутентификации вместо username.
    Добавляет дополнительные поля, такие как аватар и подписка.
    """

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ["username", "first_name", "last_name"]

    objects = CustomUserManager()

    email = models.EmailField(
        "Адрес электронной почты",
        max_length=254,
        unique=True,
        validators=[EmailValidator()],
        error_messages={
            "unique": "Такой email уже занят.",
            "blank": "Это поле обязательно для заполнения.",
        },
    )
    username = models.CharField(
        "Уникальное имя пользователя",
        max_length=150,
        unique=True,
        validators=[RegexValidator(regex=r"^[\w.@+-]+\Z")],
        error_messages={
            "unique": "Пользователь с таким username уже существует.",
            "blank": "Это поле обязательно для заполнения.",
        },
    )
    first_name = models.CharField("Имя", max_length=150, blank=False)
    last_name = models.CharField("Фамилия", max_length=150, blank=False)
    is_subscribed = models.BooleanField("Подписаться на автора", default=False)
    avatar = models.ImageField(
        "Аватар",
        upload_to="users/images/", null=True, blank=True)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ("username",)

    def __str__(self):
        """Строковое представление пользователя (используется username)."""
        return self.username


class Subscribe(models.Model):
    subscriber = models.ForeignKey(
        CustomUser,
        related_name='subscriptions',
        on_delete=models.CASCADE,
        verbose_name='Подписчик'
    )
    subscribed_to = models.ForeignKey(
        CustomUser,
        related_name='subscribers',
        on_delete=models.CASCADE,
        verbose_name='Подписывается на'
    )

    class Meta:
        unique_together = ('subscriber', 'subscribed_to')
        verbose_name = 'Подписка'
        verbose_name_plural = 'Подписки'

    def __str__(self):
        return f'{self.subscriber} -> {self.subscribed_to}'



# class CustomUser(AbstractUser):
#     """Модель переопределенного пользователя."""

#     USERNAME_FIELD = 'email'
#     USER_ID_FIELD = 'username'
#     REQUIRED_FIELDS = (
#         'username',
#         'first_name',
#         'last_name',
#         'password'
#     )

#     email = models.EmailField(
#         verbose_name='Адрес электронной почты',
#         help_text=(
#             'Почта должна быть уникальной. '
#             'Поле обязательное. '
#             f'Максимум {MAX_LENGTH_EMAIL} символов.'
#         ),
#         max_length=MAX_LENGTH_EMAIL,
#         validators=(EmailValidator(),),
#         unique=True,
#         blank=False,
#         error_messages={
#             'unique': 'Такой email уже занят.',
#             'blank': 'Это поле обязательно для заполнения.',
#         }
#     )
#     username = models.CharField(
#         verbose_name='Уникальное имя пользователя',
#         help_text=(
#             'Имя пользователя должно быть уникальным. '
#             'Поле обязательное. '
#             f'Максимум {MAX_LENGTH_USERNAME} символов.'
#         ),
#         max_length=MAX_LENGTH_USERNAME,
#         validators=[RegexValidator(
#             regex=REGEX_FIELD_USERNAME,
#             message=(
#                 'Имя пользователя содержит недопустимый символ. '
#                 'Только буквы, цифры и @/./+/-/_.'
#             )
#         )],
#         unique=True,
#         blank=False,
#         error_messages={
#             'unique': 'Пользователь с таким username уже существует.',
#             'blank': 'Это поле обязательно для заполнения.',
#         }
#     )
#     first_name = models.CharField(
#         verbose_name='Имя',
#         help_text=(
#             'Введите своё имя. Поле обязательное. '
#             f'Максимум {MAX_LENGTH_FIRST_NAME} символов.'
#         ),
#         max_length=MAX_LENGTH_FIRST_NAME,
#         blank=False,
#         error_messages={
#             'blank': 'Это поле обязательно для заполнения.',
#         }
#     )
#     last_name = models.CharField(
#         verbose_name='Фамилия',
#         help_text=(
#             'Введите свою фамилию. Поле обязательное. '
#             f'Максимум {MAX_LENGTH_LAST_NAME} символов.'
#         ),
#         max_length=MAX_LENGTH_LAST_NAME,
#         blank=False,
#         error_messages={
#             'blank': 'Это поле обязательно для заполнения.',
#         }
#     )
#     is_subscribed = models.BooleanField(
#         verbose_name='Подписаться на автора',
#         blank=True,
#         default=False,
#     )
#     avatar = models.ImageField(
#         verbose_name='Аватар',
#         help_text=(
#             'Загрузите фото для своего профиля. '
#         ),
#         upload_to='users/images/',
#         null=True,
#         blank=True,
#     )

#     class Meta:
#         verbose_name = 'Пользователь'
#         verbose_name_plural = 'Пользователи'
#         ordering = ('username',)

#     def __str__(self) -> str:
#         return f"""{self.username[:LENGTH_TEXT]}: {self.email[:LENGTH_TEXT]}"""


# class Subscription(models.Model):
#     """Модель подписок пользователей."""

#     user = models.ForeignKey(
#         to=CustomUser,
#         verbose_name='Подписчик',
#         on_delete=models.CASCADE,
#         related_name='follower',
#     )
#     following = models.ForeignKey(
#         to=CustomUser,
#         verbose_name='На кого подписан',
#         on_delete=models.CASCADE,
#         related_name='following',
#     )

#     class Meta:
#         verbose_name = 'Подписка'
#         verbose_name_plural = 'Подписки'
#         ordering = ('user__username',)
#         constraints = [
#             models.CheckConstraint(
#                 check=~Q(user=F('following')),
#                 name='%(app_label)s_%(class)s_prevent_self_follow'
#             ),
#             models.UniqueConstraint(
#                 fields=('user', 'following',),
#                 name='unique_user_following'
#             )
#         ]

#     def __str__(self) -> str:
#         return f'{self.user} подписан на {self.following}'
