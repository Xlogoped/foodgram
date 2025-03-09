import uuid
from django.contrib.sites.shortcuts import get_current_site

from recipes.models import Recipe


def generate_short_link(request):
    """Генерирует уникальную короткую ссылку
      и возвращает её (и короткий код)."""

    host = get_current_site(request)
    base_url = f"https://{host}/s/"

    while True:
        short_postfix = uuid.uuid4().hex[:8]
        short_link = f"{base_url}{short_postfix}/"

        if not Recipe.objects.filter(short_link=short_postfix).exists():
            return short_link, short_postfix
