# apps/accounts/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Role, TransactionLog

# ============================================================================
# ROLE ADMIN (Simple list view)
# ============================================================================
@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['role_name', 'created_at']
    search_fields = ['role_name']
    ordering = ['role_name']


# ============================================================================
# CUSTOM USER ADMIN (With our custom fields)
# ============================================================================
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    # Fields to display in the list view
    list_display = ['username', 'fullname', 'email', 'role', 'department', 'status', 'is_active', 'created_at']
    list_filter = ['role', 'department', 'status', 'is_active', 'is_staff']
    search_fields = ['username', 'fullname', 'email']
    ordering = ['-created_at']
    
    # Fields shown when creating a new user
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 
                      'fullname', 'role', 'department', 'status'),
        }),
    )
    
    # Fields shown when editing an existing user
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Mitra PWA Info', {
            'fields': ('fullname', 'role', 'department', 'status', 'created_by')
        }),
    )
    
    # Make some fields read-only
    readonly_fields = ['created_at', 'last_login', 'date_joined']


# ============================================================================
# TRANSACTION LOG ADMIN (Audit trail - read only)
# ============================================================================
@admin.register(TransactionLog)
class TransactionLogAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'user', 'action_type', 'table_affected', 'description']
    list_filter = ['action_type', 'table_affected', 'created_at']
    search_fields = ['description', 'user__username', 'ip_address']
    readonly_fields = [
        'user', 'action_type', 'table_affected', 'record_id', 
        'description', 'ip_address', 'created_at'
    ]
    ordering = ['-created_at']
    
    # Prevent admins from creating/editing/deleting logs manually
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False
    
    def has_delete_permission(self, request, obj=None):
        return False


# ============================================================================
# UNREGISTER DEFAULT GROUPS (Optional - simplifies admin)
# ============================================================================
# from django.contrib.auth.models import Group
# admin.site.unregister(Group)