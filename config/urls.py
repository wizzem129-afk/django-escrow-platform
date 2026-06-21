from django.contrib import admin
from django.urls import path
from marketplace.views import (
    homepage, register_view, login_view, logout_view, 
    create_product_view, browse_products_view, initiate_escrow_view, dashboard_view,
    release_funds_view, settings_view, set_language_view,
    delete_product_view  # <-- 1. ADDED delete_product_view HERE
)

urlpatterns = [
    # Admin Interface Route
    path('admin/', admin.site.urls), # Reverted back to .urls to ensure standard login access works safely
    
    # Core Marketplace Authentication & Navigation Routing
    path('', homepage, name='homepage'),
    path('register/', register_view, name='register'),
    path('login/', login_view, name='login'),     
    path('logout/', logout_view, name='logout'),   
    
    # Contract & Product Management Routing
    path('product/new/', create_product_view, name='create_product'),
    path('browse/', browse_products_view, name='browse_products'),
    
    # Secure Escrow & Ordering Pipeline Actions
    path('buy/<int:product_id>/', initiate_escrow_view, name='initiate_escrow'),
    path('dashboard/', dashboard_view, name='dashboard'),
    
    # Custom Escrow Release Routing Trigger
    path('order/<int:order_id>/release/', release_funds_view, name='release_funds'), 
    path('settings/', settings_view, name='settings'), 
    
    # Clean Language Selection Route
    path('set-language/', set_language_view, name='set_language'),
    
    # Clean Product Deletion Route
    path('product/<int:product_id>/delete/', delete_product_view, name='delete_product'), # <-- 2. FIXED: Removed 'views.' prefix!
]

