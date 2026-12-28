
from django.urls import path
from .views import *


urlpatterns = [
    path('address/',address,name='address'),
    path('check_out/',check_out,name='check_out'),
    path('add_address/',add_address,name='add_address'),
    path('update_address/<int:pk>',Update_address,name='update_address'),
    path('place_order',place_order,name='place_order'),
    path('order_success/<int:pk>',order_success,name='order_success'),
    path('order_detail/<int:pk>',order_detail,name='order_detail'),
    path('order_history/',order_history,name='order_histroy'),
    
    
]