from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_year(value):
    """Проверяет, чтобы указанный год не был больше текущего."""
    now = timezone.now().year
    if value > now:
        raise ValidationError(
            f'Год не может быть больше {now}. Введённый Вами год: {value}.'
        )
