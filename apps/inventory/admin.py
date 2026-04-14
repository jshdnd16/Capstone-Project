# apps/inventory/admin.py
from django.contrib import admin
from .models import Inventory, InventoryTransaction

@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ['material', 'quantity', 'warehouse_location', 'last_updated']
    list_filter = ['warehouse_location', 'material__category']
    search_fields = ['material__name', 'material__sku']
    readonly_fields = ['last_updated']
    ordering = ['material__name']


@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = [
        'transaction_date', 'type', 'material', 'quantity',
        'user', 'reference_type', 'reference_id'
    ]
    list_filter = ['type', 'reference_type', 'transaction_date']
    search_fields = ['material__name', 'user__username', 'remarks']
    readonly_fields = [
        'material', 'type', 'quantity', 'reference_id',
        'reference_type', 'user', 'transaction_date', 'remarks'
    ]
    ordering = ['-transaction_date']
    
    def has_add_permission(self, request):
        # Prevent manual creation - use views or management commands
        return False
    
    def has_change_permission(self, request, obj=None):
        return False