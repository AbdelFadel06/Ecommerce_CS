from django.urls import path
from .views import CartDetailView, AddToCartView, UpdateCartItemView, RemoveCartItemView

app_name = 'cart'

urlpatterns = [
    path('', CartDetailView.as_view(), name='cart_detail'),              # GET /cart/
    path('add/', AddToCartView.as_view(), name='add_to_cart'),           # POST /cart/add/
    path('item/<int:id>/update/', UpdateCartItemView.as_view(), name='update_cart_item'),  # PATCH
    path('item/<int:id>/delete/', RemoveCartItemView.as_view(), name='remove_cart_item'),  # DELETE
]
