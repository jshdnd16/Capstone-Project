# apps/inventory/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, F, Sum
from .models import Inventory, InventoryTransaction
from apps.materials.models import Material
from django.urls import reverse 

# Decorator: Only Admin + Warehouse
def inventory_management_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if request.user.role.role_name not in ['Admin', 'Warehouse']:
            messages.error(request, 'Access denied. Warehouse privileges required.')
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper

@login_required
def inventory_dashboard(request):
    """Overview dashboard with stats & alerts"""
    total_items = Inventory.objects.count()
    total_value = Inventory.objects.aggregate(
        total=Sum(F('quantity') * F('material__selling_price'))
    )['total'] or 0
    
    low_stock = []
    if request.user.role.role_name in ['Admin', 'Warehouse']:
        low_stock = Inventory.objects.filter(
            quantity__lt=F('material__reorder_level')
        ).select_related('material')[:10]
    
    recent = InventoryTransaction.objects.select_related(
        'material', 'user'
    ).order_by('-transaction_date')[:15]
    
    return render(request, 'inventory/inventory_dashboard.html', {
        'total_items': total_items,
        'total_value': total_value,
        'low_stock': low_stock,
        'recent_transactions': recent,
        'can_manage': request.user.role.role_name in ['Admin', 'Warehouse']
    })

@inventory_management_required
def inventory_list(request):
    """Full stock list with search & location filter"""
    inventory = Inventory.objects.select_related('material').all()
    
    search_query = request.GET.get('q', '')
    if search_query:
        inventory = inventory.filter(
            Q(material__name__icontains=search_query) |
            Q(material__sku__icontains=search_query)
        )
    
    location = request.GET.get('location', '')
    if location:
        inventory = inventory.filter(warehouse_location=location)
    
    return render(request, 'inventory/inventory_list.html', {
        'inventory': inventory,
        'search_query': search_query,
        'location_filter': location
    })

@inventory_management_required
def record_transaction(request):
    # Get next URL from GET, fallback to referrer, then default
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER')
    if not next_url or 'logout' in str(next_url):
        next_url = reverse('inventory:inventory_list')
    
    if request.method == 'POST':
        material_id = request.POST.get('material')
        trans_type = request.POST.get('type')
        quantity = request.POST.get('quantity')
        reference_type = request.POST.get('reference_type', 'ADJUSTMENT')
        reference_id = request.POST.get('reference_id')
        remarks = request.POST.get('remarks', '')
        form_next = request.POST.get('next')  # 👈 Capture from hidden field
        
        try:
            material = Material.objects.get(pk=material_id)
            quantity = int(quantity)
            
            if trans_type == 'OUT' and quantity > material.current_stock:
                messages.error(request, f'Insufficient stock. Available: {material.current_stock}')
                return redirect(f"{request.path}?next={next_url}")
            
            InventoryTransaction.objects.create(
                material=material, type=trans_type, quantity=quantity,
                reference_type=reference_type, reference_id=reference_id or None,
                user=request.user, remarks=remarks
            )
            messages.success(request, f'✅ {trans_type} {quantity}x {material.name} recorded.')
            return redirect(form_next or next_url)  # 👈 Redirect to where they came from
            
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    materials = Material.objects.filter(is_sales_inventory=True).order_by('name')
    
    return render(request, 'inventory/record_transaction.html', {
        'materials': materials,
        'trans_types': InventoryTransaction.TRANS_TYPES,
        'ref_types': InventoryTransaction.REF_TYPES,
        'preselected_material_id': request.GET.get('material'),
        'preselected_type': request.GET.get('type', 'IN'),
        'next_url': next_url  # 👈 Pass to template
    })