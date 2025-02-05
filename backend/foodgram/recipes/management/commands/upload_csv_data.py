import csv
import os

from django.core.management import BaseCommand
from django.db import IntegrityError
from reviews.models import (BondGenreAndTitle, Category, Comment, CustomUser,
                            Genre, Review, Title)

from api_yamdb.settings import CSV_FILES_DIR

FILES_FOR_MODELS = {
    'category': Category,
    'genre': Genre,
    'titles': Title,
    'genre_title': BondGenreAndTitle,
    'users': CustomUser,
    'review': Review,
    'comments': Comment,
}

FIELDS = {
    'category': ('category', Category),
    'title_id': ('title', Title),
    'genre_id': ('genre', Genre),
    'author': ('author', CustomUser),
    'review_id': ('review', Review),
}


def open_csv_file(file_name):
    """Открывает и читает файлы .csv."""
    csv_file = file_name + '.csv'
    csv_path = os.path.join(CSV_FILES_DIR, csv_file)
    try:
        with (open(csv_path, encoding='utf-8')) as file:
            return list(csv.reader(file))
    except FileNotFoundError:
        print(f'Файл: "{csv_file}" - не найден.')
        return


def change_foreign_values(data_csv):
    """Изменяет значения."""
    data_csv_copy = data_csv.copy()

    for field_key, field_value in data_csv.items():
        if field_key in FIELDS.keys():
            field_key_0 = FIELDS[field_key][0]
            data_csv_copy[field_key_0] = FIELDS[field_key][1].objects.get(
                pk=field_value
            )
    return data_csv_copy


def load_csv_file(file_name, class_name):
    """Осуществляет загрузку файлов .csv."""
    table_not_loaded = (
        f'Таблица: "{class_name.__qualname__}" - не загрузилась.\n'
    )
    table_loaded = (
        f'Таблица: "{class_name.__qualname__}" - загрузилась.\n'
    )

    data = open_csv_file(file_name)
    rows = data[1:]

    for row in rows:
        data_csv = dict(zip(data[0], row))
        data_csv = change_foreign_values(data_csv)
        try:
            table = class_name(**data_csv)
            table.save()
        except (ValueError, IntegrityError) as error:
            print(
                f'Ошибка в загружаемых данных: {error}.\n'
                f'{table_not_loaded}'
            )
            break
    print(table_loaded)


class Command(BaseCommand):
    """Наполняет базу тестовыми данными из .csv файлов."""

    help = 'Импорт тестовых данных из .csv файлов в таблицы базы.'

    def handle(self, *args, **options):
        for key, value in FILES_FOR_MODELS.items():
            print(f'Началась загрузка таблицы: "{value.__qualname__}"...')
            load_csv_file(key, value)
