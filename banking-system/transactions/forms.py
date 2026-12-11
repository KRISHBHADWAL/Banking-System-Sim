import datetime

from django import forms
from django.conf import settings

from .models import Transaction


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['amount', 'transaction_type']

    def __init__(self, *args, **kwargs):
        self.account = kwargs.pop('account')
        super().__init__(*args, **kwargs)
        self.fields['transaction_type'].disabled = True
        self.fields['transaction_type'].widget = forms.HiddenInput()

    def save(self, commit=True):
        self.instance.account = self.account
        self.instance.balance_after_transaction = self.account.balance
        return super().save(commit=commit)


class DepositForm(TransactionForm):
    def clean_amount(self):
        amount = self.cleaned_data['amount']
        minimum = settings.MINIMUM_DEPOSIT_AMOUNT
        if amount < minimum:
            raise forms.ValidationError(f'You need to deposit at least {minimum} $')
        return amount


class WithdrawForm(TransactionForm):
    def clean_amount(self):
        amount = self.cleaned_data['amount']
        minimum = settings.MINIMUM_WITHDRAWAL_AMOUNT
        maximum = self.account.account_type.maximum_withdrawal_amount
        if amount < minimum:
            raise forms.ValidationError(f'You can withdraw at least {minimum} $')
        if amount > maximum:
            raise forms.ValidationError(f'You can withdraw at most {maximum} $')
        if amount > self.account.balance:
            raise forms.ValidationError('Insufficient funds')
        return amount


class TransactionDateRangeForm(forms.Form):
    daterange = forms.CharField(required=False)

    def clean_daterange(self):
        value = self.cleaned_data.get('daterange', '')
        if not value:
            return None
        try:
            start, end = [datetime.date.fromisoformat(x) for x in value.split(' - ')]
        except (ValueError, TypeError):
            raise forms.ValidationError('Invalid date range')
        if start > end:
            raise forms.ValidationError('Start date must not be after end date')
        return (start, end)
