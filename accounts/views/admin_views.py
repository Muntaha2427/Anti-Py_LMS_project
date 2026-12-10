
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.models import User as AuthUser
from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone

from library_app.models import User, Category, Book, Borrowing
from accounts.services.permissions import admin_required

# -------------------------
# CATEGORY MANAGEMENT
# -------------------------

@admin_required
def category_list(request):
    query = request.GET.get('q', '').strip()

    categories = Category.objects.all().order_by('category_name')

    if query:
        categories = categories.filter(
            Q(category_name__icontains=query) |
            Q(description__icontains=query)
        )

    return render(request, 'accounts/admin/category_list.html', {
        'categories': categories,
        'query': query,
    })

@admin_required
def category_add(request):
    if request.method == 'POST':
        name = request.POST.get('category_name', '').strip()
        description = request.POST.get('description', '').strip()

        if not name:
            messages.error(request, 'Category name is required.')
        elif Category.objects.filter(category_name__iexact=name).exists():
            messages.error(request, 'Category already exists.')
        else:
            Category.objects.create(
                category_name=name,
                description=description
            )
            messages.success(request, 'Category added successfully.')
            return redirect('category_list')

    return render(request, 'accounts/admin/category_form.html', {
        'page_title': 'Add Category'
    })

@admin_required
def category_edit(request, category_id):
    category = get_object_or_404(Category, category_id=category_id)

    if request.method == 'POST':
        name = request.POST.get('category_name', '').strip()
        description = request.POST.get('description', '').strip()

        duplicate = Category.objects.filter(
            category_name__iexact=name
        ).exclude(category_id=category_id).exists()

        if not name:
            messages.error(request, 'Category name is required.')
        elif duplicate:
            messages.error(request, 'This category name already exists.')
        else:
            category.category_name = name
            category.description = description
            category.save(update_fields=['category_name', 'description'])

            messages.success(request, 'Category updated successfully.')
            return redirect('category_list')

    return render(request, 'accounts/admin/category_form.html', {
        'page_title': 'Edit Category',
        'category': category,
    })

@admin_required
def category_delete(request, category_id):
    category = get_object_or_404(Category, category_id=category_id)

    if request.method == 'POST':
        if Book.objects.filter(category_id=category_id).exists():
            messages.error(
                request,
                'This category has books. Reassign those books before deleting it.'
            )
        else:
            category.delete()
            messages.success(request, 'Category deleted successfully.')

    return redirect('category_list')

# -------------------------
# USER MANAGEMENT
# -------------------------

