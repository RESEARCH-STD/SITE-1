import json
import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from qda.feedback import MAX_MESSAGE
from qda.models import Feedback

from .test_pages import tb_config


def post(client, body, **extra):
    return client.post(reverse("qda:api_feedback"), json.dumps(body), content_type="application/json", **extra)


GOOD = {"kind": "problem", "message": "The export button does nothing.", "email": "", "page": "/qda/export/",
        "details": {"browser": "Firefox", "errors": [{"error": "TypeError: x is undefined"}]}}


class FeedbackTests(TestCase):
    def setUp(self):
        cache.clear()  # the rate limits live in the cache
        self.user = get_user_model().objects.create_user("amina", "amina@example.org", "research-2026")

    def test_anyone_can_send_feedback(self):
        r = post(self.client, GOOD)
        self.assertEqual(r.status_code, 201)
        feedback = Feedback.objects.get()
        self.assertIsNone(feedback.user)
        self.assertEqual((feedback.kind, feedback.message, feedback.page, feedback.status),
                         ("problem", GOOD["message"], "/qda/export/", "new"))
        self.assertEqual(feedback.details["errors"][0]["error"], "TypeError: x is undefined")

    def test_signed_in_senders_are_known(self):
        self.client.force_login(self.user)
        post(self.client, dict(GOOD, kind="idea"))
        feedback = Feedback.objects.get()
        self.assertEqual(feedback.user, self.user)
        self.assertEqual(feedback.email, "amina@example.org")      # the account's, unless they give another
        post(self.client, dict(GOOD, email="amina.work@example.org"))
        self.assertEqual(Feedback.objects.first().email, "amina.work@example.org")

    def test_bad_input_is_refused(self):
        cases = [
            (dict(GOOD, message="   "), "message"),
            (dict(GOOD, message="x" * (MAX_MESSAGE + 1)), "message"),
            (dict(GOOD, kind="complaint"), "kind"),
            (dict(GOOD, email="not-an-email"), "email"),
        ]
        for body, field in cases:
            r = post(self.client, body)
            self.assertEqual(r.status_code, 400, field)
            self.assertIn(field, r.json()["fields"])
        self.assertEqual(self.client.post(reverse("qda:api_feedback"), "{oops", content_type="application/json").status_code, 400)
        self.assertEqual(post(self.client, ["not", "an", "object"]).status_code, 400)
        self.assertEqual(self.client.get(reverse("qda:api_feedback")).status_code, 405)
        self.assertFalse(Feedback.objects.exists())

    def test_oversized_details_are_dropped_not_the_message(self):
        post(self.client, dict(GOOD, details={"browser": "x" * 20000}))
        self.assertEqual(Feedback.objects.get().details, {})

    def test_needs_the_pages_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(post(client, GOOD).status_code, 403)
        token = tb_config(client.get(reverse("qda:welcome")))["csrfToken"]
        self.assertEqual(post(client, GOOD, HTTP_X_CSRFTOKEN=token).status_code, 201)

    def test_rate_limit(self):
        for _ in range(10):
            self.assertEqual(post(self.client, GOOD).status_code, 201)
        r = post(self.client, GOOD)
        self.assertEqual(r.status_code, 429)
        self.assertEqual(r.json()["error"], "too_many")
        # Someone else is not affected.
        other = Client()
        other.cookies["csrftoken"] = "another-browser"
        self.assertEqual(post(other, GOOD).status_code, 201)
        self.client.force_login(self.user)
        self.assertEqual(post(self.client, GOOD).status_code, 201)
        self.assertEqual(Feedback.objects.count(), 12)

    def test_no_email_unless_addresses_are_set(self):
        post(self.client, GOOD)
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(QDA_FEEDBACK_EMAILS=["team@example.org"])
    def test_team_gets_an_email(self):
        self.client.force_login(self.user)
        post(self.client, GOOD)
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ["team@example.org"])
        self.assertIn("The export button does nothing", email.subject)
        self.assertIn("from amina (amina@example.org)", email.body)
        feedback = Feedback.objects.get()
        self.assertIn(reverse("admin:qda_feedback_change", args=[feedback.pk]), email.body)

    def test_button_and_form_on_every_page(self):
        r = self.client.get(reverse("qda:welcome"))
        self.assertContains(r, 'id="tb-feedback-form"')
        self.assertContains(r, 'id="tb-land-feedback"')
        self.assertEqual(tb_config(r)["feedbackApi"], reverse("qda:api_feedback"))
        self.client.force_login(self.user)
        for name in ("dashboard", "workspace", "analysis", "guide", "about"):
            r = self.client.get(reverse(f"qda:{name}"))
            self.assertContains(r, 'id="tb-nav-feedback"', msg_prefix=name)
            self.assertContains(r, 'id="tb-feedback-form"', msg_prefix=name)
        # Signed-in people find their address already filled in.
        self.assertContains(r, 'value="amina@example.org"')

    def test_form_offers_exactly_the_models_kinds(self):
        html = self.client.get(reverse("qda:welcome")).content.decode()
        offered = re.findall(r'name="tb-feedback-kind" id="[^"]+" value="([^"]+)"', html)
        self.assertEqual(offered, [value for value, _ in Feedback.KIND_CHOICES])


class FeedbackAdminTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_superuser("admin", "admin@example.org", "admin-pass-2026")
        self.amina = User.objects.create_user("amina", "amina@example.org", "research-2026")
        self.one = Feedback.objects.create(user=self.amina, email="amina@example.org", kind="problem",
                                           message="Export fails", page="/qda/export/", details={"browser": "Firefox"})
        self.two = Feedback.objects.create(kind="idea", message="Please add Swahili", email="")
        self.client.force_login(self.admin)

    def test_list_and_message_open(self):
        r = self.client.get(reverse("admin:qda_feedback_changelist"))
        self.assertContains(r, "Export fails")
        self.assertContains(r, "Please add Swahili")
        self.assertContains(r, "Not signed in")
        r = self.client.get(reverse("admin:qda_feedback_change", args=[self.one.pk]))
        self.assertContains(r, "Firefox")
        self.assertEqual(self.client.get(reverse("admin:qda_feedback_changelist") + "?status__exact=new&q=swahili").status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:qda_feedback_add")).status_code, 403)

    def test_status_actions_and_notes(self):
        self.client.post(reverse("admin:qda_feedback_changelist"),
                         {"action": "mark_resolved", "_selected_action": [self.one.pk, self.two.pk]})
        self.assertEqual(set(Feedback.objects.values_list("status", flat=True)), {"resolved"})
        self.client.post(reverse("admin:qda_feedback_change", args=[self.one.pk]),
                         {"status": "reviewing", "notes": "Reproduced on Firefox"})
        self.one.refresh_from_db()
        self.assertEqual((self.one.status, self.one.notes, self.one.message), ("reviewing", "Reproduced on Firefox", "Export fails"))
