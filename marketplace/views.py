from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from .models import Profile, Product, Order

# --- 1. CORE & NAVIGATION VIEWS ---

def homepage(request):
    """
    Renders the platform's root landing page while ensuring 
    the base translation locale configuration is safely initialized.
    """
    if 'platform_language' not in request.session:
        request.session['platform_language'] = 'en'
        
    return render(request, 'marketplace/index.html')


def set_language_view(request):
    """
    Saves the user's explicit language preference context into their active 
    session state registry, then redirects them back to their previous viewport.
    """
    lang = request.GET.get('lang', 'en')
    if lang in ['en', 'fr', 'ar']:
        request.session['platform_language'] = lang
    
    return redirect(request.META.get('HTTP_REFERER', 'homepage'))


# --- 2. AUTHENTICATION MANAGEMENT ---

def register_view(request):
    """
    Processes custom registration inputs directly, handling profile generation 
    and resolving potential database integrity duplications seamlessly.
    """
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        chosen_role = request.POST.get('role', 'buyer')  # Core fallback default

        if User.objects.filter(username=username).exists():
            return render(request, 'marketplace/register.html', {
                'error': 'That username is already taken. Please try another one.'
            })

        user = User.objects.create_user(username=username, email=email, password=password)

        # Clear out any underlying auto-generated profile instances before setting custom state
        Profile.objects.filter(user=user).delete()
        Profile.objects.create(user=user, role=chosen_role)

        login(request, user)
        return redirect('dashboard')

    return render(request, 'marketplace/register.html')


def login_view(request):
    """ Logs returning users into their specific interface targets. """
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('dashboard')
    else:
        form = AuthenticationForm()
    return render(request, 'marketplace/login.html', {'form': form})


def logout_view(request):
    """ Destroys the active session context state and returns to home. """
    logout(request)
    return redirect('homepage')


# --- 3. MARKETPLACE & ECOSYSTEM PRODUCT VIEWS ---

def browse_products_view(request):
    """ 
    Pulls chronological open listing cards directly into global browse directory view. 
    EXCLUDES the logged-in user's own items so they don't see or buy their own contracts.
    """
    if request.user.is_authenticated:
        #  FIXED: Only show contracts created by OTHER users
        products = Product.objects.exclude(seller=request.user).order_by('-created_at')
    else:
        # Fallback for anonymous visitors (show everything)
        products = Product.objects.all().order_by('-created_at')
        
    return render(request, 'marketplace/browse.html', {'products': products})


@login_required
def create_product_view(request):
    """ Allows authenticated sellers to publish product listings with built-in fallbacks. """
    try:
        if request.user.profile.role != 'seller':
            return redirect('browse_products')
    except Profile.DoesNotExist:
        return redirect('browse_products')

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        price = request.POST.get('price')
        delivery_time_days = request.POST.get('delivery_time_days')
        
        # Fallback handling to prevent database structural exceptions
        if not delivery_time_days or delivery_time_days.strip() == '':
            delivery_time_days = 1

        if not price or price.strip() == '':
            price = 0.00

        Product.objects.create(
            seller=request.user,
            title=title,
            description=description,
            price=price,
            delivery_time_days=delivery_time_days
        )
        return redirect('browse_products')

    return render(request, 'marketplace/create_product.html')


# --- 4. SECURE ESCROW PIPELINES & USER DASHBOARDS ---

@login_required
def initiate_escrow_view(request, product_id):
    """ Creates a binding escrow order container tracking contract capital distribution. """
    product = get_object_or_404(Product, id=product_id)
    
    # Block immediate system self-purchasing models
    if product.seller == request.user:
        return redirect('browse_products')

    Order.objects.create(
        product=product,
        buyer=request.user,
        seller=product.seller,
        amount=product.price,
        status='in_escrow'
    )
    return redirect('dashboard')


@login_required
def dashboard_view(request):
    """ Maps user metrics directly onto customized analytical control tracking cards. """
    try:
        role = request.user.profile.role
    except Profile.DoesNotExist:
        role = 'buyer'

    if role == 'seller':
        my_products = Product.objects.filter(seller=request.user)
        incoming_orders = Order.objects.filter(seller=request.user).order_by('-created_at')
        return render(request, 'marketplace/dashboard.html', {
            'role': role,
            'my_products': my_products,
            'incoming_orders': incoming_orders
        })
    else:
        my_orders = Order.objects.filter(buyer=request.user).order_by('-created_at')
        return render(request, 'marketplace/dashboard.html', {
            'role': role,
            'my_orders': my_orders
        })


@login_required
def release_funds_view(request, order_id):
    """ Explicitly updates localized order records to release funds. """
    order = get_object_or_404(Order, id=order_id, buyer=request.user)
    
    if order.status == 'in_escrow':
        order.status = 'released'
        order.save()
        
    return redirect('dashboard')


# --- 5. ACCOUNT PROFILE AND SECURITY CONTROL VIEWS ---

@login_required
def settings_view(request):
    """ Controls profile mutation routines alongside cryptographic password modifications. """
    if request.method == 'POST':
        action = request.POST.get('action')
        
        # Action Block 1: Basic Identity & Ecosystem Target Roles
        if action == 'update_profile':
            email = request.POST.get('email', '').strip()
            role = request.POST.get('role', '')
            
            if email:
                request.user.email = email
                request.user.save()
            
            if hasattr(request.user, 'profile') and role in ['buyer', 'seller']:
                request.user.profile.role = role
                request.user.profile.save()
                
            messages.success(request, "Your profile details have been updated successfully!")
            return redirect('settings')
            
        # Action Block 2: Interactive Cryptographic Pass Modification Routines
        elif action == 'change_password':
            old_pass = request.POST.get('old_password')
            new_pass = request.POST.get('new_password')
            confirm_pass = request.POST.get('confirm_password')
            
            if not request.user.check_password(old_pass):
                messages.error(request, "Your current password was entered incorrectly.")
            elif new_pass != confirm_pass:
                messages.error(request, "The new passwords do not match.")
            elif len(new_pass) < 6:
                messages.error(request, "Your new password must be at least 6 characters long.")
            else:
                request.user.set_password(new_pass)
                request.user.save()
                # Refresh session states to retain auth states actively across view mutations
                update_session_auth_hash(request, request.user)
                messages.success(request, "Your account password has been updated securely!")
                return redirect('settings')

    return render(request, 'marketplace/settings.html')
# Add this at the bottom of your views.py file
@login_required
def delete_product_view(request, product_id):
    """ Safely validates ownership and removes an unneeded listing from the system. """
    # Find the product or crash safely with a 404 error if it doesn't exist
    product = get_object_or_404(Product, id=product_id)
    
    # Security Guardrail: Make sure ONLY the seller who made it can delete it
    if product.seller == request.user:
        product.delete()
        messages.success(request, "Contract successfully deleted!")
    else:
        messages.error(request, "You do not have permission to delete this contract.")
        
    return redirect('dashboard')