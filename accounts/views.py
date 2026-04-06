from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Customer


# Signup View
def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Automatically create a Customer for the new user
            Customer.objects.create(user=user)
            login(request, user)
            messages.success(request, "Account created successfully!")
            return redirect('store:home')
    else:
        form = UserCreationForm()
    return render(request, 'accounts/signup.html', {'form': form})


# Login View
def user_login(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome {username}!")
                return redirect('store:home')
        messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})


# Logout View
@login_required
def user_logout(request):
    logout(request)
    messages.success(request, "You have successfully logged out.")
    return redirect('store:home')


# Profile View
@login_required
def profile(request):
    customer, _ = Customer.objects.get_or_create(user=request.user)
    orders = customer.orders.order_by('-created_at')[:5]
    return render(request, 'accounts/profile.html', {'orders': orders})