@admin_required
def user_list(request):
    query = request.GET.get('q', '').strip()
    role = request.GET.get('role', '').strip()
    status = request.GET.get('status', '').strip()

    users = User.objects.all().order_by('-date_joined')

    if query:
        users = users.filter(
            Q(username__icontains=query) |
            Q(email__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )

    if role in ['Admin', 'Librarian', 'Member']:
        users = users.filter(role=role)

    if status in ['Active', 'Inactive']:
        users = users.filter(account_status=status)

    return render(request, 'accounts/admin/user_list.html', {
        'users': users,
        'query': query,
        'selected_role': role,
        'selected_status': status,
    })


@admin_required
def librarian_add(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        address = request.POST.get('address', '').strip()

        if not username or not email or not password:
            messages.error(
                request,
                'Username, email and password are required.'
            )

        elif len(password) < 8:
            messages.error(
                request,
                'Password must be at least 8 characters.'
            )

        elif password != confirm_password:
            messages.error(
                request,
                'Passwords do not match.'
            )

        elif AuthUser.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')

        elif AuthUser.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')

        else:
            try:
                with transaction.atomic():

                    auth_user = AuthUser.objects.create_user(
                        username=username,
                        email=email,
                        password=password,
                        first_name=first_name,
                        last_name=last_name
                    )

                    User.objects.create(
                        username=username,
                        email=email,
                        password=auth_user.password,
                        role='Librarian',
                        account_status='Active',
                        is_active=True,
                        is_staff=False,
                        is_superuser=False,
                        first_name=first_name,
                        last_name=last_name,
                        address=address,
                        date_joined=timezone.now(),
                        auth_user_id=auth_user.id
                    )

                messages.success(
                    request,
                    'Librarian account created successfully.'
                )
                return redirect('user_list')

            except Exception as e:
                messages.error(
                    request,
                    f'Could not create librarian: {e}'
                )

    return render(
        request,
        'accounts/admin/librarian_form.html'
    )


@admin_required
def user_update(request, user_id):
    profile = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        role = request.POST.get('role', '').strip()
        status = request.POST.get('status', '').strip()

        if role not in ['Member', 'Librarian', 'Admin']:
            messages.error(request, 'Invalid role.')
            return redirect('user_list')

        if status not in ['Active', 'Inactive']:
            messages.error(request, 'Invalid account status.')
            return redirect('user_list')

        # Protect the currently logged-in Admin account.
        if profile.auth_user_id == request.user.id:
            messages.error(request, 'You cannot change your own account here.')
            return redirect('user_list')

        # Do not allow changing another Admin's role or status here.
        if profile.role == 'Admin':
            messages.error(request, 'Admin accounts cannot be changed here.')
            return redirect('user_list')

        profile.role = role
        profile.account_status = status
        profile.is_active = (status == 'Active')
        profile.save(update_fields=[
            'role', 'account_status', 'is_active'
        ])

        # Keep Django authentication account status synchronized.
        if profile.auth_user_id:
            AuthUser.objects.filter(id=profile.auth_user_id).update(
                is_active=profile.is_active
            )

        messages.success(request, 'User account updated successfully.')

    return redirect('user_list')


@admin_required
def user_detail(request, user_id):
    selected_user = get_object_or_404(User, id=user_id)

    #password hidden.
    user_info = {
        'id': selected_user.id,
        'username': selected_user.username,
        'first_name': selected_user.first_name,
        'last_name': selected_user.last_name,
        'email': selected_user.email,
        'role': selected_user.role,
        'address': selected_user.address,
        'account_status': selected_user.account_status,
        'is_active': selected_user.is_active,
        'is_staff': selected_user.is_staff,
        'is_superuser': selected_user.is_superuser,
        'date_joined': selected_user.date_joined,
        'last_login': selected_user.last_login,
    }

    return render(
        request,
        'accounts/admin/user_detail.html',
        {
            'selected_user': user_info,
        }
    )


# -------------------------
# SYSTEM REPORTS
# -------------------------


@admin_required
def admin_reports(request):
    today = timezone.now()

    category_summary = Category.objects.annotate(
        book_count=Count('books')
    ).order_by('category_name')

    total_books = Book.objects.count()
    total_members = User.objects.filter(role='Member').count()
    total_librarians = User.objects.filter(role='Librarian').count()
    total_loans = Borrowing.objects.count()

    active_loans = Borrowing.objects.filter(
        status='Issued'
    ).count()

    overdue_loans = Borrowing.objects.filter(
        status='Issued',
        expected_return_date__lt=today,
        actual_return_date__isnull=True
    ).count()

    returned_loans = Borrowing.objects.filter(
        status='Returned'
    ).count()

    context = {
        'total_books': total_books,
        'available_books': Book.objects.filter(
            availability_status='Available'
        ).count(),
        'total_categories': Category.objects.count(),
        'total_members': total_members,
        'total_librarians': total_librarians,
        'active_users': User.objects.filter(
            account_status='Active',
            is_active=True
        ).count(),
        'inactive_users': User.objects.filter(
            account_status='Inactive'
        ).count(),
        'total_loans': total_loans,
        'active_loans': active_loans,
        'overdue_loans': overdue_loans,
        'recent_loans': Borrowing.objects.select_related(
            'member', 'book'
        ).order_by('-issue_date')[:10],
        'category_summary': category_summary,

        'chart_data': {
            'categories': [
                item.category_name for item in category_summary
            ],
            'category_books': [
                item.book_count for item in category_summary
            ],
            'loan_labels': [
                'Issued',
                'Returned',
                'Overdue'
            ],
            'loan_values': [
                active_loans,
                returned_loans,
                overdue_loans
            ],
            'user_labels': [
                'Members',
                'Librarians',
                'Admins'
            ],
            'user_values': [
                total_members,
                total_librarians,
                User.objects.filter(role='Admin').count()
            ],
        },
    }

    return render(
        request,
        'accounts/admin/reports.html',
        context
    )
