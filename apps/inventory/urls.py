# apps/inventory/urls.py
from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    path('list/', views.inventory_list, name='inventory_list'),
    path('record/', views.record_transaction, name='record_transaction'),
]