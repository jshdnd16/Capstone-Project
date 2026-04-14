# apps/sales/models.py
from django.db import models, transaction
from django.core.validators import MinValueValidator
from apps.accounts.models import User
from apps.materials.models import Material

class Client(models.Model):
    CLIENT_TYPES = [('Hardware Store', 'Hardware Store'), ('Walk-in', 'Walk-in Customer'), ('Contractor', 'Contractor')]
    DELIVERY_ZONES = [('North', 'North Quezon'), ('Central', 'Central Quezon'), ('South', 'South Quezon')]
    
    client_id = models.AutoField(primary_key=True)
    client_name = models.CharField(max_length=200)
    contact_person = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20)
    address = models.TextField(help_text='Location within Quezon Province')
    client_type = models.CharField(max_length=20, choices=CLIENT_TYPES, default='Hardware Store')
    delivery_zone = models.CharField(max_length=20, choices=DELIVERY_ZONES, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.client_name} ({self.client_type})"
    
    class Meta:
        db_table = 'clients'
        verbose_name_plural = 'Clients'
        ordering = ['client_name']


class Order(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'), ('Confirmed', 'Confirmed'), ('Preparing', 'Preparing'),
        ('Out for Delivery', 'Out for Delivery'), ('Completed', 'Completed'), ('Cancelled', 'Cancelled'),
    ]
    PAYMENT_CHOICES = [('Unpaid', 'Unpaid'), ('Partial', 'Partial Payment'), ('Paid', 'Paid')]
    ORDER_TYPES = [('Regular', 'Regular'), ('Preorder', 'Pre-order'), ('Bulk', 'Bulk Order')]
    
    order_id = models.AutoField(primary_key=True)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, db_column='client_id')
    user = models.ForeignKey(User, on_delete=models.PROTECT, db_column='user_id', help_text='Sales Personnel')
    order_date = models.DateTimeField(auto_now_add=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='Unpaid')
    order_type = models.CharField(max_length=20, choices=ORDER_TYPES, default='Regular')
    created_at = models.DateTimeField(auto_now_add=True)
    
    # 👇 DB-backed flag (survives reloads & prevents double-deduction)
    inventory_deducted = models.BooleanField(default=False, editable=False)
    
    def __str__(self):
        return f"Order #{self.order_id} - {self.client.client_name}"
    
    def calculate_total(self):
        """Calculate total WITHOUT triggering save() recursion"""
        total = sum(item.subtotal for item in self.order_items.all())
        Order.objects.filter(pk=self.pk).update(total_amount=total)
        self.total_amount = total
        return total
    
    def deduct_inventory(self):
        """Explicitly deduct inventory. Call ONLY from view."""
        if self.inventory_deducted or self.status != 'Confirmed':
            return False
            
        from apps.inventory.models import Inventory, InventoryTransaction
        
        with transaction.atomic():
            for item in self.order_items.all():
                material = item.material
                inv, created = Inventory.objects.get_or_create(
                    material=material,
                    defaults={'quantity': material.initial_stock, 'warehouse_location': 'Hub'}
                )
                
                if inv.quantity < item.quantity:
                    raise ValueError(f"Insufficient stock for '{material.name}': available={inv.quantity}, requested={item.quantity}")
                
                # We don't manually subtract here because creating the 
                # InventoryTransaction below triggers its own save() logic 
                # which handles the deduction automatically.
                InventoryTransaction.objects.create(
                    material=material, type='OUT', quantity=item.quantity,
                    reference_type='SALES_ORDER', reference_id=self.order_id,
                    user=self.user, remarks=f'Order #{self.order_id}'
                )
        
        # Mark as deducted in DB (atomic & persistent)
        Order.objects.filter(pk=self.pk).update(inventory_deducted=True)
        self.inventory_deducted = True
        return True

    def save(self, *args, **kwargs):
        """Simple save - NO hidden deduction logic"""
        super().save(*args, **kwargs)

    class Meta:
        db_table = 'orders'
        verbose_name_plural = 'Orders'
        ordering = ['-order_date']


class OrderItem(models.Model):
    item_id = models.AutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='order_items', db_column='order_id')
    material = models.ForeignKey(Material, on_delete=models.PROTECT, db_column='material_id')
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    price_at_sale = models.DecimalField(max_digits=12, decimal_places=2, help_text='Price snapshot at creation')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    
    def save(self, *args, **kwargs):
        self.subtotal = self.quantity * self.price_at_sale
        super().save(*args, **kwargs)
        # Direct DB update to prevent recursion
        total = sum(i.subtotal for i in self.order.order_items.all())
        Order.objects.filter(pk=self.order_id).update(total_amount=total)
    
    def __str__(self):
        return f"{self.quantity}x {self.material.name}"
    
    class Meta:
        db_table = 'order_items'
        verbose_name_plural = 'Order Items'