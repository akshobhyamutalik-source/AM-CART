from decimal import Decimal

from django.conf import settings
from django.db import models


class Order(models.Model):

    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    address = models.ForeignKey(
        'orders.AddressModel',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    shop_order = models.OneToOneField(
        'orders.OrderModel',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='payment_order'
    )

    amount_paise = models.PositiveIntegerField()

    razorpay_order_id = models.CharField(
        max_length=100,
        unique=True
    )

    razorpay_payment_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def amount_rupees(self):
        return Decimal(self.amount_paise) / Decimal('100')

    def __str__(self):
        return f"{self.user} - {self.razorpay_order_id}"