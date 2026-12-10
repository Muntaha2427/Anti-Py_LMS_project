from django.contrib import messages
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from library_app.models import Fine, Notification
from accounts.services.permissions import staff_required


@staff_required
def fine_list(request):
    status = request.GET.get('status', '').strip()

    fines = Fine.objects.select_related(
        'loan',
        'loan__member',
        'loan__book'
    ).all().order_by('-created_at')

    if status in ['Paid', 'Unpaid']:
        fines = fines.filter(payment_status=status)

    return render(
        request,
        'accounts/fines/fine_list.html',
        {
            'fines': fines,
            'selected_status': status,
        }
    )


@staff_required
@require_POST
def mark_fine_paid(request, fine_id):
    with transaction.atomic():
        fine = get_object_or_404(
            Fine.objects.select_for_update().select_related(
                'loan', 'loan__member', 'loan__book'
            ),
            fine_id=fine_id
        )

        if fine.payment_status != 'Paid':
            now = timezone.now()

            fine.payment_status = 'Paid'
            fine.paid_at = now
            fine.save(
                update_fields=['payment_status', 'paid_at']
            )

            Notification.objects.create(
                member=fine.loan.member,
                message=(
                    f'Your fine of Tk. {fine.fine_amount} '
                    f'for "{fine.loan.book.title}" has been marked as Paid.'
                ),
                created_at=now,
            )

            messages.success(
                request,
                'Fine payment updated successfully.'
            )
        else:
            messages.info(
                request,
                'This fine has already been paid.'
            )

    return redirect('fine_list')