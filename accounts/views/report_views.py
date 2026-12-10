
from django.shortcuts import render
from django.db.models import Sum, Count, Q
from django.utils import timezone

from library_app.models import (
    Borrowing,
    Fine,
    Book,
    Category,
    User as LibraryUser,
)

from accounts.services.permissions import staff_required


@staff_required
def librarian_reports(request):

    today = timezone.now()

    # Book and member statistics
    total_books = Book.objects.count()

    available_books = Book.objects.filter(
        availability_status='Available'
    ).count()

    total_categories = Category.objects.count()

    total_members = LibraryUser.objects.filter(
        role='Member'
    ).count()

    # Borrowing statistics
    total_loans = Borrowing.objects.count()

    active_loans = Borrowing.objects.filter(
        status='Issued'
    ).count()

    returned_loans = Borrowing.objects.filter(
        status='Returned'
    ).count()

    overdue_loans = Borrowing.objects.filter(
        status='Issued',
        expected_return_date__lt=today,
        actual_return_date__isnull=True
    ).count()

    # Fine statistics
    fine_summary = Fine.objects.aggregate(
        total_fines=Sum('fine_amount'),

        paid_fines=Sum(
            'fine_amount',
            filter=Q(payment_status='Paid')
        ),

        unpaid_fines=Sum(
            'fine_amount',
            filter=Q(payment_status='Unpaid')
        )
    )

    fine_count = Fine.objects.count()

    # Recent borrowing records
    recent_loans = Borrowing.objects.select_related(
        'member',
        'book'
    ).order_by('-issue_date')[:10]

    # Books by category
    category_stats = Category.objects.annotate(
        book_count=Count('books')
    ).order_by('category_name')

    context = {
        'total_books': total_books,
        'available_books': available_books,
        'total_categories': total_categories,
        'total_members': total_members,

        'total_loans': total_loans,
        'active_loans': active_loans,
        'issued_loans': active_loans,
        'returned_loans': returned_loans,
        'overdue_loans': overdue_loans,

        'fine_count': fine_count,
        'total_fines': fine_summary['total_fines'] or 0,
        'paid_fines': fine_summary['paid_fines'] or 0,
        'unpaid_fines': fine_summary['unpaid_fines'] or 0,

        'recent_loans': recent_loans,
        'category_stats': category_stats,
    }

    return render(
        request,
        'accounts/reports/librarian_reports.html',
        context
    )
