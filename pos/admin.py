from django.contrib import admin
from pos.models import Product,Order,OrderItem,Table

# Register your models here.
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Table)