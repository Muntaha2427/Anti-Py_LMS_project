from library_app.models import User as LibraryUser


def user_profile(request):
    profile = None

    if request.user.is_authenticated:
        try:
            profile = LibraryUser.objects.get(auth_user_id=request.user.id)
        except LibraryUser.DoesNotExist:
            profile = None

    return {'profile': profile}