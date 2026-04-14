# apps/materials/admin.py
from django.contrib import admin
from django import forms
from .models import Category, Supplier, Material

class MaterialAdminForm(forms.ModelForm):
    class Meta:
        model = Material
        fields = '__all__'
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'image' in self.fields:
            self.fields['image'].widget.attrs.update({'accept': 'image/*'})

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['category_name', 'description']
    search_fields = ['category_name']

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['company_name', 'contact_person', 'phone', 'supplier_type', 'is_primary', 'status']
    list_filter = ['supplier_type', 'is_primary', 'status']
    search_fields = ['company_name', 'contact_person', 'email']
    ordering = ['-is_primary', 'company_name']

@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    form = MaterialAdminForm
    list_display = ('name', 'sku', 'category', 'supplier', 'unit', 'selling_price', 'display_stock', 'reorder_level')
    list_filter = ('category', 'supplier', 'is_sales_inventory', 'unit')
    search_fields = ('name', 'sku', 'supplier__company_name', 'description')
    readonly_fields = ('created_at', 'updated_at', 'display_stock', 'display_margin')
    ordering = ('name',)
    
    # ✅ DYNAMIC FIELDSETS: Only shows initial_stock when CREATING, never when EDITING
    def get_fieldsets(self, request, obj=None):
        base = (
            ('Basic Info', {'fields': ('name', 'sku', 'category', 'supplier', 'unit', 'image', 'description')}),
            ('Pricing', {'fields': ('current_cost', 'selling_price')}),
            ('Metadata', {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
        )
        if obj is None:  # Creating new material
            return base + (
                ('Inventory Settings', {'fields': ('is_sales_inventory', 'reorder_level', 'initial_stock')}),
            )
        else:  # Editing existing material
            return base + (
                ('Inventory Settings', {'fields': ('is_sales_inventory', 'reorder_level')}),
            )
    
    def display_stock(self, obj): return obj.current_stock
    display_stock.short_description = 'Current Stock'
    
    def display_margin(self, obj): return f"{obj.profit_margin}%" if obj.profit_margin else "N/A"
    display_margin.short_description = 'Profit Margin'
    
    # ✅ Auto-create Inventory record with initial_stock on save
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change and obj.initial_stock > 0 and obj.is_sales_inventory:
            from apps.inventory.models import Inventory
            Inventory.objects.get_or_create(
                material=obj,
                defaults={'quantity': obj.initial_stock, 'warehouse_location': 'Hub'}
            )