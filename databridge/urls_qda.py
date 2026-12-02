"""
URLs when the site is TakwimuBridge QDA on its own (settings.QDA_STANDALONE,
set with DJANGO_QDA_STANDALONE=True): the tool at the site root, the account
pages and an admin, and none of the SST website or the dataset catalogue.
The normal SST website uses databridge/urls.py instead.
"""

from django.contrib import admin
from django.urls import include, path, re_path
from django.views.generic import RedirectView


class QDAAdminSite(admin.AdminSite):
    site_header = "TakwimuBridge QDA — administration"
    site_title = "TakwimuBridge QDA admin"
    index_title = "Researchers, their projects, and feedback"


# The admin shows only what this site uses: people (users and groups) and the
# tool's projects and feedback. The models are registered exactly as on the
# full SST admin, just without the website and catalogue apps.
admin_site = QDAAdminSite(name="admin")
for model, model_admin in admin.site._registry.items():
    if model._meta.app_label in ("auth", "accounts", "qda"):
        admin_site.register(model, type(model_admin))

urlpatterns = [
    path("admin/", admin_site.urls),
    # The tool's own sign-in page replaces the website's login page.
    path("accounts/login/", RedirectView.as_view(pattern_name="qda:welcome", query_string=True)),
    path("accounts/", include("accounts.urls")),
    # Addresses from when the tool lived under /qda/ (e.g. bookmarks).
    re_path(r"^qda/(?P<rest>.*)$", RedirectView.as_view(url="/%(rest)s", query_string=True)),
    path("", include("qda.urls")),
]
