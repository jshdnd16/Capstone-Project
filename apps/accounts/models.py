# apps/accounts/models.py
from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.utils import timezone

# ============================================================================
# ROLE MANAGEMENT
# ============================================================================
class Role(models.Model):
    ROLE_CHOICES = [
        ('Admin', 'Admin'), ('Sales', 'Sales'), ('Architect', 'Architect'),
        ('Warehouse', 'Warehouse'), ('Driver', 'Driver'),
    ]
    role_id = models.AutoField(primary_key=True)
    role_name = models.CharField(max_length=50, unique=True, choices=ROLE_CHOICES)
    permissions = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.role_name
    
    class Meta:
        db_table = 'roles'


# ============================================================================
# CUSTOM USER MANAGER (Fixes createsuperuser IntegrityError)
# ============================================================================
class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        # Auto-create & assign Admin role
        role, _ = Role.objects.get_or_create(
            role_name='Admin', 
            defaults={'permissions': {}}
        )
        extra_fields.setdefault('role', role)
        extra_fields.setdefault('department', 'Admin')
        extra_fields.setdefault('fullname', 'System Administrator')
        
        return super().create_superuser(username, email, password, **extra_fields)


# ============================================================================
# CUSTOM USER MODEL
# ============================================================================
class User(AbstractUser):
    objects = CustomUserManager()  # 👈 CRITICAL: Links the manager above
    
    user_id = models.AutoField(primary_key=True)
    fullname = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    role = models.ForeignKey(Role, on_delete=models.PROTECT, db_column='role_id')
    department = models.CharField(
        max_length=50,
        choices=[('Sales','Sales'), ('Architecture','Architecture'), 
                 ('Warehouse','Warehouse'), ('Logistics','Logistics'), ('Admin','Admin')]
    )
    status = models.CharField(max_length=20, default='Active', choices=[('Active','Active'), ('Inactive','Inactive')])
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_users')
    is_active = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.username} ({self.role.role_name if self.role_id else 'No Role'})"
    
    class Meta:
        db_table = 'users'
        ordering = ['-created_at']


# ============================================================================
# AUDIT LOG
# ============================================================================
class TransactionLog(models.Model):
    ACTION_CHOICES = [
        ('LOGIN','Login'), ('LOGOUT','Logout'), ('CREATE_USER','Create User'),
        ('UPDATE_USER','Update User'), ('VIEW_SENSITIVE','View Sensitive Data'),
    ]
    log_id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column='user_id', null=True, blank=True)
    action_type = models.CharField(max_length=50, choices=ACTION_CHOICES)
    table_affected = models.CharField(max_length=100, blank=True)
    record_id = models.IntegerField(blank=True, null=True)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username if self.user else 'Unknown'} - {self.action_type}"
    
    class Meta:
        db_table = 'transaction_logs'
        ordering = ['-created_at']