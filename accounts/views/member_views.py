
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from library_app.models import (
    User as LibraryUser,
    Borrowing,
    Fine,
    Notification
)

from accounts.services.permissions import (
    staff_required,
    get_active_profile
)


# Member List - Admin and Librarian

@staff_required
def member_list(request):

    query = request.GET.get('q', '').strip()

    members = LibraryUser.objects.filter(
        role='Member'
    ).order_by('username')

    if query:
        members = members.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query)
        )

    return render(
        request,
        'accounts/member/member_list.html',
        {
            'members': members,
            'query': query,
        }
    )


# Member Borrowing History

@login_required
def member_history(request):

    profile = get_active_profile(request)

    if not profile:
        return redirect('login')

    if profile.role != 'Member':
        return redirect('dashboard')

    loans = Borrowing.objects.select_related(
        'book'
    ).filter(
        member=profile
    ).order_by('-issue_date')

    return render(
        request,
        'accounts/member/history.html',
        {
            'loans': loans,
            'now': timezone.now(),
        }
    )


# Member Fine History

@login_required
def member_fines(request):

    profile = get_active_profile(request)

    if not profile:
        return redirect('login')

    if profile.role != 'Member':
        return redirect('dashboard')

    fines = Fine.objects.select_related(
        'loan',
        'loan__book'
    ).filter(
        loan__member=profile
    ).order_by('-created_at')

    return render(
        request,
        'accounts/member/fines.html',
        {
            'fines': fines,
        }
    )


# Member Notifications


@login_required
def member_notifications(request):
    profile = get_active_profile(request)

    if not profile:
        return redirect('login')

    if profile.role != 'Member':
        return redirect('dashboard')

    notifications = Notification.objects.filter(
        member=profile
    ).order_by('-created_at')

    unread_count = notifications.filter(
        is_read=False
    ).count()

    if request.method == 'POST':
        notifications.filter(
            is_read=False
        ).update(is_read=True)

        messages.success(
            request,
            'All notifications have been marked as read.'
        )

        return redirect('member_notifications')

    return render(
        request,
        'accounts/member/notifications.html',
        {
            'notifications': notifications,
            'unread_count': unread_count,
        }
    )


# Member Details - Admin/Librarian
@staff_required
def member_detail(request, member_id):

    member = get_object_or_404(
        LibraryUser,
        id=member_id,
        role='Member'
    )

    # Password এবং Password Hash পাঠানো হচ্ছে না।
    member_info = {
        'id': member.id,
        'username': member.username,
        'first_name': member.first_name,
        'last_name': member.last_name,
        'email': member.email,
        'role': member.role,
        'address': member.address,
        'account_status': member.account_status,
        'is_active': member.is_active,
        'date_joined': member.date_joined,
        'last_login': member.last_login,
    }

    return render(
        request,
        'accounts/member/member_detail.html',
        {
            'selected_member': member_info,
        }
    )

