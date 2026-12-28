from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from cart.models import CartModel
from cart.views import total_count

from .forms import AddressForm
from .models import *


# Create your views here.
@login_required
def address(request):
    cart_count=total_count(request)
    address_data= AddressModel.objects.filter(user=request.user)
    return render(request,'address.html',{'address_data':address_data,'cart_count':cart_count})

@login_required
def add_address(request):
    cart_count=total_count(request)
    form = AddressForm()
    if request.method == 'POST':
        form_data= AddressForm(request.POST)
        if form_data.is_valid():
            u=form_data.save(commit=False)
            u.user= request.user
            u.save()
            return redirect('address')
    return render(request,'add_address.html',{'form':form,'cart_count':cart_count})

@login_required
def Update_address(request,pk):
    cart_count=total_count(request)
    address_data= get_object_or_404(AddressModel,id=pk,user=request.user)
    form = AddressForm(instance=address_data)
    if request.method == 'POST':
        form_data=AddressForm(request.POST,instance=address_data)
        if form_data.is_valid():
            form_data.save()
            return redirect('address')


    return render(request,'update_address.html',{'form':form,'cart_count':cart_count})


@login_required
def check_out(request):
    cart_count=total_count(request)
    address=AddressModel.objects.filter(user = request.user,)
    
    cart_item= CartModel.objects.filter(user=request.user)
    grand_total=sum((i.total_price for i in cart_item), Decimal('0.00'))
    context={
        'cart_item':cart_item,
        'grand_total':grand_total,
        'address':address,
        'cart_count':cart_count,

    }
    return render(request,'check_out.html',context)


@login_required
def place_order(request):
    if request.method != "POST":
        return redirect('check_out')

    address_id = request.POST.get('address')
    if not address_id:
        messages.error(request, 'Please select a delivery address.')
        return redirect('check_out')

    address = get_object_or_404(AddressModel, id=address_id, user=request.user)
    cart_product = CartModel.objects.filter(user=request.user).select_related('product')
    if not cart_product.exists():
        messages.error(request, 'Your cart is empty.')
        return redirect('cart_list')

    grand_price = sum((i.total_price for i in cart_product), Decimal('0.00'))

    with transaction.atomic():
        order = OrderModel.objects.create(
            user=request.user,
            address=address,
            total_amount=grand_price
        )
        for i in cart_product:
            OrderItem.objects.create(
                order=order,
                product=i.product,
                price=i.product.price,
                quantity=i.quantity
            )
            i.product.stock = max(0, i.product.stock - i.quantity)
            i.product.save()
        cart_product.delete()

    return redirect('order_success', order.id)

@login_required
def order_success(request,pk):
    cart_count=total_count(request)
    order_product=get_object_or_404(OrderModel,id=pk,user=request.user)
    return render(request,'order_success.html',{'order_product':order_product,'cart_count':cart_count})


@login_required
def order_detail(request,pk):
    cart_count=total_count(request)
    order=get_object_or_404(OrderModel,id=pk,user=request.user)
    items=order.items.select_related('product')
    context={
        'order': order,
        'items':items,
        'cart_count':cart_count
    }
    return render(request,'order_detail.html',context)

@login_required
def order_history(request):
    cart_count=total_count(request)
    orders=(
        OrderModel.objects.filter(user=request.user)
        .select_related('address', 'payment_order')
        .prefetch_related('items__product')
        .order_by('-created')
    )
    total_spent=sum((o.total_amount for o in orders), Decimal('0.00'))
    return render(
        request,
        'order_history.html',
        {'orders':orders,'cart_count':cart_count,'total_spent':total_spent}
    )

        