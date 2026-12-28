from django.db import models
from django.contrib.auth.models import User
# Create your models here.
class AddressModel(models.Model):
    user = models.ForeignKey(User,on_delete=models.CASCADE)
    fullname=models.CharField(max_length=100)
    mobile=models.CharField(max_length=100)
    address_line=models.TextField()
    city=models.CharField(max_length=100)
    state=models.CharField(max_length=100)
    pincode=models.IntegerField(max_length=100)
    is_default=models.BooleanField(default=False)
    created_at=models.DateTimeField(auto_now_add=True)


class OrderModel(models.Model):
    STATES_CHOICE=(
        ('Pending','Pending'),
        ('Confirmed','Confirmed'),
        ('Shipped','Shipped'),
        ('Delivered','Delivered'),
        ('Cancelled','Cancelled'),
    )
    user= models.ForeignKey(User,on_delete=models.CASCADE)
    address=models.ForeignKey(AddressModel,on_delete=models.SET_NULL,null=True,blank=True)
    total_amount= models.DecimalField(max_digits=10,decimal_places=2)
    status=models.CharField(max_length=20,choices=STATES_CHOICE,default='Pending')
    created=models.DateTimeField(auto_now_add=True)


from product.models import Product
class OrderItem(models.Model):
    order=models.ForeignKey(OrderModel,on_delete=models.CASCADE,related_name='items')
    product= models.ForeignKey(Product,on_delete=models.CASCADE)
    price= models.DecimalField(max_digits=10,decimal_places=2)
    quantity=models.PositiveIntegerField()

    def subtotal(self):
        return self.price * self.quantity