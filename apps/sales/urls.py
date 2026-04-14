# apps/sales/urls.py
from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    path('clients/', views.client_list, name='client_list'),
    path('clients/create/', views.client_create, name='client_create'),
    path('orders/', views.order_list, name='order_list'),
    path('orders/create/', views.order_create, name='order_create'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('orders/<int:order_id>/status/', views.update_order_status, name='update_order_status'),
    path('orders/<int:order_id>/edit/', views.order_edit, name='order_edit'),  # 👈 ADD THIS
        path('orders/<int:order_id>/payment/', views.update_payment_status, name='update_payment_status'),  # 👈 ADD THIS
]