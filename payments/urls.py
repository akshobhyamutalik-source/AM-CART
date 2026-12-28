from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path(
        'create/',
        views.create_payment,
        name='create_payment'
    ),

    path(
        'verify/<int:order_id>/',
        views.verify_payment,
        name='verify_payment'
    ),
]