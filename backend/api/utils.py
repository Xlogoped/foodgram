from itsdangerous import TimedJSONWebSignatureSerializer as Serializer
from django.conf import settings


def generate_secure_temp_link(recipe_id):
    """Генерирует временную безопасную ссылку на рецепт."""
    short = Serializer(settings.SECRET_KEY, expires_in=30 * 24 * 60 * 60)
    token = short.dumps({"recipe_id": recipe_id}).decode("utf-8")
    return f"https://pilot.hopto.org/temp-link/{token}"
