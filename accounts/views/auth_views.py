
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.models import User as AuthUser
from django.db import transaction
from django.utils import timezone
from django.shortcuts import render
from library_app.models import Book, User as LibraryUser, Borrowing, Category,Member


def welcome(request):
    context = {
        'total_books': Book.objects.count(),

        'total_members': LibraryUser.objects.filter(
            role='Member'
        ).count(),

        'books_borrowed': Borrowing.objects.filter(
            status='Issued',
            actual_return_date__isnull=True
        ).count(),

        'categories': Category.objects.all().order_by(
            'category_name'
        ),
    }

    return render(
        request,
        'accounts/welcome.html',
        context
    )



def register(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not first_name or not last_name or not username or not email or not password:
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

                # Django authentication user
                auth_user = AuthUser.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name
                )

                # Library profile
                library_user = LibraryUser.objects.create(
                    username=username,
                    email=email,
                    password=auth_user.password,
                    role='Member',
                    account_status='Active',
                    is_active=True,
                    is_staff=False,
                    is_superuser=False,
                    first_name=first_name,
                    last_name=last_name,
                    date_joined=timezone.now(),
                    auth_user_id=auth_user.id
                )

                # New Member table
                Member.objects.create(
                    user_id=library_user.id,
                    first_name=library_user.first_name,
                    last_name=library_user.last_name,
                    address=library_user.address,
                    email=library_user.email,
                    username=library_user.username,
                    account_status='Active',
                    date_joined=library_user.date_joined
                )

            messages.success(
                request,
                'Registration successful. Please login.'
            )
            return redirect('login')

        except Exception as e:
            messages.error(
                request,
                f'Registration failed: {str(e)}'
            )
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

                if (
                    profile.account_status != 'Active'
                    or not profile.is_active
                ):
                    messages.error(
                        request,
                        'Your library account is inactive.'
                    )
                    return redirect('login')

                login(request, auth_user)

                request.session.set_expiry(60 * 60 * 24 * 14)

                if profile.role== 'Admin':
                    return redirect('admin_dashboard')
                elif profile.role== 'Librarian':
                    return redirect('librarian_dashboard')
                elif profile.role== 'Member':
                    return redirect('member_dashboard')

                logout(request)
                messages.error(
                    request,
                    'Invalid library account role.'
                )
                return redirect('login')

            except LibraryUser.DoesNotExist:
                messages.error(
                    request,
                    'Library profile not found.'
                )
                return redirect('login')

        messages.error(
            request,
            'Invalid username or password.'
        )

    return render(request, 'accounts/login.html')


def user_logout(request):
    logout(request)
    return redirect('login')


