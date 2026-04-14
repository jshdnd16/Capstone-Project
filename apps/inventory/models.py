# apps/inventory/models.py
from django.db import models
from django.core.validators import MinValueValidator

# 👇 Safe imports: materials & accounts don't import inventory
from apps.materials.models import Material
from apps.accounts.models import User

class Inventory(models.Model):
    WAREHOUSE_CHOICES = [
        ('Hub', 'Main Hub'), ('Warehouse', 'Warehouse'),
        ('Project Site', 'Project Site'), ('Store', 'Hardware Store'),
    ]
    
    inventory_id = models.AutoField(primary_key=True)
    material = models.OneToOneField(Material, on_delete=models.CASCADE, db_column='material_id', related_name='inventory')
    quantity = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    warehouse_location = models.CharField(max_length=100, choices=WAREHOUSE_CHOICES, default='Hub')
    last_updated = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.material.name}: {self.quantity} {self.material.unit}"
    
    class Meta:
        db_table = 'inventory'
        ordering = ['material']


class InventoryTransaction(models.Model):
    TRANS_TYPES = [
        ('IN', 'IN - Procurement'), ('OUT', 'OUT - Sales/Architecture'),
        ('ADJUSTMENT', 'Adjustment'), ('TRANSFER', 'Transfer'), ('RETURN', 'Return'),
    ]
    REF_TYPES = [
        ('SALES_ORDER', 'Sales Order'), ('ARCHITECTURE_REQUEST', 'Architecture Request'),
        ('PROCUREMENT', 'Procurement'), ('ADJUSTMENT', 'Manual Adjustment'), ('RETURN', 'Customer Return'),
    ]
    
    trans_id = models.AutoField(primary_key=True)
    material = models.ForeignKey(Material, on_delete=models.CASCADE, db_column='material_id', related_name='transactions')
    type = models.CharField(max_length=20, choices=TRANS_TYPES)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    reference_id = models.IntegerField(blank=True, null=True)
    reference_type = models.CharField(max_length=50, choices=REF_TYPES)
    user = models.ForeignKey(User, on_delete=models.PROTECT, db_column='user_id', related_name='inventory_transactions')
    transaction_date = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(blank=True)
    
    def __str__(self):
        return f"{self.type} {self.quantity}x {self.material.name} by {self.user.username}"
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new:
            inventory, _ = Inventory.objects.get_or_create(material=self.material, defaults={'quantity': 0})
            if self.type == 'IN': inventory.quantity += self.quantity
            elif self.type == 'OUT': inventory.quantity = max(0, inventory.quantity - self.quantity)
            inventory.save()
    
    class Meta:
        db_table = 'inventory_transactions'
        ordering = ['-transaction_date']