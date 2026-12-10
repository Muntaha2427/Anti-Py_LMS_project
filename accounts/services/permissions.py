
from functools import wraps

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout

from library_app.models import User as LibraryUser

def get_active_profile(request):
    if not request.user.is_authenticated:
        return None

    try:
        profile = LibraryUser.objects.get(
            auth_user_id=request.user.id
        )
    except LibraryUser.DoesNotExist:
        return None

    if profile.account_status != 'Active' or not profile.is_active:
        return None

    return profile

def role_required(allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            profile = get_active_profile(request)

            if profile is None:
                logout(request)
                messages.error(
                    request,
                    'Your account is inactive or unavailable.'
                )
                return redirect('login')

            if profile.role not in allowed_roles:
                return render(
                    request,
                    'accounts/access_denied.html',
                    {'required_roles': allowed_roles},
                    status=403
                )

            request.library_profile = profile
            return view_func(request, *args, **kwargs)

        return wrapper
    return decorator

def staff_required(view_func):
    return role_required(['Admin', 'Librarian'])(view_func)

def admin_required(view_func):
    return role_required(['Admin'])(view_func)

def member_required(view_func):
    return role_required(['Member'])(view_func)