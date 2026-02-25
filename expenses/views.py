from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from datetime import date, timedelta
import json
from .models import Expense, Category
from .forms import RegisterForm, ExpenseForm, CategoryForm


# AUTH VIEWS
def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            # Create default categories for new user
            defaults = [('Food', '🍔'), ('Transport', '🚗'), ('Shopping', '🛍️'),
                        ('Bills', '💡'), ('Health', '💊'), ('Entertainment', '🎬')]
            for name, icon in defaults:
                Category.objects.create(name=name, icon=icon, user=user)
            return redirect('dashboard')
    else:
        form = RegisterForm()
    return render(request, 'auth/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid credentials')
    return render(request, 'auth/login.html')


def logout_view(request):
    logout(request)
    return redirect('login')


# DASHBOARD
@login_required
def dashboard(request):
    today = date.today()
    this_month = Expense.objects.filter(user=request.user, date__month=today.month, date__year=today.year)
    
    total = this_month.aggregate(Sum('amount'))['amount__sum'] or 0
    recent = this_month.order_by('-date')[:5]

    # Chart data - spending by category
    cat_data = this_month.values('category__name').annotate(total=Sum('amount'))
    chart_labels = json.dumps([c['category__name'] for c in cat_data])
    chart_values = json.dumps([float(c['total']) for c in cat_data])

    return render(request, 'expenses/dashboard.html', {
        'total': total,
        'recent': recent,
        'chart_labels': chart_labels,
        'chart_values': chart_values,
        'month': today.strftime('%B %Y'),
    })


# EXPENSE CRUD
@login_required
def expense_list(request):
    expenses = Expense.objects.filter(user=request.user)
    
    # Filters
    category = request.GET.get('category')
    month = request.GET.get('month')
    if category:
        expenses = expenses.filter(category__id=category)
    if month:
        expenses = expenses.filter(date__month=month)

    total = expenses.aggregate(Sum('amount'))['amount__sum'] or 0
    categories = Category.objects.filter(user=request.user)

    return render(request, 'expenses/expense_list.html', {
        'expenses': expenses,
        'total': total,
        'categories': categories,
    })


@login_required
def add_expense(request):
    if request.method == 'POST':
        form = ExpenseForm(request.user, request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            messages.success(request, 'Expense added!')
            return redirect('expense_list')
    else:
        form = ExpenseForm(request.user)
    return render(request, 'expenses/expense_form.html', {'form': form, 'action': 'Add'})


@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        form = ExpenseForm(request.user, request.POST, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expense updated!')
            return redirect('expense_list')
    else:
        form = ExpenseForm(request.user, instance=expense)
    return render(request, 'expenses/expense_form.html', {'form': form, 'action': 'Edit'})


@login_required
def delete_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        expense.delete()
        messages.success(request, 'Expense deleted!')
        return redirect('expense_list')
    return render(request, 'expenses/confirm_delete.html', {'expense': expense})


# CATEGORIES
@login_required
def category_list(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save(commit=False)
            cat.user = request.user
            cat.save()
            messages.success(request, 'Category added!')
            return redirect('category_list')
    else:
        form = CategoryForm()
    categories = Category.objects.filter(user=request.user)
    return render(request, 'expenses/category_list.html', {'categories': categories, 'form': form})