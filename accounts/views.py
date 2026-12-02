from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.shortcuts import resolve_url
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import CreateView

from .context_processors import site_name
from .forms import SignUpForm


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "registration/signup.html"

    def _next(self):
        """Where to go after signing up, if a safe address was passed (e.g. by the QDA tool)."""
        url = self.request.POST.get("next") or self.request.GET.get("next") or ""
        if url and url_has_allowed_host_and_scheme(
            url, allowed_hosts={self.request.get_host()}, require_https=self.request.is_secure()
        ):
            return url
        return ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["next"] = self._next()
        return context

    def get_success_url(self):
        # Otherwise the same page as after signing in: the dataset catalogue on
        # the SST website, the tool's dashboard when it runs on its own.
        return self._next() or resolve_url(settings.LOGIN_REDIRECT_URL)

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object, backend="accounts.backends.EmailOrUsernameBackend")
        return response


class PasswordResetView(auth_views.PasswordResetView):
    """Django's, with the site's name in the email."""

    @property
    def extra_email_context(self):
        return {"brand": site_name()}
