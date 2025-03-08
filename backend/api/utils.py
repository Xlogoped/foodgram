import uuid
from recipes.models import Recipe


class ShortLinkGenerator:
    """
    Класс для генерации уникальных коротких ссылок для рецептов.
    """

    SHORT_LINK_MAX_POSTFIX = 8

    @staticmethod
    def generate_short_link(request):
        """Генерирует уникальную короткую ссылку."""
        host = request.get_host()

        while True:
            base_url = f'https://{host}/s'
            short_postfix = str(uuid.uuid4()).replace(
                '-', '')[:ShortLinkGenerator.SHORT_LINK_MAX_POSTFIX]
            short_link = f"{base_url}/{short_postfix}"

            if not Recipe.objects.filter(short_link=short_link).exists():
                return short_link
