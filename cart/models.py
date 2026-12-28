from django.db import models
from product.models import *
from django.contrib.auth.models import User
# Create your models here.
class CartModel(models.Model):
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    product=models.ForeignKey(Product,on_delete=models.CASCADE)
    quantity=models.PositiveIntegerField(default=1)
    total_price=models.DecimalField(max_digits=10,decimal_places=2)
    created_at= models.DateTimeField(auto_now_add= True)