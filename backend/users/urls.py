from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import CustomUserViewSet

router = DefaultRouter()
router.register('', CustomUserViewSet, basename='users')

urlpatterns = [
    path(
        'subscriptions/',
        CustomUserViewSet.as_view({'get': 'subscriptions_list'}),
        name='user-subscriptions-list'
    ),
    path(
        '<int:id>/subscribe/',
        CustomUserViewSet.as_view({
            'post': 'subscriptions_detail',
            'delete': 'subscriptions_delete'
        }),
        name='user-subscriptions-detail'
    ),
    path(
        'me/avatar/',
        CustomUserViewSet.as_view({'put': 'update_avatar',
                                   'post': 'update_avatar'}),
        name='user-update-avatar'
    ),
    path(
        'change_password/',
        CustomUserViewSet.as_view({'post': 'change_password'}),
        name='user-change-password'
    ),
]

urlpatterns += router.urls
