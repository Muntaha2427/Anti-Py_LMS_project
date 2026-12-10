from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from library_app.models import (
    User as LibraryUser,
    Book,
    Borrowing,
    Fine,
    Notification,
)

from accounts.services.permissions import (
    staff_required,
    get_active_profile,
    member_required,
)

MAX_BOOKS_PER_MEMBER = 3
LOAN_PERIOD_DAYS = 14
FINE_PER_DAY = Decimal('5.00')

# --------------------------------------------------
# Borrowing List - Admin and Librarian
# --------------------------------------------------

@staff_required
def borrowing_list(request):
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '').strip()

    borrowings = Borrowing.objects.select_related(
        'member',
        'book',
        'book__category',
    ).all().order_by('-issue_date')

    if query:
        borrowings = borrowings.filter(
            Q(member__username__icontains=query) |
            Q(member__email__icontains=query) |
            Q(book__title__icontains=query) |
            Q(book__author__icontains=query)
        )

    if status == 'Overdue':
        borrowings = borrowings.filter(
            status='Issued',
            expected_return_date__lt=timezone.now(),
            actual_return_date__isnull=True,
        )
    elif status in ['Issued', 'Returned']:
        borrowings = borrowings.filter(status=status)

    # Group borrowing records by category and then by book.
    category_map = {}

    for loan in borrowings:
        category = loan.book.category

        if category:
            category_id = category.category_id
            category_name = category.category_name
        else:
            category_id = 'uncategorized'
            category_name = 'Uncategorized'

        if category_id not in category_map:
            category_map[category_id] = {
                'id': category_id,
                'name': category_name,
                'books': [],
                'book_map': {},
            }

        category_group = category_map[category_id]
        book_id = loan.book.book_id

        if book_id not in category_group['book_map']:
            book_group = {
                'book': loan.book,
                'loans': [],
            }

            category_group['book_map'][book_id] = book_group
            category_group['books'].append(book_group)

        category_group['book_map'][book_id]['loans'].append(loan)

    # Convert grouped dictionaries into template-friendly lists.
    category_groups = []

    for category_group in category_map.values():
        category_group.pop('book_map')
        category_group['book_count'] = len(category_group['books'])
        category_group['loan_count'] = sum(
            len(book_group['loans'])
            for book_group in category_group['books']
        )
        category_groups.append(category_group)

    context = {
        'borrowings': borrowings,
        'category_groups': category_groups,
        'query': query,
        'selected_status': status,
        'today': timezone.now(),
    }

    return render(
        request,
        'accounts/borrowing/borrowing_list.html',
        context,
    )


# --------------------------------------------------
# Issue Book - Admin and Librarian
# --------------------------------------------------

