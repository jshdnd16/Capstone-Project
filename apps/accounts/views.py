# apps/accounts/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.db import transaction
from django.contrib.auth.hashers import make_password
from .models import User, Role, TransactionLog
from django.db.models import Sum, F
from apps.inventory.models import Inventory, InventoryTransaction

# ============================================================================
# AUTHENTICATION
# ============================================================================
def custom_login(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard') # Updated namespace
    
    error = None
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        
        if username and password:
            user = authenticate(request, username=username, password=password)
            if user:
                if user.is_active and user.status == 'Active':
                    login(request, user)
                    try:
                        TransactionLog.objects.create(
                            user=user, action_type='LOGIN', 
                            description=f'Login: {username}', 
                            ip_address=request.META.get('REMOTE_ADDR')
                        )
                    except: pass
                    messages.success(request, f'Welcome, {user.fullname}!')
                    return redirect('accounts:dashboard') # Updated namespace
                error = 'Account inactive. Contact Admin.'
            else:
                error = 'Invalid credentials.'
        else:
            error = 'Enter username and password.'
    return render(request, 'registration/login.html', {'error': error})

def custom_logout(request):
    if request.user.is_authenticated:
        try:
            TransactionLog.objects.create(
                user=request.user, action_type='LOGOUT', 
                description=f'Logout: {request.user.username}', 
                ip_address=request.META.get('REMOTE_ADDR')
            )
        except: pass
    logout(request)
    return redirect('accounts:login') # Updated namespace

@login_required
def dashboard(request):
    try:
        return render(request, 'accounts/dashboard.html')
    except:
        return render(request, 'base.html', {'user': request.user, 'content': 'Dashboard loaded (template missing)'})

# ============================================================================
# ADMIN ONLY
# ============================================================================
def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role.role_name != 'Admin':
            messages.error(request, 'Admin access required.')
            return redirect('accounts:dashboard') # Updated namespace
        return view_func(request, *args, **kwargs)
    return wrapper

@admin_required
def user_list(request):
    users = User.objects.select_related('role').all()
    q = request.GET.get('q', '')
    if q: users = users.filter(Q(username__icontains=q) | Q(fullname__icontains=q) | Q(email__icontains=q))
    return render(request, 'accounts/user_list.html', {'users': users, 'search_query': q})

@admin_required
def user_create(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        p1 = request.POST.get('password1', '')
        p2 = request.POST.get('password2', '')
        fullname = request.POST.get('fullname', '').strip()
        role_id = request.POST.get('role')
        dept = request.POST.get('department')
        is_active = request.POST.get('is_active') == 'on'
        
        errors = []
        if not all([username, email, fullname, role_id, dept, p1]): errors.append('All required fields missing.')
        if p1 != p2: errors.append('Passwords mismatch.')
        if len(p1) < 8: errors.append('Password too short.')
        if User.objects.filter(username=username).exists(): errors.append('Username exists.')
        if User.objects.filter(email=email).exists(): errors.append('Email exists.')
        
        if errors:
            for e in errors: messages.error(request, e)
        else:
            try:
                with transaction.atomic():
                    role = Role.objects.get(pk=role_id)
                    user = User.objects.create_user(
                        username=username, email=email, password=p1, fullname=fullname, 
                        role=role, department=dept, is_active=is_active, 
                        status='Active' if is_active else 'Inactive', created_by=request.user
                    )
                    TransactionLog.objects.create(
                        user=request.user, action_type='CREATE_USER', 
                        description=f'Created: {username}', 
                        ip_address=request.META.get('REMOTE_ADDR')
                    )
                    messages.success(request, f'User {username} created!')
                    return redirect('accounts:user_detail', user_id=user.user_id)
            except Exception as e: messages.error(request, str(e))
    return render(request, 'accounts/user_create.html', {'roles': Role.objects.all()})

@admin_required
def user_detail(request, user_id):
    user = get_object_or_404(User.objects.select_related('role'), pk=user_id)
    logs = TransactionLog.objects.filter(user=user).order_by('-created_at')[:20]
    return render(request, 'accounts/user_detail.html', {'profile_user': user, 'recent_logs': logs})

@admin_required
def user_toggle_status(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    user.is_active = not user.is_active
    user.status = 'Active' if user.is_active else 'Inactive'
    user.save()
    TransactionLog.objects.create(
        user=request.user, action_type='UPDATE_USER', 
        description=f'{"Activated" if user.is_active else "Deactivated"}: {user.username}', 
        ip_address=request.META.get('REMOTE_ADDR')
    )
    messages.success(request, f'User {user.username} {"activated" if user.is_active else "deactivated"}.')
    return redirect('accounts:user_list') # Updated namespace

@login_required
def dashboard(request):
    """Primary Dashboard - Shows inventory stats & alerts to all roles"""
    # Inventory stats
    total_items = Inventory.objects.count()
    total_value = Inventory.objects.aggregate(
        total=Sum(F('quantity') * F('material__selling_price'))
    )['total'] or 0
    
    # Low stock alerts (visible to all)
    low_stock = Inventory.objects.filter(
        quantity__lt=F('material__reorder_level')
    ).select_related('material')[:10]
    
    # Recent transactions
    recent = InventoryTransaction.objects.select_related(
        'material', 'user'
    ).order_by('-transaction_date')[:10]
    
    # Role-based permissions
    can_manage = request.user.role.role_name in ['Admin', 'Warehouse']
    
    return render(request, 'accounts/dashboard.html', {
        'total_items': total_items,
        'total_value': total_value,
        'low_stock': low_stock,
        'recent_transactions': recent,
        'can_manage': can_manage
    })