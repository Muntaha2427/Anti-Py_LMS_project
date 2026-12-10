from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User as AuthUser

from accounts.services.permissions import get_active_profile


@login_required
def my_profile(request):
    profile = get_active_profile(request)

    if profile is None:
        return redirect('login')

    auth_user = request.user

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        address = request.POST.get('address', '').strip()

        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not email:
            messages.error(request, 'Email cannot be empty.')
            return redirect('my_profile')

        if new_password or confirm_password:
            if new_password != confirm_password:
                messages.error(request, 'Passwords do not match.')
                return redirect('my_profile')

            if len(new_password) < 8:
                messages.error(
                    request,
                    'Password must be at least 8 characters long.'
                )
                return redirect('my_profile')

            auth_user.set_password(new_password)
            auth_user.save()
            update_session_auth_hash(request, auth_user)

            profile.password = auth_user.password

        auth_user.first_name = first_name
        auth_user.last_name = last_name
        auth_user.email = email
        auth_user.save()

        profile.first_name = first_name
        profile.last_name = last_name
        profile.email = email
        profile.address = address
        profile.save()

        messages.success(request, 'Your profile has been updated.')
        return redirect('my_profile')

    return render(
        request,
        'accounts/profile.html',
        {'profile': profile}
    )