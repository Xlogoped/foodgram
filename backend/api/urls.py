from django.urls import include, path
from rest_framework import routers

from .views import (TagViewSet, IngredientViewSet,
                    CustomUserViewSet, DownloadShoppingCartView,
                    RecipeFavoriteViewSet, RecipeShoppingCartView,
                    RecipeViewSet, RecipeShortURLView, RecipeShortLinkView)


router = routers.DefaultRouter()
router.register(r'tags', TagViewSet)
router.register(r'ingredients', IngredientViewSet)
router.register(r'recipes', RecipeViewSet)
router.register('', CustomUserViewSet, basename='users')

urlpatterns = [
    path(
        'recipes/download_shopping_cart/',
        DownloadShoppingCartView.as_view(),
        name='download_shopping_cart'
    ),
    path(
        'recipes/<int:recipe_id>/favorite/',
        RecipeFavoriteViewSet.as_view(
            {
                'post': 'favorite',
                'delete': 'favorite_delete'
            }
        ),
        name='recipe-favorite'
    ),
    path(
        'recipes/<int:recipe_id>/shopping_cart/',
        RecipeShoppingCartView.as_view(),
        name='recipe_shopping_cart'
    ),
    path(
        'recipes/<int:recipe_id>/',
        RecipeViewSet.as_view({
            'get': 'retrieve',
            'patch': 'update',
            'delete': 'destroy',
        }),
        name='recipe-update'
    ),
    path(
        'recipes/<int:recipe_id>/get-link/',
        RecipeShortURLView.as_view(),
        name='recipe-get-link'
    ),
    path(
        'recipes/short-link/<str:token>/',
        RecipeShortLinkView.as_view(),
        name='recipe-short-link'
    ),
    path(
        'subscriptions/',
        CustomUserViewSet.as_view({'get': 'subscriptions_list'}),
        name='user-subscriptions-list'
    ),
    path(
        '<int:recipe_id>/subscribe/',
        CustomUserViewSet.as_view({
            'post': 'subscriptions_detail',
            'delete': 'subscriptions_delete'
        }),
        name='user-subscriptions-detail'
    ),
    path(
        'me/avatar/',
        CustomUserViewSet.as_view({
            'put': 'update_avatar', 'post': 'update_avatar'}),
        name='user-update-avatar'
    ),
    path(
        'change_password/',
        CustomUserViewSet.as_view({'post': 'change_password'}),
        name='user-change-password'
    ),
    path('', include(router.urls)),
]

urlpatterns += router.urls
