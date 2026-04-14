# apps/sales/admin.py
from django.contrib import admin
from .models import Client, Order, OrderItem

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['client_name', 'contact_person', 'phone', 'client_type', 'delivery_zone']
    list_filter = ['client_type', 'delivery_zone']
    search_fields = ['client_name', 'phone']

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['subtotal']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_id', 'client', 'user', 'order_date', 'total_amount', 'status', 'payment_status']
    list_filter = ['status', 'payment_status', 'order_type']
    search_fields = ['client__client_name', 'order_id']
    inlines = [OrderItemInline]
    readonly_fields = ['total_amount', 'order_date', 'created_at']