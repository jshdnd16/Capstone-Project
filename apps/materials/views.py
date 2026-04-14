# apps/materials/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, F
from .models import Material, Category, Supplier
from django.urls import reverse

# Decorator: Allow Admin, Sales, Warehouse, Architect
def materials_access_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        allowed_roles = ['Admin', 'Sales', 'Warehouse', 'Architect']
        if request.user.role.role_name not in allowed_roles:
            messages.error(request, 'Access denied. Materials access required.')
            return redirect('accounts:dashboard')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


@materials_access_required
def material_list(request):
    """List materials with search/filter - role-based data"""
    materials = Material.objects.select_related('category', 'supplier').all()
    
    # Role-based filtering: Warehouse sees all, others see only sales inventory
    if request.user.role.role_name not in ['Admin', 'Warehouse']:
        materials = materials.filter(is_sales_inventory=True)
    
    # Search
    search_query = request.GET.get('q', '')
    if search_query:
        materials = materials.filter(
            Q(name__icontains=search_query) |
            Q(sku__icontains=search_query) |
            Q(supplier__company_name__icontains=search_query)
        )
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        materials = materials.filter(category_id=category_filter)
    
    # Low stock highlight for Warehouse
    show_low_stock = request.user.role.role_name in ['Admin', 'Warehouse']
    
    return render(request, 'materials/material_list.html', {
        'materials': materials,
        'categories': Category.objects.all(),
        'search_query': search_query,
        'category_filter': category_filter,
        'show_low_stock': show_low_stock,
        'can_edit': request.user.role.role_name in ['Admin', 'Warehouse']
    })

@materials_access_required
def material_detail(request, material_id):
    material = get_object_or_404(
        Material.objects.select_related('category', 'supplier'),
        pk=material_id
    )
    
    show_cost = request.user.role.role_name in ['Admin', 'Warehouse']
    can_edit = request.user.role.role_name in ['Admin', 'Warehouse']
    recent_transactions = material.transactions.select_related('user').order_by('-transaction_date')[:10]
    
    # 👇 Smart back URL: uses 'next' param, then HTTP_REFERER, then fallback
    back_url = request.GET.get('next') or request.META.get('HTTP_REFERER')
    if not back_url or 'logout' in str(back_url):
        back_url = reverse('materials:material_list')
    
    return render(request, 'materials/material_detail.html', {
        'material': material,
        'show_cost': show_cost,
        'can_edit': can_edit,
        'recent_transactions': recent_transactions,
        'back_url': back_url  # 👈 Pass to template
    })