from celery import shared_task
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from accounts.models import UserBankAccount
from transactions.constants import INTEREST
from transactions.models import Transaction


@shared_task(name='calculate_interest')
def calculate_interest():
    today = timezone.localdate()
    account_ids = UserBankAccount.objects.filter(
        balance__gt=0,
        interest_start_date__lte=today,
        initial_deposit_date__isnull=False,
    ).values_list('pk', flat=True)

    for account_id in account_ids.iterator():
        with transaction.atomic():
            account = UserBankAccount.objects.select_for_update().select_related('account_type').get(
                pk=account_id
            )
            if not account.interest_start_date or account.interest_start_date > today or account.balance <= 0:
                continue

            # Each eligible period advances the due date. Repeated task runs
            # cannot credit the same period twice.
            from dateutil.relativedelta import relativedelta

            months = 12 // account.account_type.interest_calculation_per_year
            next_due = account.interest_start_date + relativedelta(months=months)
            interest = account.account_type.calculate_interest(account.balance)
            if interest > 0:
                UserBankAccount.objects.filter(pk=account.pk).update(
                    balance=F('balance') + interest,
                    interest_start_date=next_due,
                )
                account.refresh_from_db(fields=['balance'])
                Transaction.objects.create(
                    account=account,
                    transaction_type=INTEREST,
                    amount=interest,
                    balance_after_transaction=account.balance,
                )
            else:
                UserBankAccount.objects.filter(pk=account.pk).update(interest_start_date=next_due)
