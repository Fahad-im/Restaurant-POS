from django.db import models

# Create your models here.
class Table(models.Model):
    number=models.IntegerField(unique=True)
    is_occupied=models.BooleanField(default=False)

    def __str__(self):
        return f"Table {self.number}"

class Product (models.Model):
    name=models.CharField(max_length=100)
    price=models.DecimalField(max_digits=8,decimal_places=2)

    def __str__(self):
        return self.name
    
class Order(models.Model):
    table=models.ForeignKey(Table,on_delete=models.SET_NULL,null=True,blank=True)
    order_type=models.CharField(max_length=20,choices=[("DINE_IN","Dine_In"),("TAKEAWAY","Takeaway")])
   
    total=models.DecimalField(max_digits=10,decimal_places=2)
    is_closed=models.BooleanField(default=False)
    created_at=models.DateTimeField(auto_now_add=True)
    bill_no=models.CharField(max_length=20,unique=True,blank=True,null=True)

    def __str__(self):
        return f"Order" #{self.id}
    
class OrderItem(models.Model):
    STATUS_CHOICES=[
        ("PENDING","pending"),
        ("PREPARING","preparing"),
        ("SERVED","Served"),
        ("CANCELLED","Cancelled"),
    ]
    order=models.ForeignKey(Order,on_delete=models.CASCADE)
    product=models.ForeignKey(Product,on_delete=models.CASCADE)
    qty=models.IntegerField()
    price=models.DecimalField(max_digits=8,decimal_places=2)
    status=models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="PENDING"
    )
    kot_printed=models.BooleanField(default=False)
    kot_print_count=models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.product.name
    

    

