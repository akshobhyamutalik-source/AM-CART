from django.contrib import admin
from django.urls import path,include
from .views import *
urlpatterns = [
    path('add_to_cart/<int:pk>',add_to_cart,name='add_to_cart'),
    path('cart_list/',cart_list,name='cart_list'),
    path('remove/<int:pk>',remove,name='remove'),
    path('plus/<int:pk>',plus,name='plus'),
    path('minus/<int:pk>',minus,name='minus'),
    
    
]