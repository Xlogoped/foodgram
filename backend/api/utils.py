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
        base_url = f'https://{host}/s'

        while True:
            short_postfix = uuid.uuid4().hex[
                :ShortLinkGenerator.SHORT_LINK_MAX_POSTFIX]
            short_link = f"{base_url}/{short_postfix}"

            if not Recipe.objects.filter(
                    short_link__endswith=short_postfix).exists():
                return short_link, short_postfix
