
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.db.models import DecimalField
from datetime import timedelta
from library_app.models import (
    User as LibraryUser,
    Book,
    Category,
    Borrowing,
    Fine,
    Notification,
)

from accounts.services.permissions import (
    get_active_profile,
    admin_required,
)
from library_app.models import Category

def get_dashboard_context(profile):
    today = timezone.now()

    context = {
        'profile': profile,
        'total_books': Book.objects.count(),
        'available_books': Book.objects.filter(
            availability_status='Available'
        ).count(),
        'total_categories': Category.objects.count(),
    }

    # Admin এবং Librarian-এর জন্য common dashboard data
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

            'recent_borrowings': Borrowing.objects.select_related(
                'member',
                'book'
            ).order_by('-issue_date')[:5],
        })

    # শুধু Admin-এর জন্য অতিরিক্ত তথ্য
    if profile.role == 'Admin':
        unpaid_fines = Fine.objects.filter(
            payment_status='Unpaid'
        ).aggregate(
            total=Coalesce(
                Sum('fine_amount'),
                0,
                output_field=DecimalField(
                    max_digits=12,
                    decimal_places=2
                )
            )
        )

        today_date = timezone.localdate()
        week_start = today_date - timedelta(days=6)
        month_start = today_date - timedelta(days=29)

        def get_analytics(start_date):
            return {
                'new_members': LibraryUser.objects.filter(
                    role='Member',
                    date_joined__date__gte=start_date,
                    date_joined__date__lte=today_date
                ).count(),

                'books_issued': Borrowing.objects.filter(
                    issue_date__date__gte=start_date,
                    issue_date__date__lte=today_date
                ).count(),

                'not_returned': Borrowing.objects.filter(
                    status='Issued',
                    expected_return_date__lt=timezone.now(),
                    actual_return_date__isnull=True
                ).count(),
            }

        context['analytics'] = {
            'today': get_analytics(today_date),
            'week': get_analytics(week_start),
            'month': get_analytics(month_start),
        }

        context.update({
            'total_admins': LibraryUser.objects.filter(
                role='Admin'
            ).count(),

            'total_librarians': LibraryUser.objects.filter(
                role='Librarian'
            ).count(),

            'total_users': LibraryUser.objects.count(),

            'unpaid_fine_amount': unpaid_fines['total'],

            'unpaid_fines_count': Fine.objects.filter(
                payment_status='Unpaid'
            ).count(),

            'recent_members': LibraryUser.objects.filter(
                role='Member'
            ).order_by('-date_joined')[:5],

            'recent_books': Book.objects.order_by(
                '-book_id'
            )[:5],
        })

    # শুধু Member-এর জন্য নিজের borrowing, fine ও notification
    elif profile.role == 'Member':
        my_loans = Borrowing.objects.filter(
            member=profile
        )

        unpaid_fines = Fine.objects.filter(
            loan__member=profile,
            payment_status='Unpaid'
        )

        my_notifications = Notification.objects.filter(
            member=profile
        )

        context.update({
            'my_active_loans': my_loans.filter(
                status='Issued',
                actual_return_date__isnull=True
            ).count(),

            'my_overdue_loans': my_loans.filter(
                status='Issued',
                expected_return_date__lt=today,
                actual_return_date__isnull=True
            ).count(),

            'my_unpaid_fines': unpaid_fines.count(),

            'my_unpaid_fine_amount': unpaid_fines.aggregate(
                total=Coalesce(
                    Sum('fine_amount'),
                    0,
                    output_field=DecimalField(
                        max_digits=12,
                        decimal_places=2
                    )
                )
            )['total'],

            'unread_notifications': my_notifications.filter(
                is_read=False
            ).count(),

            'recent_loans': my_loans.select_related(
                'book'
            ).order_by('-issue_date')[:5],
        })

    return context

@login_required
def dashboard(request):
    profile = get_active_profile(request)

    if profile is None:
        logout(request)
        messages.error(request, 'Your account is inactive.')
        return redirect('login')

    if profile.role == 'Admin':
        return redirect('admin_dashboard')

    elif profile.role == 'Librarian':
        return redirect('librarian_dashboard')

    return redirect('member_dashboard')


@admin_required
def admin_dashboard(request):
    profile = get_active_profile(request)

    if profile is None:
        logout(request)
        messages.error(request, 'Your account is inactive.')
        return redirect('login')

    context = get_dashboard_context(profile)

    return render(
        request,
        'accounts/admin_dashboard.html',
        context
    )


@login_required
def librarian_dashboard(request):
    profile = get_active_profile(request)

    if profile is None:
        logout(request)
        messages.error(request, 'Your account is inactive.')
        return redirect('login')

    if profile.role != 'Librarian':
        return render(
            request,
            'accounts/access_denied.html',
            {'required_roles': ['Librarian']},
            status=403
        )

    context = get_dashboard_context(profile)

    return render(
        request,
        'accounts/librarian_dashboard.html',
        context
    )


@login_required
def staff_entry(request, role):
    role = role.capitalize()

    if role not in ['Admin', 'Librarian', 'Member']:
        return redirect('welcome')

    profile = get_active_profile(request)

    if profile is None:
        logout(request)
        messages.error(request, 'Your account is inactive.')
        return redirect('login')

    if profile.role != role:
        return render(
            request,
            'accounts/access_denied.html',
            {'required_roles': [role]},
            status=403
        )

    if role == 'Admin':
        return redirect('admin_dashboard')
    elif role == 'Librarian':
        return redirect('librarian_dashboard')

    return redirect('member_dashboard')


@login_required
def member_dashboard(request):
    profile = get_active_profile(request)

    if profile is None:
        logout(request)
        messages.error(request, 'Your account is inactive.')
        return redirect('login')

    if profile.role != 'Member':
        return render(
            request,
            'accounts/access_denied.html',
            {'required_roles': ['Member']},
            status=403
        )

    context = get_dashboard_context(profile)
     # Count categories that have at least one available book copy
    context['total_available_categories'] = Category.objects.filter(
        books__copies_available__gt=0
    ).distinct().count()

    return render(
        request,
        'accounts/member_dashboard.html',
        context
    )
