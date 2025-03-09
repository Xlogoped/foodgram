import uuid
from django.contrib.sites.shortcuts import get_current_site

from recipes.models import Recipe


def generate_short_link(self, request):
    """Генератор короткой ссылки."""
    host = get_current_site(request)
    while True:
        short_postfix = uuid.uuid4().hex[:8]
        has_short_link = Recipe.objects.filter(short_link=short_postfix).exists()
        if not has_short_link:
            break
    return short_postfix
