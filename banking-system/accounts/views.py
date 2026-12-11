from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.views import LoginView, LogoutView as DjangoLogoutView
from django.db import transaction
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic import TemplateView

from .forms import UserRegistrationForm, UserAddressForm

User = get_user_model()


class UserRegistrationView(TemplateView):
    model = User
    form_class = UserRegistrationForm
    template_name = 'accounts/user_registration.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return HttpResponseRedirect(reverse_lazy('transactions:transaction_report'))
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        registration_form = UserRegistrationForm(request.POST)
        address_form = UserAddressForm(request.POST)
        if registration_form.is_valid() and address_form.is_valid():
            with transaction.atomic():
                user = registration_form.save()
                address = address_form.save(commit=False)
                address.user = user
                address.save()
            login(request, user)
            messages.success(request, f'Account created. Your account number is {user.account.account_no}.')
            return HttpResponseRedirect(reverse_lazy('transactions:deposit_money'))
        return self.render_to_response(self.get_context_data(
            registration_form=registration_form, address_form=address_form,
        ))

    def get_context_data(self, **kwargs):
        kwargs.setdefault('registration_form', UserRegistrationForm())
        kwargs.setdefault('address_form', UserAddressForm())
        return super().get_context_data(**kwargs)


class UserLoginView(LoginView):
    template_name = 'accounts/user_login.html'
    redirect_authenticated_user = True


class LogoutView(DjangoLogoutView):
    http_method_names = ['post', 'options']
    next_page = reverse_lazy('home')
