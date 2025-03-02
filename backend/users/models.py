from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import EmailValidator, RegexValidator
from django.db import models
from django.db.models import UniqueConstraint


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

        if not extra_fields.get("is_staff"):
            raise ValueError(
                "Суперпользователь должен иметь is_staff=True."
            )
        if not extra_fields.get("is_superuser"):
            raise ValueError(
                "Суперпользователь должен иметь is_superuser=True."
            )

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
        verbose_name = 'Подписка'
        verbose_name_plural = 'Подписки'
        constraints = [
            UniqueConstraint(
                fields=['subscriber', 'subscribed_to'],
                name='unique_subscription'
            )
        ]

    def __str__(self):
        return f'{self.subscriber} -> {self.subscribed_to}'
