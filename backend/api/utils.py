import base64
from itsdangerous import URLSafeTimedSerializer as Serializer
from django.conf import settings


def generate_secure_temp_link(recipe_id):
    """Генерирует временную безопасную ссылку на рецепт."""
    serializer = Serializer(settings.SECRET_KEY)
    token = serializer.dumps({"recipe_id": recipe_id})
    safe_token = base64.urlsafe_b64encode(token.encode()).decode()
    return f"https://pilot.hopto.org/temp-link/{safe_token}"
