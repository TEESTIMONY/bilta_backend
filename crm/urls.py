from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AnnouncementViewSet,
    CustomerViewSet,
    MessageTemplateViewSet,
    OrderMessageLogViewSet,
    OrderViewSet,
    ProductViewSet,
)

router = DefaultRouter()
router.register(r'products', ProductViewSet, basename='product')
router.register(r'customers', CustomerViewSet, basename='customer')
router.register(r'orders', OrderViewSet, basename='order')
router.register(r'message-templates', MessageTemplateViewSet, basename='message-template')
router.register(r'order-message-logs', OrderMessageLogViewSet, basename='order-message-log')
router.register(r'announcements', AnnouncementViewSet, basename='announcement')

urlpatterns = [
    path('', include(router.urls)),
]
