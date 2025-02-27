from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from datetime import timedelta

from django.conf import settings


def generate_short_url(recipe_id):
    """
    Генерирует короткую ссылку для рецепта.
    Ссылка будет действительна 1 месяц.
    """
    serializer = URLSafeTimedSerializer(settings.SECRET_KEY)
    token = serializer.dumps({'recipe_id': recipe_id})
    return token


def get_recipe_id_from_short_url(token):
    """
    Получает ID рецепта из короткой ссылки.
    Если ссылка истекла или недействительна, возвращает None.
    """
    serializer = URLSafeTimedSerializer(settings.SECRET_KEY)
    try:
        # Указываем максимальное время жизни токена (30 дней)
        data = serializer.loads(
            token, max_age=timedelta(days=30).total_seconds())
        return data['recipe_id']
    except (BadSignature, SignatureExpired):
        return None
