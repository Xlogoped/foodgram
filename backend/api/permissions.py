from rest_framework.permissions import SAFE_METHODS, IsAuthenticatedOrReadOnly


class IsAuthorOrReadOnly(IsAuthenticatedOrReadOnly):
    """Разрешение Автор или только чтение."""

    def permission_object(self, request, view, obj):
        return (
            request.method in SAFE_METHODS
            or obj.author == request.user
        )
