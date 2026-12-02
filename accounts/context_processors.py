from django.conf import settings
from django.urls import reverse


def site_name():
    """The site's name, for page titles and emails."""
    return "TakwimuBridge QDA" if settings.QDA_STANDALONE else "Sustainable Solutions Tanzania"


def sst_url():
    """Where "SST website" links go: the SST pages on this site, or, when the
    QDA tool runs on its own (settings.QDA_STANDALONE), the address in
    settings.SST_WEBSITE_URL, if any ("" hides the links)."""
    if settings.QDA_STANDALONE:
        return settings.SST_WEBSITE_URL
    return reverse("core:home")


def account_features(request):
    standalone = settings.QDA_STANDALONE
    return {
        # Hide "Forgot password?" until outgoing email is set up.
        "email_ready": settings.EMAIL_CONFIGURED,
        "qda_standalone": standalone,
        "site_name": site_name(),
        "sst_url": sst_url(),
        # Sign-up and password pages take the look of the site they're on.
        "account_base": "qda/account_base.html" if standalone else "base.html",
    }