@staff_required
def issue_book(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        book_id = request.POST.get('book_id', '').strip()

        member = get_object_or_404(
            LibraryUser,
            username=username,
            role='Member',
            account_status='Active',
            is_active=True,
        )

        with transaction.atomic():
            member = LibraryUser.objects.select_for_update().get(
                pk=member.pk
            )
            book = get_object_or_404(
                Book.objects.select_for_update(),
                book_id=book_id,
            )

            if book.copies_available <= 0:
                messages.error(
                    request,
                    'No available copy of this book.'
                )
                return redirect('issue_book')

            active_loans = Borrowing.objects.filter(
                member=member,
                status='Issued',
                actual_return_date__isnull=True,
            ).count()

            if active_loans >= MAX_BOOKS_PER_MEMBER:
                messages.error(
                    request,
                    'One member can borrow maximum 3 books at a time.'
                )
                return redirect('issue_book')

            already_borrowed = Borrowing.objects.filter(
                member=member,
                book=book,
                status='Issued',
                actual_return_date__isnull=True,
            ).exists()

            if already_borrowed:
                messages.error(
                    request,
                    'This member already has an active loan for this book.'
                )
                return redirect('issue_book')

            now = timezone.now()
            due_date = now + timedelta(days=LOAN_PERIOD_DAYS)

            Borrowing.objects.create(
                member=member,
                book=book,
                issue_date=now,
                expected_return_date=due_date,
                status='Issued',
            )

            book.copies_available -= 1
            book.availability_status = (
                'Available' if book.copies_available > 0
                else 'Unavailable'
            )
            book.save(
                update_fields=[
                    'copies_available',
                    'availability_status',
                ]
            )

            Notification.objects.create(
                member=member,
                message=(
                    f'You borrowed "{book.title}". '
                    f'Please return it by {due_date.date()}.'
                ),
                created_at=now,
            )

        messages.success(
            request,
            f'{book.title} has been issued to {member.username}.'
        )
        return redirect('borrowing_list')

    members = LibraryUser.objects.filter(
        role='Member',
        account_status='Active',
        is_active=True,
    ).order_by('username')

    books = Book.objects.filter(
        copies_available__gt=0
    ).order_by('title')

    return render(
        request,
        'accounts/borrowing/issue_book.html',
        {
            'members': members,
            'books': books,
        },
    )

# --------------------------------------------------
# Borrow Book - Member
# --------------------------------------------------

@member_required
@require_POST
def member_borrow_book(request, book_id):
    profile = get_active_profile(request)

    if profile is None:
        messages.error(request, 'Your account is inactive.')
        return redirect('login')

    if profile.role != 'Member':
        messages.error(request, 'Only members can borrow books here.')
        return redirect('dashboard')

    with transaction.atomic():
        member = LibraryUser.objects.select_for_update().get(
            pk=profile.pk
        )

        book = get_object_or_404(
            Book.objects.select_for_update(),
            book_id=book_id,
        )

        if book.copies_available <= 0:
            messages.error(
                request,
                'Sorry, this book is currently unavailable.'
            )
            return redirect('book_list')

        active_loans = Borrowing.objects.filter(
            member=member,
            status='Issued',
            actual_return_date__isnull=True,
        ).count()

        if active_loans >= MAX_BOOKS_PER_MEMBER:
            messages.error(
                request,
                'You can borrow a maximum of 3 books at a time.'
            )
            return redirect('book_list')

        already_borrowed = Borrowing.objects.filter(
            member=member,
            book=book,
            status='Issued',
            actual_return_date__isnull=True,
        ).exists()

        if already_borrowed:
            messages.warning(
                request,
                'You have already borrowed this book.'
            )
            return redirect('book_list')

        now = timezone.now()
        due_date = now + timedelta(days=LOAN_PERIOD_DAYS)

        Borrowing.objects.create(
            member=member,
            book=book,
            issue_date=now,
            expected_return_date=due_date,
            status='Issued',
        )

        book.copies_available -= 1
        book.availability_status = (
            'Available' if book.copies_available > 0
            else 'Unavailable'
        )
        book.save(
            update_fields=[
                'copies_available',
                'availability_status',
            ]
        )

        Notification.objects.create(
            member=member,
            message=(
                f'You borrowed "{book.title}". '
                f'Please return it by {due_date.date()}.'
            ),
            created_at=now,
        )

    messages.success(
        request,
        f'You successfully borrowed "{book.title}". '
        f'Return it by {due_date.date()}.'
    )
    return redirect('member_history')

# --------------------------------------------------
# Return Book - Admin and Librarian
# --------------------------------------------------

@staff_required
@require_POST
def return_book(request, loan_id):
    with transaction.atomic():
        loan = get_object_or_404(
            Borrowing.objects.select_for_update(),
            loan_id=loan_id,
        )

        if loan.status == 'Returned' or loan.actual_return_date:
            messages.warning(
                request,
                'This book has already been returned.'
            )
            return redirect('borrowing_list')

        now = timezone.now()
        due_date = loan.expected_return_date

        if now.date() > due_date.date():
            late_days = (now.date() - due_date.date()).days
            amount = FINE_PER_DAY * late_days

            Fine.objects.update_or_create(
                loan=loan,
                defaults={
                    'fine_amount': amount,
                    'reason': (
                        f'{late_days} days late in returning the book.'
                    ),
                    'payment_status': 'Unpaid',
                    'created_at': now,
                },
            )

            Notification.objects.create(
                member=loan.member,
                message=(
                    f'A fine of Tk. {amount} has been created '
                    f'for returning "{loan.book.title}" late.'
                ),
                created_at=now,
            )

        loan.actual_return_date = now
        loan.status = 'Returned'
        loan.save(
            update_fields=[
                'actual_return_date',
                'status',
            ]
        )

        book = Book.objects.select_for_update().get(
            book_id=loan.book_id
        )
        book.copies_available += 1
        book.availability_status = 'Available'
        book.save(
            update_fields=[
                'copies_available',
                'availability_status',
            ]
        )

        Notification.objects.create(
            member=loan.member,
            message=(
                f'Your return of "{loan.book.title}" '
                f'has been recorded successfully.'
            ),
            created_at=now,
        )

    messages.success(request, 'The book has been returned.')
    return redirect('borrowing_list')