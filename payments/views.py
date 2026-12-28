from decimal import Decimal
import uuid

import razorpay
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cart.models import CartModel
from cart.views import total_count
from orders.models import AddressModel, OrderItem, OrderModel

from .models import Order


def get_razorpay_client():
    return razorpay.Client(
        auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET
        )
    )


@login_required
@require_POST
def create_payment(request):
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        messages.error(
            request,
            'Razorpay API keys are not configured. Please set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET.'
        )
        return redirect('check_out')

    cart_items = CartModel.objects.filter(user=request.user).select_related('product')
    if not cart_items.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('cart_list')

    address_id = request.POST.get('address')
    if not address_id:
        messages.error(request, 'Please select a delivery address before paying.')
        return redirect('check_out')

    address = AddressModel.objects.filter(id=address_id, user=request.user).first()
    if not address:
        messages.error(request, 'Selected delivery address was not found.')
        return redirect('check_out')

    grand_total = sum((item.total_price for item in cart_items), Decimal('0.00'))
    amount_paise = int((grand_total * Decimal('100')).to_integral_value())
    if amount_paise <= 0:
        messages.error(request, 'Order total must be greater than zero.')
        return redirect('check_out')

    client = get_razorpay_client()
    data = {
        'amount': amount_paise,
        'currency': 'INR',
        'receipt': f'rcpt_{request.user.id}_{uuid.uuid4().hex[:12]}',
    }

    try:
        razorpay_order = client.order.create(data=data)
    except Exception as exc:
        messages.error(request, f'Could not start Razorpay payment: {exc}')
        return redirect('check_out')

    order = Order.objects.create(
        user=request.user,
        address=address,
        amount_paise=amount_paise,
        razorpay_order_id=razorpay_order['id'],
    )

    return render(request, 'payments/checkout.html', {
        'order': order,
        'razorpay_key': settings.RAZORPAY_KEY_ID,
        'cart_count': total_count(request),
    })


@login_required
@require_POST
def verify_payment(request, order_id):
    order = get_object_or_404(
        Order,
        id=order_id,
        user=request.user
    )

    if order.status == 'PAID':
        return render(request, 'payments/result.html', {
            'order': order,
            'shop_order': order.shop_order,
            'success': True,
            'cart_count': total_count(request),
        })

    client = get_razorpay_client()
    error_description = (request.POST.get('error_description') or '').strip()

    params_dict = {
        'razorpay_order_id': request.POST.get('razorpay_order_id') or '',
        'razorpay_payment_id': request.POST.get('razorpay_payment_id') or '',
        'razorpay_signature': request.POST.get('razorpay_signature') or '',
    }

    try:
        if not all(params_dict.values()):
            raise ValueError(error_description or 'Incomplete payment verification data.')

        if params_dict['razorpay_order_id'] != order.razorpay_order_id:
            raise razorpay.errors.SignatureVerificationError(
                'Order ID mismatch'
            )

        client.utility.verify_payment_signature(params_dict)

        with transaction.atomic():
            shop_order = order.shop_order
            if shop_order is None:
                cart_items = CartModel.objects.filter(user=request.user).select_related('product')
                shop_order = OrderModel.objects.create(
                    user=request.user,
                    address=order.address,
                    total_amount=order.amount_rupees,
                    status='Confirmed',
                )
                for item in cart_items:
                    OrderItem.objects.create(
                        order=shop_order,
                        product=item.product,
                        price=item.product.price,
                        quantity=item.quantity,
                    )
                    item.product.stock = max(0, item.product.stock - item.quantity)
                    item.product.save()
                cart_items.delete()

            order.razorpay_payment_id = params_dict['razorpay_payment_id']
            order.status = 'PAID'
            order.shop_order = shop_order
            order.save()

        return render(request, 'payments/result.html', {
            'order': order,
            'shop_order': order.shop_order,
            'success': True,
            'cart_count': total_count(request),
        })

    except Exception as exc:
        order.status = 'FAILED'
        order.save()

        return render(request, 'payments/result.html', {
            'order': order,
            'success': False,
            'error_message': error_description or str(exc),
            'cart_count': total_count(request),
        })
