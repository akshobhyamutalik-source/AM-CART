from django.shortcuts import render,redirect,get_object_or_404
from django.contrib.auth.decorators import login_required
from product.models import *
from django.db.models import Q
from django.contrib import messages
from cart.views import total_count

# Create your views here.thenticated
@login_required(login_url='login_')
def home(request):
    if request.user.is_authenticated:
        cart_count=total_count(request)
    else:
        cart_count = False
    if 'q' in request.GET:
        q=request.GET['q']
        all_product=Product.objects.filter(Q(is_delete=False) & Q(pname__icontains=q))
        if len(all_product)<1:
            messages.error(request,'no products')
            return redirect('home')
    elif 'cat' in request.GET:
        cat= request.GET['cat']
        c_variable= get_object_or_404(Category,cname=cat)
        all_product=Product.objects.filter(category=c_variable.id)
    else:
        all_product = Product.objects.filter(is_delete = False).order_by('?')

    category=[]

  
    for i in Category.objects.filter(is_delete=False):
        if i.cname not in category:
            category.append(i.cname)


    return render(request,'home.html',{'all_product':all_product,'category':category,'nav':True,'cart_count':cart_count})


def view_product(request,pk):
    cart_count=total_count(request)
    # product_data=Product.objects(Product,id=pk)
    product_data=get_object_or_404(Product,id=pk)
    related_prod=Product.objects.filter(category= product_data.category, is_delete= False).exclude(id = pk ).order_by('?')[:5]
    print(related_prod)

    return render(request,'view_product.html',{'product_data':product_data,'related_prod':related_prod,'cart_count':cart_count})

