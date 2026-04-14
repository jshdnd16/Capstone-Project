# apps/sales/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.db import transaction
from .models import Client, Order, OrderItem
from apps.materials.models import Material

def sales_access_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if request.user.role.role_name not in ['Admin', 'Sales']:
            messages.error(request, 'Access denied. Sales privileges required.')
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper

# ============================================================================
# CLIENT MANAGEMENT
# ============================================================================
@login_required
def client_list(request):
    clients = Client.objects.all()
    q = request.GET.get('q', '')
    if q: clients = clients.filter(Q(client_name__icontains=q) | Q(phone__icontains=q))
    return render(request, 'sales/client_list.html', {'clients': clients, 'search_query': q})

@login_required
def client_create(request):
    if request.method == 'POST':
        try:
            Client.objects.create(
                client_name=request.POST.get('client_name'),
                contact_person=request.POST.get('contact_person', ''),
                phone=request.POST.get('phone'),
                address=request.POST.get('address'),
                client_type=request.POST.get('client_type', 'Hardware Store'),
                delivery_zone=request.POST.get('delivery_zone', '')
            )
            messages.success(request, '✅ Client created successfully!')
            return redirect('sales:client_list')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    return render(request, 'sales/client_create.html', {'client_types': Client.CLIENT_TYPES, 'zones': Client.DELIVERY_ZONES})

# ============================================================================
# ORDER MANAGEMENT
# ============================================================================
@sales_access_required
def order_list(request):
    orders = Order.objects.select_related('client', 'user').order_by('-order_date')[:100]
    return render(request, 'sales/order_list.html', {'orders': orders})

@sales_access_required
def order_detail(request, order_id):
    order = get_object_or_404(Order.objects.select_related('client', 'user'), pk=order_id)
    return render(request, 'sales/order_detail.html', {'order': order})

@sales_access_required
def order_create(request):
    clients = Client.objects.all()
    materials = Material.objects.filter(is_sales_inventory=True).order_by('name')
    
    # 👇 Get 'next' URL for back navigation
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER')
    if not next_url or 'logout' in str(next_url):
        next_url = 'sales:order_list'  # Default fallback
    
    if request.method == 'POST':
        client_id = request.POST.get('client')
        order_type = request.POST.get('order_type', 'Regular')
        material_ids = request.POST.getlist('material_id[]')
        quantities = request.POST.getlist('quantity[]')
        
        if not client_id or not any(material_ids):
            messages.error(request, 'Client and at least one material are required.')
            return render(request, 'sales/order_create.html', {
                'clients': clients, 'materials': materials,
                'order_types': Order.ORDER_TYPES, 'next_url': next_url
            })
        
        try:
            with transaction.atomic():
                order = Order.objects.create(
                    client_id=client_id, user=request.user, order_type=order_type
                )
                for mat_id, qty in zip(material_ids, quantities):
                    if mat_id and int(qty) > 0:
                        mat = Material.objects.get(pk=mat_id)
                        OrderItem.objects.create(
                            order=order, material=mat, quantity=int(qty),
                            price_at_sale=mat.selling_price
                        )
                order.calculate_total()
                messages.success(request, f'✅ Order #{order.order_id} created!')
                return redirect('sales:order_detail', order_id=order.order_id)
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
    
    return render(request, 'sales/order_create.html', {
        'clients': clients, 'materials': materials,
        'order_types': Order.ORDER_TYPES,
        'next_url': next_url  # 👈 Pass to template
    })

# apps/sales/views.py
@sales_access_required
def order_edit(request, order_id):
    """Edit Pending orders only"""
    order = get_object_or_404(Order.objects.prefetch_related('order_items__material'), pk=order_id)
    
    # Only allow editing if order is still Pending
    if order.status != 'Pending':
        messages.error(request, 'Only Pending orders can be edited.')
        return redirect('sales:order_detail', order_id=order_id)
    
    if request.method == 'POST':
        client_id = request.POST.get('client')
        order_type = request.POST.get('order_type', 'Regular')
        material_ids = request.POST.getlist('material_id[]')
        quantities = request.POST.getlist('quantity[]')
        
        if not client_id or not any(material_ids):
            messages.error(request, 'Client and at least one material are required.')
        else:
            try:
                with transaction.atomic():
                    # Update order details
                    order.client_id = client_id
                    order.order_type = order_type
                    order.save()
                    
                    # Clear old items & recreate from form
                    order.order_items.all().delete()
                    for mat_id, qty in zip(material_ids, quantities):
                        if mat_id and int(qty) > 0:
                            mat = Material.objects.get(pk=mat_id)
                            OrderItem.objects.create(
                                order=order, material=mat, quantity=int(qty),
                                price_at_sale=mat.selling_price
                            )
                    order.calculate_total()
                    messages.success(request, f'✅ Order #{order.order_id} updated!')
                    return redirect('sales:order_detail', order_id=order.order_id)
            except Exception as e:
                messages.error(request, f'Error: {str(e)}')
    
    clients = Client.objects.all()
    materials = Material.objects.filter(is_sales_inventory=True).order_by('name')
    return render(request, 'sales/order_edit.html', {
        'order': order, 'clients': clients, 'materials': materials,
        'order_types': Order.ORDER_TYPES
    })

# apps/sales/views.py
@sales_access_required
def update_order_status(request, order_id):
    if request.method == 'POST':
        order = get_object_or_404(Order, pk=order_id)
        new_status = request.POST.get('status')
        old_status = order.status
        
        order.status = new_status
        order.save()  # Simple save, no deduction here
        
        # 👇 Explicit deduction ONLY on Pending → Confirmed transition
        if old_status != 'Confirmed' and new_status == 'Confirmed' and not order.inventory_deducted:
            try:
                order.deduct_inventory()
                messages.success(request, f'✅ Order confirmed & inventory deducted.')
            except ValueError as e:
                # Rollback status if deduction fails
                order.status = old_status
                order.save()
                messages.error(request, f'❌ Could not confirm: {str(e)}')
                return redirect('sales:order_detail', order_id=order_id)
        else:
            messages.success(request, f'✅ Order status updated to {new_status}')
            
    return redirect('sales:order_detail', order_id=order_id)

# apps/sales/views.py
@sales_access_required
def update_payment_status(request, order_id):
    """Update payment status (Paid/Unpaid/Partial)"""
    if request.method == 'POST':
        order = get_object_or_404(Order, pk=order_id)
        new_status = request.POST.get('payment_status')
        order.payment_status = new_status
        order.save(update_fields=['payment_status'])
        messages.success(request, f'✅ Payment status updated to {new_status}')
    return redirect('sales:order_detail', order_id=order_id)