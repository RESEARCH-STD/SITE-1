"""
"Send feedback": the button in the tool's sidebar and on its sign-in page
(templates/qda/_feedback.html, static/qda/js/feedback.js) posts here.

Anyone can send feedback, signed in or not: trouble signing in is feedback
too. The team reads it in the admin (TakwimuBridge QDA → Feedback) and, when
settings.QDA_FEEDBACK_EMAILS lists addresses, also gets an email.
"""

import json

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.http import JsonResponse
from django.urls import reverse
from django.views.decorators.http import require_POST

from .models import Feedback

MAX_MESSAGE = 5000
MAX_DETAILS = 10_000  # characters of JSON
# (messages, seconds). Generous enough for a training room full of people
# sending feedback at once, but it stops anyone flooding the list.
PER_SENDER_LIMIT = (10, 10 * 60)
ALL_SIGNED_OUT_LIMIT = (100, 60 * 60)


def _over_limit(key, limit):
    count, seconds = limit
    if cache.add(key, 1, seconds):
        return False
    try:
        return cache.incr(key) > count
    except ValueError:  # expired between add() and incr()
        cache.set(key, 1, seconds)
        return False


def _too_many(request):
    if request.user.is_authenticated:
        return _over_limit(f"qda-feedback:user:{request.user.pk}", PER_SENDER_LIMIT)
    # Signed out: tell senders apart by address and browser (the CSRF cookie).
    # Behind PythonAnywhere's proxy every visitor can share one REMOTE_ADDR,
    # so there's also a cap on all signed-out feedback together.
    address = request.META.get("HTTP_X_REAL_IP") or request.META.get("REMOTE_ADDR", "")
    browser = request.COOKIES.get(settings.CSRF_COOKIE_NAME, "")[:64]
    return _over_limit(f"qda-feedback:anon:{address}:{browser}", PER_SENDER_LIMIT) or _over_limit(
        "qda-feedback:anon", ALL_SIGNED_OUT_LIMIT
    )


def _notify(request, feedback):
    if not settings.QDA_FEEDBACK_EMAILS:
        return
    first_line = " ".join(feedback.message.split())[:60]
    sender = feedback.user.get_username() if feedback.user else "someone who wasn't signed in"
    link = request.build_absolute_uri(reverse("admin:qda_feedback_change", args=[feedback.pk]))
    send_mail(
        f"TakwimuBridge feedback: {first_line}",
        f"{feedback.get_kind_display()}, from {sender}"
        f"{' (' + feedback.email + ')' if feedback.email else ''}, on {feedback.page or 'an unknown page'}:\n\n"
        f"{feedback.message}\n\nOpen it in the admin: {link}\n",
        settings.DEFAULT_FROM_EMAIL,
        settings.QDA_FEEDBACK_EMAILS,
        fail_silently=True,  # the feedback is saved either way
    )


@require_POST
def submit(request):
    try:
        body = json.loads(request.body or b"{}")
    except ValueError:
        body = None
    if not isinstance(body, dict):
        return JsonResponse({"error": "bad_request"}, status=400)

    kind = body.get("kind")
    message = str(body.get("message") or "").strip()
    email = str(body.get("email") or "").strip()
    errors = {}
    if kind not in dict(Feedback.KIND_CHOICES):
        errors["kind"] = "Choose what your feedback is about."
    if not message:
        errors["message"] = "Please write a message."
    elif len(message) > MAX_MESSAGE:
        errors["message"] = f"Please keep it under {MAX_MESSAGE} characters."
    if email:
        try:
            validate_email(email)
        except ValidationError:
            errors["email"] = "That email address doesn't look right."
    if errors:
        return JsonResponse({"error": "invalid", "fields": errors}, status=400)
    if _too_many(request):
        return JsonResponse({"error": "too_many"}, status=429)

    details = body.get("details")
    if not isinstance(details, dict) or len(json.dumps(details)) > MAX_DETAILS:
        details = {}
    user = request.user if request.user.is_authenticated else None
    feedback = Feedback.objects.create(
        user=user,
        email=email or (user.email if user else ""),
        kind=kind,
        message=message,
        page=str(body.get("page") or "")[:300],
        details=details,
    )
    _notify(request, feedback)
    return JsonResponse({"ok": True}, status=201)
