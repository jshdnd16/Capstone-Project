# scripts/seed_phase2.py
"""
Run with: python manage.py shell < scripts/seed_phase2.py
"""
from apps.materials.models import Category, Supplier, Material
from apps.inventory.models import Inventory
from decimal import Decimal

print("🌱 Seeding Phase 2: Materials & Inventory...")

# Create Categories
categories = {}
for key, label in Category.CATEGORY_CHOICES:
    cat, _ = Category.objects.get_or_create(category_name=key)
    categories[key] = cat
    print(f"  ✓ Category: {label}")

# Create Suppliers
magna_prime, _ = Supplier.objects.get_or_create(
    company_name='Magna Prime',
    defaults={
        'contact_person': 'Magna Support',
        'phone': '+63-2-8888-9999',
        'email': 'orders@magnaprime.ph',
        'address': 'Bulacan, Philippines',
        'supplier_type': 'Manufacturer',
        'is_primary': True
    }
)
print(f"  ✓ Supplier: Magna Prime (Primary ⭐)")

external_supplier, _ = Supplier.objects.get_or_create(
    company_name='Quezon Hardware Supply',
    defaults={
        'contact_person': 'Maria Santos',
        'phone': '+63-917-123-4567',
        'address': 'Lucena City, Quezon',
        'supplier_type': 'External'
    }
)
print(f"  ✓ Supplier: Quezon Hardware Supply")

# Create Test Materials
test_materials = [
    {
        'name': 'Buildrite Waterproofing Membrane',
        'sku': 'BLD-WP-001',
        'category': categories['Construction Chemicals'],
        'supplier': magna_prime,
        'unit': 'bag',
        'current_cost': Decimal('450.00'),
        'selling_price': Decimal('650.00'),
        'is_sales_inventory': True,
        'reorder_level': 20
    },
    {
        'name': 'Sinclair Premium Paint 5L',
        'sku': 'SIN-PNT-5L',
        'category': categories['Paints'],
        'supplier': magna_prime,
        'unit': 'gallons',
        'current_cost': Decimal('1200.00'),
        'selling_price': Decimal('1850.00'),
        'is_sales_inventory': True,
        'reorder_level': 15
    },
    {
        'name': 'Buildrite Tile Adhesive',
        'sku': 'BLD-TA-20KG',
        'category': categories['Construction Chemicals'],
        'supplier': magna_prime,
        'unit': 'bag',
        'current_cost': Decimal('280.00'),
        'selling_price': Decimal('420.00'),
        'is_sales_inventory': True,
        'reorder_level': 30
    },
]

for mat_data in test_materials:
    material, created = Material.objects.get_or_create(
        name=mat_data['name'],
        defaults=mat_data
    )
    # Create inventory record
    Inventory.objects.get_or_create(
        material=material,
        defaults={'quantity': 50, 'warehouse_location': 'Hub'}
    )
    print(f"  ✓ Material: {mat_data['name']} (Stock: 50)")

print("\n✅ Phase 2 seed complete!")
print("\n🔑 Test URLs:")
print("   Materials: http://127.0.0.1:8000/materials/")
print("   Inventory: http://127.0.0.1:8000/inventory/")
print("\n👥 Role Access:")
print("   Admin/Warehouse: Full access + record transactions")
print("   Sales/Architect: View materials + prices only")