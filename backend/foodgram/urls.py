from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from api.views import redirect_to_recipe_detail

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('djoser.urls.authtoken')),
    path('api/users/', include('api.urls')),
    path('api/', include('api.urls')),
    path(
        's/<slug:short_link>/',
        redirect_to_recipe_detail,
        name='short_link_redirect'
    ),
]

if settings.DEBUG is False:
    urlpatterns += static(settings.MEDIA_URL,
                          document_root=settings.MEDIA_ROOT)
