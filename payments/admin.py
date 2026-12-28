from django.contrib import admin

from .models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'amount_paise',
        'status',
        'razorpay_order_id',
        'razorpay_payment_id',
        'created_at',
    )
    list_filter = ('status', 'created_at')
    search_fields = ('razorpay_order_id', 'razorpay_payment_id', 'user__username')
