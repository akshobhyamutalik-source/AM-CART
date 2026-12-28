from django.shortcuts import render,redirect,get_object_or_404
from product.models import *
from .models import *
from django.contrib.auth.decorators import login_required
# Create your views here.
def total_count(request):
    cart_count=CartModel.objects.filter(user= request.user).count()
    return cart_count



@login_required(login_url='login_')
def add_to_cart(request,pk):
    product= get_object_or_404(Product,id=pk)
    try:
        cart_product=CartModel.objects.get(product=product.id)
        cart_product.quantity += 1
        cart_product.total_price += product.price
        cart_product.save()
        return redirect('home')
    except: 
        CartModel.objects.create(
            user=request.user,
            product=product,
            total_price=product.price
        )
        return redirect('home')

def cart_list(request):
    cart_count=total_count(request)
    show_cart=CartModel.objects.filter(user=request.user)
    TOTAL_PRICE=0
    for i in show_cart:
        TOTAL_PRICE += i.total_price
    return render(request,'list_cart.html',{'show_cart':show_cart,'TOTAL_PRICE':TOTAL_PRICE,'cart_count':cart_count})

def remove(request,pk):
    remove_item=CartModel.objects.get(id=pk).delete()
    return redirect('cart_list')

def plus(request,pk):
    cart_product= get_object_or_404(CartModel,id=pk) 
    cart_product.quantity += 1
    cart_product.total_price += cart_product.product.price
    cart_product.save()
    return redirect('cart_list')

def minus(request,pk):
    cart_product = get_object_or_404(CartModel,id=pk)
    if cart_product.quantity > 1:
        cart_product.quantity -= 1
        cart_product.quantity -= 1
        cart_product.save()
        return redirect('cart_list')
    else:
        cart_product.delete()
        return redirect('cart_list')