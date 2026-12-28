from django.shortcuts import render,redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import authenticate,login,logout
from .models import *
from django.contrib.auth.decorators import login_required
from cart.views import total_count
# Create your views here.
def register(request):
    
    if request.method == "POST":
        fname=request.POST['fname']
        lname=request.POST['lname']
        email=request.POST['email']
        uname=request.POST['uname']
        password=request.POST['password']
        cpassword=request.POST['cpassword']
        if password != cpassword:
            return messages(request,' confirm password and password are not matching')
        p_data=User.objects.create_user(
            first_name=fname,
            last_name=lname,
            email=email,
            username=uname,
            password=password
        )
        Profile_data.objects.create(
            user=p_data
        )
        return redirect('login_')
        

    return render(request,'register.html')
def login_(request):
    if request.method == 'POST':
        uname=request.POST['uname']
        password=request.POST['password']
        login_user=authenticate(username=uname,password=password)
        if login_user:
            login(request,login_user)
            messages.success(request,'Loged in successfully')
            return redirect('home')
        else:
            messages.error(request,'Username and password is incorrect!!!!')
    return render(request,'login.html')

def logout_(request):
    logout(request)
    messages.error(request,'loged out successfully')
    return redirect('login_')

@login_required(login_url='login_')
def profile(request):
    cart_count=total_count(request)
    data=Profile_data.objects.filter(user=request.user)
    return render(request,'profile.html',{'data':data,'cart_count':cart_count})
    

def update_profile(request):
    cart_count=total_count(request)
    user_data= Profile_data.objects.get(user=request.user)
    if request.method == 'POST':
        fname=request.POST['fname']     
        lname=request.POST['lname']
        email=request.POST['email']
        user_data.first_name=fname
        user_data.last_name=lname
        user_data.email=email
        user_data.save()
        messages.success(request,'Profile updated Successfully!!')
        return redirect(profile)
    return render(request,'update_profile.html',{'user_data':user_data,'cart_count':cart_count})

    

    