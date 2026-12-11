from dateutil.relativedelta import relativedelta

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import F
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, ListView

from accounts.models import UserBankAccount
from transactions.constants import DEPOSIT, WITHDRAWAL
from transactions.forms import DepositForm, TransactionDateRangeForm, WithdrawForm
from transactions.models import Transaction


class TransactionRepostView(LoginRequiredMixin, ListView):
    template_name = 'transactions/transaction_report.html'
    model = Transaction

    def get_queryset(self):
        queryset = super().get_queryset().filter(account__user=self.request.user)
        form = TransactionDateRangeForm(self.request.GET or None)
        if form.is_valid() and form.cleaned_data.get('daterange'):
            queryset = queryset.filter(timestamp__date__range=form.cleaned_data['daterange'])
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'account': self.request.user.account,
            'form': TransactionDateRangeForm(self.request.GET or None),
        })
        return context


class TransactionCreateMixin(LoginRequiredMixin, CreateView):
    template_name = 'transactions/transaction_form.html'
    model = Transaction
    title = ''
    success_url = reverse_lazy('transactions:transaction_report')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['account'] = self.request.user.account
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = self.title
        return context


class DepositMoneyView(TransactionCreateMixin):
    form_class = DepositForm
    title = 'Deposit Money to Your Account'

    def get_initial(self):
        return {'transaction_type': DEPOSIT}

    def form_valid(self, form):
        amount = form.cleaned_data['amount']
        with transaction.atomic():
            account = UserBankAccount.objects.select_for_update().select_related('account_type').get(
                user=self.request.user
            )
            if not account.initial_deposit_date:
                now = timezone.localdate()
                account.initial_deposit_date = now
                months = 12 // account.account_type.interest_calculation_per_year
                account.interest_start_date = now + relativedelta(months=months)
                account.save(update_fields=['initial_deposit_date', 'interest_start_date'])

            UserBankAccount.objects.filter(pk=account.pk).update(balance=F('balance') + amount)
            account.refresh_from_db(fields=['balance'])
            form.account = account
            response = super().form_valid(form)

        messages.success(self.request, f'{amount}$ was deposited to your account successfully')
        return response


class WithdrawMoneyView(TransactionCreateMixin):
    form_class = WithdrawForm
    title = 'Withdraw Money from Your Account'

    def get_initial(self):
        return {'transaction_type': WITHDRAWAL}

    def form_valid(self, form):
        amount = form.cleaned_data['amount']
        with transaction.atomic():
            account = UserBankAccount.objects.select_for_update().select_related('account_type').get(
                user=self.request.user
            )
            # Recheck within the transaction: validation against the form's earlier
            # account snapshot is insufficient if another withdrawal has committed.
            if amount > account.account_type.maximum_withdrawal_amount:
                form.add_error('amount', 'Amount exceeds this account type withdrawal limit.')
                return self.form_invalid(form)
            updated = UserBankAccount.objects.filter(
                pk=account.pk, balance__gte=amount
            ).update(balance=F('balance') - amount)
            if not updated:
                form.add_error('amount', 'Insufficient funds. Your balance has changed.')
                return self.form_invalid(form)
            account.refresh_from_db(fields=['balance'])
            form.account = account
            response = super().form_valid(form)

        messages.success(self.request, f'Successfully withdrawn {amount}$ from your account')
        return response
