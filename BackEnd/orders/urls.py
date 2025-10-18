from django.urls import path
from .views import CreateOrderView, UserOrdersListView

app_name = 'orders'

urlpatterns = [
    path('create/', CreateOrderView.as_view(), name='create_order'),  # POST
    path('my-orders/', UserOrdersListView.as_view(), name='user_orders'), # GET
]
