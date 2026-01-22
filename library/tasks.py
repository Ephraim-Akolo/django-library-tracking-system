from celery import shared_task
from .models import Loan
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from django.db import DatabaseError

@shared_task
def send_loan_notification(loan_id):
    try:
        loan = Loan.objects.get(id=loan_id)
        member_email = loan.member.user.email
        book_title = loan.book.title
        send_mail(
            subject='Book Loaned Successfully',
            message=f'Hello {loan.member.user.username},\n\nYou have successfully loaned "{book_title}".\nPlease return it by the due date.',
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[member_email],
            fail_silently=False,
        )
    except Loan.DoesNotExist:
        pass


@shared_task(bind=True, max_retries=3)
def check_overdue_loans(self):
    try:
        todays_date = timezone.now().date()
        unreturned_loans = Loan.objects.filter(is_returned=False, due_date__lt=todays_date).select_related('member__user', 'book')
        for loan in unreturned_loans:
            member_email = loan.member.user.email
            book_title = loan.book.title
            try:
                send_mail(
                    subject='Loan Overdue',
                    message=f'Hello {loan.member.user.username},\n\nYour loaned book "{book_title}" return date is overdue .\nPlease return it now.',
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[member_email],
                    fail_silently=False,
                )
            except Exception as e:
                #Log Error
                pass
    except (ConnectionError, DatabaseError) as e:
        #Log Error
        retry_delay = 2**self.request.retries
        raise self.retry(exc=e, coundown=retry_delay)