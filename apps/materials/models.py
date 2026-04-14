# apps/materials/models.py
from django.db import models
from django.core.validators import MinValueValidator

class Category(models.Model):
    CATEGORY_CHOICES = [
        ('Construction Chemicals', 'Construction Chemicals (Buildrite)'),
        ('Paints', 'Paints (Sinclair)'),
        ('Others', 'Others'),
    ]
    category_id = models.AutoField(primary_key=True)
    category_name = models.CharField(max_length=100, choices=CATEGORY_CHOICES)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.get_category_name_display()
    
    class Meta:
        db_table = 'categories'
        ordering = ['category_name']


class Supplier(models.Model):
    SUPPLIER_TYPES = [('Manufacturer', 'Manufacturer'), ('External', 'External Supplier')]
    supplier_id = models.AutoField(primary_key=True)
    company_name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    supplier_type = models.CharField(max_length=20, choices=SUPPLIER_TYPES, default='External')
    status = models.CharField(max_length=20, default='Active', choices=[('Active','Active'), ('Inactive','Inactive')])
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.company_name} {'⭐' if self.is_primary else ''}"
    
    class Meta:
        db_table = 'suppliers'
        ordering = ['-is_primary', 'company_name']


class Material(models.Model):
    UNIT_CHOICES = [
        ('bag', 'Bag'), ('pcs', 'Pieces'), ('liters', 'Liters'),
        ('kg', 'Kilograms'), ('gallons', 'Gallons'), ('box', 'Box'),
        ('set', 'Set'), ('roll', 'Roll'),
    ]
    
    material_id = models.AutoField(primary_key=True)
    sku = models.CharField(max_length=100, unique=True, blank=True, null=True)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, db_column='category_id')
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, db_column='supplier_id')
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES)
    current_cost = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    is_sales_inventory = models.BooleanField(default=True)
    reorder_level = models.IntegerField(default=10, validators=[MinValueValidator(0)])
    image = models.ImageField(upload_to='materials/', blank=True, null=True)
    description = models.TextField(blank=True, help_text='Product description')
    initial_stock = models.IntegerField(default=0, blank=True, help_text='Initial stock on creation')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.unit})"
    
    @property
    def current_stock(self):
        """Safely get stock without causing circular imports"""
        if not self.is_sales_inventory:
            return 0
        try:
            # Lazy import prevents circular dependency at module load
            from apps.inventory.models import Inventory
            return self.inventory.quantity
        except Inventory.DoesNotExist:
            from apps.inventory.models import Inventory
            inv, _ = Inventory.objects.get_or_create(
                material=self, defaults={'quantity': self.initial_stock, 'warehouse_location': 'Hub'}
            )
            return inv.quantity
        except Exception:
            return 0
    
    @property
    def needs_reorder(self):
        return self.current_stock < self.reorder_level
    
    @property
    def profit_margin(self):
        if self.current_cost and self.selling_price:
            return round(((self.selling_price - self.current_cost) / self.selling_price) * 100, 2)
        return 0
    
    class Meta:
        db_table = 'materials'
        ordering = ['name']