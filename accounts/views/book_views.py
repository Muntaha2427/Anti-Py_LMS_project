
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.db import IntegrityError
from django.db.models import Q

from library_app.models import (
    Book,
    Category,
    Borrowing
)

from accounts.services.permissions import (
    get_active_profile,
    staff_required
)



@login_required
def book_list(request):

    profile = get_active_profile(request)

    if profile is None:
        logout(request)
        messages.error(request, 'Your account is inactive.')
        return redirect('login')

    books = Book.objects.select_related(
        'category'
    ).all().order_by(
        'category__category_name',
        'title'
    )

    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()
    status = request.GET.get('status', '').strip()

    if query:
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(isbn__icontains=query)
        )

    if category_id:
        if category_id.isdigit():
            books = books.filter(category_id=int(category_id))
        else:
            books = books.none()

    if status in ['Available', 'Unavailable']:
        books = books.filter(
            availability_status=status
        )

    context = {
        'books': books,
        'categories': Category.objects.all().order_by(
            'category_name'
        ),
        'query': query,
        'selected_category': category_id,
        'selected_status': status,
        'profile': profile,
    }

    return render(
        request,
        'accounts/book_list.html',
        context
    )



@staff_required
def add_book(request):

    categories = Category.objects.all().order_by(
        'category_name'
    )

    if request.method == 'POST':

        title = request.POST.get('title', '').strip()
        author = request.POST.get('author', '').strip()
        isbn = request.POST.get('isbn', '').strip()
        category_id = request.POST.get('category', '').strip()
        copies = request.POST.get('copies_available', '').strip()

        if not title or not author:
            messages.error(
                request,
                'Title and Author are required.'
            )

        else:
            try:
                copies = int(copies)

                if copies < 0:
                    raise ValueError

                category = None

                if category_id:
                    category = get_object_or_404(
                        Category,
                        category_id=category_id
                    )

                Book.objects.create(
                    title=title,
                    author=author,
                    isbn=isbn or None,
                    category=category,
                    copies_available=copies,
                    availability_status=(
                        'Available' if copies > 0
                        else 'Unavailable'
                    )
                )

                messages.success(
                    request,
                    'Book added successfully!'
                )
                return redirect('book_list')

            except ValueError:
                messages.error(
                    request,
                    'Copies must be a valid number greater than or equal to 0.'
                )

            except IntegrityError:
                messages.error(
                    request,
                    'Unable to save the book. Please check the information.'
                )

    return render(
        request,
        'accounts/book_form.html',
        {
            'categories': categories,
            'page_title': 'Add New Book',
        }
    )


@staff_required
def edit_book(request, book_id):

    book = get_object_or_404(
        Book,
        book_id=book_id
    )

    categories = Category.objects.all().order_by(
        'category_name'
    )

    if request.method == 'POST':

        title = request.POST.get('title', '').strip()
        author = request.POST.get('author', '').strip()
        isbn = request.POST.get('isbn', '').strip()
        category_id = request.POST.get('category', '').strip()
        copies = request.POST.get('copies_available', '').strip()

        if not title or not author:
            messages.error(
                request,
                'Title and Author are required.'
            )

        else:
            try:
                copies = int(copies)

                if copies < 0:
                    raise ValueError

                category = None

                if category_id:
                    category = get_object_or_404(
                        Category,
                        category_id=category_id
                    )

                book.title = title
                book.author = author
                book.isbn = isbn or None
                book.category = category
                book.copies_available = copies

                book.availability_status = (
                    'Available' if copies > 0
                    else 'Unavailable'
                )

                book.save()

                messages.success(
                    request,
                    'Book updated successfully!'
                )
                return redirect('book_list')

            except ValueError:
                messages.error(
                    request,
                    'Copies must be a valid number greater than or equal to 0.'
                )

            except IntegrityError:
                messages.error(
                    request,
                    'Unable to update the book. Please check the information.'
                )

    return render(
        request,
        'accounts/book_form.html',
        {
            'book': book,
            'categories': categories,
            'page_title': 'Edit Book',
        }
    )


@staff_required
@require_POST
def delete_book(request, book_id):

    book = get_object_or_404(
        Book,
        book_id=book_id
    )

    has_borrowing_history = Borrowing.objects.filter(
        book_id=book_id
    ).exists()

    if has_borrowing_history:
        messages.error(
            request,
            'This book cannot be deleted because borrowing records are linked to it.'
        )

    else:
        book.delete()

        messages.success(
            request,
            'Book deleted successfully!'
        )

    return redirect('book_list')


def visitor_book_preview(request):

    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '').strip()

    books = Book.objects.select_related(
        'category'
    ).all()

    if query:
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(isbn__icontains=query) |
            Q(category__category_name__icontains=query)
        )

    if category_id:
        books = books.filter(
            category_id=category_id
        )

    books = books.order_by('title')[:10]

    return render(
        request,
        'accounts/visitor_book_preview.html',
        {
            'books': books,
            'query': query,
            'categories': Category.objects.all().order_by(
                'category_name'
            ),
            'selected_category': category_id,
        }
    )