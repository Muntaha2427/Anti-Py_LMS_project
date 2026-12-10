from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User as AuthUser
from django.db import transaction
from django.utils import timezone
from django.shortcuts import get_list_or_404
from django.views.decorators.http import require_POST
from functools import wraps

from library_app.models import User as LibraryUser
from library_app.models import Book, Category, Borrowing, User as LibraryUser



def register(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not username or not email or not password:
            messages.error(request, 'All fields are required.')
            return redirect('register')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return redirect('register')

        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters.')
            return redirect('register')

        if AuthUser.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return redirect('register')

        if AuthUser.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')
            return redirect('register')

        try:
            with transaction.atomic():
                auth_user = AuthUser.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )

                LibraryUser.objects.create(
                    username=username,
                    email=email,
                    password=auth_user.password,
                    role='Member',
                    account_status='Active',
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                    first_name='',
                    last_name='',
                    date_joined=timezone.now(),
                    auth_user_id=auth_user.id
                )

            messages.success(request, 'Registration successful. Please login.')
            return redirect('login')

        except Exception:
            messages.error(request, 'Registration failed. Please check the database.')
            return redirect('register')

    return render(request, 'accounts/register.html')


def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        auth_user = authenticate(
            request,
            username=username,
            password=password
        )

        if auth_user is not None:
            try:
                profile = LibraryUser.objects.get(
                    auth_user_id=auth_user.id
                )

                if profile.account_status != 'Active':
                    messages.error(request, 'Your library account is inactive.')
                    return redirect('login')

                if not profile.is_active:
                    messages.error(request, 'Your library account is disabled.')
                    return redirect('login')

                login(request, auth_user)
                return redirect('dashboard')

            except LibraryUser.DoesNotExist:
                messages.error(request, 'Library profile not found.')
                return redirect('login')

        messages.error(request, 'Invalid username or password.')

    return render(request, 'accounts/login.html')



@login_required
def dashboard(request):
    
    try:
        profile = LibraryUser.objects.get(
            auth_user_id=request.user.id
        )
    except LibraryUser.DoesNotExist:
        logout(request)
        messages.error(request, 'Library profile not found.')
        return redirect('login')

    if profile.account_status != 'Active' or not profile.is_active:
        logout(request)
        messages.error(request, 'Your account is inactive.')
        return redirect('login')

    today = timezone.now()

    context = {
        'profile': profile,
        'total_books': Book.objects.count(),
        'available_books': Book.objects.filter(
            availability_status='Available'
        ).count(),
        'total_categories': Category.objects.count(),
    }

    if profile.role in ['Admin', 'Librarian']:
        context.update({
            'total_members': LibraryUser.objects.filter(
                role='Member'
            ).count(),
            'active_loans': Borrowing.objects.filter(
                status='Issued'
            ).count(),
            'overdue_loans': Borrowing.objects.filter(
                status='Issued',
                expected_return_date__lt=today,
                actual_return_date__isnull=True
            ).count(),
        })

    if profile.role == 'Member':
        my_loans = Borrowing.objects.filter(member=profile)

        context.update({
            'my_active_loans': my_loans.filter(
                status='Issued'
            ).count(),
            'my_overdue_loans': my_loans.filter(
                status='Issued',
                expected_return_date__lt=today,
                actual_return_date__isnull=True
            ).count(),
        })

    return render(
        request,
        'accounts/dashboard.html',
        context
    )



@login_required
def user_logout(request):
    logout(request)
    return redirect('login')


def staff_entry(request, role):
    role = role.capitalize()

    # Only Admin and Librarian roles are allowed
    if role not in ['Admin', 'Librarian']:
        return redirect('welcome')

    # If user is not logged in, send to login page
    if not request.user.is_authenticated:
        return redirect('login')

    # Find the library profile
    try:
        profile = LibraryUser.objects.get(
            auth_user_id=request.user.id
        )
    except LibraryUser.DoesNotExist:
        logout(request)
        messages.error(request, 'Library profile not found.')
        return redirect('login')

    # Check role and account status
    if (
        profile.role != role
        or profile.account_status != 'Active'
        or not profile.is_active
    ):
        return render(
            request,
            'accounts/access_denied.html',
            {'role': role},
            status=403
        )

    # Redirect authorized users
    if role == 'Admin':
        return redirect('admin_dashboard')

    return redirect('dashboard')

def welcome(request):
    return render(request, 'accounts/welcome.html')


def admin_only(view_func):
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):

        try:
            profile = LibraryUser.objects.get(
                auth_user_id=request.user.id
            )

        except LibraryUser.DoesNotExist:
            logout(request)
            messages.error(request, 'Library profile not found.')
            return redirect('login')

        if (
            profile.role != 'Admin'
            or profile.account_status != 'Active'
            or not profile.is_active
        ):
            return render(
                request,
                'accounts/access_denied.html',
                {'role': 'Admin'},
                status=403
            )

        return view_func(request, *args, **kwargs)

    return wrapper


@login_required
def admin_dashboard(request):

    try:
        profile = LibraryUser.objects.get(
            auth_user_id=request.user.id
        )

    except LibraryUser.DoesNotExist:
        logout(request)
        messages.error(request, 'Library profile not found.')
        return redirect('login')

    # Check Admin permission and account status
    if (
        profile.role != 'Admin'
        or profile.account_status != 'Active'
        or not profile.is_active
    ):
        return render(
            request,
            'accounts/access_denied.html',
            {'role': 'Admin'},
            status=403
        )

    today = timezone.now()

    context = {
        'profile': profile,

        'total_books': Book.objects.count(),

        'available_books': Book.objects.filter(
            availability_status='Available'
        ).count(),

        'total_categories': Category.objects.count(),

        'total_members': LibraryUser.objects.filter(
            role='Member'
        ).count(),

        'total_librarians': LibraryUser.objects.filter(
            role='Librarian'
        ).count(),

        'active_loans': Borrowing.objects.filter(
            status='Issued'
        ).count(),

        'overdue_loans': Borrowing.objects.filter(
            status='Issued',
            expected_return_date__lt=today,
            actual_return_date__isnull=True
        ).count(),
    }

    return render(
        request,
        'accounts/admin_dashboard.html',
        context
    )
