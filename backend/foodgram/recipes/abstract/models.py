# from django.core.validators import (RegexValidator)
# from django.db import models

# from reviews.config import (
#     LENGTH_TEXT,
#     MAX_LENGTH_SLUG_FIELD,
#     MAX_LENGTH_NAME_FIELD,
#     REGEX_FIELD_CATEGORY
# )


# class PubDateTextAbstractModel(models.Model):
#     """Абстрактная модель. Добвляет текст и дату публикации."""

#     text = models.TextField(
#         verbose_name='Текст'
#     )
#     pub_date = models.DateTimeField(
#         verbose_name='Дата публикации',
#         auto_now_add=True
#     )

#     class Meta:
#         abstract = True
#         ordering = ('-pub_date',)

#     def __str__(self):
#         return f"""{self.text[:LENGTH_TEXT]}..."""


# class NameSlugAbstractModel(models.Model):
#     """Абстрактная модель. Добвляет название и идентификатор slug."""

#     name = models.CharField(
#         verbose_name='Название',
#         max_length=MAX_LENGTH_NAME_FIELD
#     )

#     slug = models.SlugField(
#         verbose_name='Идентификатор slug',
#         help_text=(
#             'Идентификатор страницы для URL; '
#             'разрешены символы латиницы, цифры, дефис и подчёркивание.'
#         ),
#         max_length=MAX_LENGTH_SLUG_FIELD,
#         unique=True,
#         validators=[RegexValidator(
#             regex=REGEX_FIELD_CATEGORY,
#             message='Идентификатор содержит недопустимый символ.'
#         )]
#     )

#     class Meta:
#         abstract = True
#         ordering = ('name', 'slug',)

#     def __str__(self):
#         return f"""{self.name[:LENGTH_TEXT]}..."""
