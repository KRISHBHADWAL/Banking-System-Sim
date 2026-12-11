from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import BankAccountType, UserBankAccount
from transactions.constants import DEPOSIT, WITHDRAWAL, INTEREST
from transactions.models import Transaction
from transactions.tasks import calculate_interest


class TransactionIntegrityTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(email='test@example.com', password='strong-test-pass-123')
        kind = BankAccountType.objects.create(
            name='Savings', maximum_withdrawal_amount=Decimal('500.00'),
            annual_interest_rate=Decimal('12.00'), interest_calculation_per_year=12,
        )
        self.account = UserBankAccount.objects.create(
            user=user, account_type=kind, account_no=1000000001, gender='M',
            balance=Decimal('100.00'),
        )
        self.client.force_login(user)

    def test_deposit_records_updated_balance(self):
        response = self.client.post(reverse('transactions:deposit_money'), {
            'amount': '25.00', 'transaction_type': DEPOSIT,
        })
        self.assertRedirects(response, reverse('transactions:transaction_report'))
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal('125.00'))
        self.assertEqual(Transaction.objects.get().balance_after_transaction, Decimal('125.00'))

    def test_withdrawal_rejected_without_funds(self):
        response = self.client.post(reverse('transactions:withdraw_money'), {
            'amount': '150.00', 'transaction_type': WITHDRAWAL,
        })
        self.assertEqual(response.status_code, 200)
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal('100.00'))
        self.assertFalse(Transaction.objects.exists())

    def test_interest_posts_once_per_due_period(self):
        self.account.initial_deposit_date = timezone.localdate()
        self.account.interest_start_date = timezone.localdate()
        self.account.save()
        calculate_interest()
        calculate_interest()
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal('101.00'))
        entries = Transaction.objects.filter(transaction_type=INTEREST)
        self.assertEqual(entries.count(), 1)
        self.assertEqual(entries.first().balance_after_transaction, Decimal('101.00'))

    def test_empty_date_filter_is_valid(self):
        from transactions.forms import TransactionDateRangeForm
        self.assertTrue(TransactionDateRangeForm({'daterange': ''}).is_valid())
