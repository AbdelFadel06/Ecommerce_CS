from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'categories', views.CategoryViewSet, basename='category')
router.register(r'products', views.ProductViewSet, basename='product')
router.register(r'inventory', views.InventoryViewSet, basename='inventory')

# URLs manuelles pour les routes nested
product_images_urls = [
    path('products/<int:product_pk>/images/',
         views.ProductImageViewSet.as_view({'get': 'list', 'post': 'create'}),
         name='product-images-list'),
    path('products/<int:product_pk>/images/<int:pk>/',
         views.ProductImageViewSet.as_view({'get': 'retrieve', 'put': 'update', 'patch': 'partial_update', 'delete': 'destroy'}),
         name='product-images-detail'),
]

inventory_history_urls = [
    path('inventory/<int:inventory_pk>/history/',
         views.InventoryHistoryViewSet.as_view({'get': 'list'}),
         name='inventory-history-list'),
    path('inventory/<int:inventory_pk>/history/<int:pk>/',
         views.InventoryHistoryViewSet.as_view({'get': 'retrieve'}),
         name='inventory-history-detail'),
]

urlpatterns = [
    path('', include(router.urls)),
    *product_images_urls,
    *inventory_history_urls,
]
