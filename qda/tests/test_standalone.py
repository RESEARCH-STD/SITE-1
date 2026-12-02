"""The tool as a website of its own (DJANGO_QDA_STANDALONE=True)."""

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from .test_pages import APP_PAGES, tb_config

STANDALONE = dict(
    QDA_STANDALONE=True,
    ROOT_URLCONF="databridge.urls_qda",
    LOGIN_URL="qda:welcome",
    LOGIN_REDIRECT_URL="qda:dashboard",
    LOGOUT_REDIRECT_URL="qda:welcome",
    SST_WEBSITE_URL="",
)


@override_settings(**STANDALONE)
class StandaloneSiteTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user("amina", "amina@example.org", "research-2026")

    def test_the_tool_is_the_whole_site(self):
        self.assertEqual(reverse("qda:dashboard"), "/")
        self.assertRedirects(self.client.get("/"), "/welcome/", fetch_redirect_response=False)
        r = self.client.get("/welcome/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Sign in to your TakwimuBridge account.")
        self.assertNotContains(r, "SST website")
        self.assertNotContains(r, "data catalogue")
        # The SST website's own pages aren't here.
        for path in ("/datasets/", "/services/", "/partners/", "/contact/", "/insights/"):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_every_page_opens(self):
        self.client.force_login(self.user)
        for name in APP_PAGES + ["guide", "about"]:
            r = self.client.get(reverse(f"qda:{name}"))
            self.assertEqual(r.status_code, 200, name)
            self.assertNotContains(r, "SST website", msg_prefix=name)
            self.assertNotContains(r, "/datasets/", msg_prefix=name)
            config = tb_config(r)
            self.assertEqual(config["projectsApi"], "/api/projects/")
            self.assertEqual(config["urls"]["site"], "")

    @override_settings(SST_WEBSITE_URL="https://sst.example.org/")
    def test_link_to_an_sst_website_elsewhere(self):
        self.client.force_login(self.user)
        self.assertContains(self.client.get("/"), 'href="https://sst.example.org/"')

    def test_old_addresses_still_work(self):
        r = self.client.get("/qda/analysis/?theme=1")
        self.assertRedirects(r, "/analysis/?theme=1", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/qda/"), "/", fetch_redirect_response=False)
        self.assertRedirects(self.client.get("/workspace.html"), "/workspace/", fetch_redirect_response=False)

    def test_signing_in_and_out(self):
        r = self.client.get("/accounts/login/?next=/analysis/")
        self.assertRedirects(r, "/welcome/?next=/analysis/", fetch_redirect_response=False)
        r = self.client.post("/welcome/", {"username": "amina@example.org", "password": "research-2026", "next": "/analysis/"})
        self.assertRedirects(r, "/analysis/", fetch_redirect_response=False)
        r = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(r, "/welcome/", fetch_redirect_response=False)

    def test_sign_up_looks_like_the_tool_and_opens_it(self):
        r = self.client.get(reverse("accounts:signup"))
        self.assertContains(r, "tb-account-page")
        self.assertContains(r, "A free account for TakwimuBridge QDA.")
        self.assertContains(r, "<title>Sign Up | TakwimuBridge QDA</title>", html=False)
        self.assertNotContains(r, "data catalogue")
        r = self.client.post(reverse("accounts:signup"), {
            "username": "baraka", "email": "baraka@example.org", "institution": "UDSM",
            "password1": "a-long-passphrase-2026", "password2": "a-long-passphrase-2026",
        })
        self.assertRedirects(r, "/", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/").status_code, 200)    # signed in

    def test_password_pages(self):
        r = self.client.get(reverse("accounts:password_change"))
        self.assertRedirects(r, "/welcome/?next=/accounts/password/change/", fetch_redirect_response=False)
        self.client.force_login(self.user)
        r = self.client.post(reverse("accounts:password_change"), {
            "old_password": "research-2026", "new_password1": "another-passphrase-2026",
            "new_password2": "another-passphrase-2026",
        })
        self.assertRedirects(r, reverse("accounts:password_change_done"))
        r = self.client.get(reverse("accounts:password_change_done"))
        self.assertContains(r, "Open TakwimuBridge QDA")
        self.assertNotContains(r, "Dataset catalogue")

    def test_password_reset_email_names_the_tool(self):
        self.client.post(reverse("accounts:password_reset"), {"email": "amina@example.org"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Reset your TakwimuBridge QDA password")
        self.assertIn("your TakwimuBridge QDA account", mail.outbox[0].body)
        self.assertIn("/accounts/password/reset/", mail.outbox[0].body)
        r = self.client.get(reverse("accounts:password_reset_complete"))
        self.assertNotContains(r, "Dataset catalogue")

    def test_admin_shows_only_the_tool(self):
        admin = get_user_model().objects.create_superuser("admin", "admin@example.org", "admin-pass-2026")
        self.client.force_login(admin)
        r = self.client.get("/admin/")
        self.assertContains(r, "TakwimuBridge QDA — administration")
        for name in ("Users", "Projects", "Feedback", "Coded references"):
            self.assertContains(r, name)
        for name in ("Datasets", "Categories", "Partners", "Contact messages", "Insights"):
            self.assertNotContains(r, name)
        for name in ("qda_project", "qda_feedback", "qda_source", "accounts_user"):
            self.assertEqual(self.client.get(reverse(f"admin:{name}_changelist")).status_code, 200, name)


class SSTSiteTests(TestCase):
    """Without the switch, the tool stays part of the SST website."""

    def test_tool_under_qda_with_links_to_the_website(self):
        user = get_user_model().objects.create_user("amina", "amina@example.org", "research-2026")
        self.client.force_login(user)
        r = self.client.get("/qda/")
        self.assertContains(r, "SST website")
        self.assertEqual(tb_config(r)["urls"]["site"], "/")
        self.assertEqual(self.client.get("/datasets/").status_code, 200)

    def test_password_reset_email_names_sst(self):
        get_user_model().objects.create_user("amina", "amina@example.org", "research-2026")
        self.client.post(reverse("accounts:password_reset"), {"email": "amina@example.org"})
        self.assertEqual(mail.outbox[0].subject, "Reset your Sustainable Solutions Tanzania password")
