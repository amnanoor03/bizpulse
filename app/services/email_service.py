"""Sends the password reset email through Brevo (SRS FR-9). Never raises."""
import json
import urllib.error
import urllib.request
from html import escape

from app.config import settings

API_URL = "https://api.brevo.com/v3/smtp/email"


def send_reset_email(to_email: str, link: str) -> bool:
    if not settings.brevo_api_key or not settings.mail_sender_email:
        if settings.app_env != "production":
            print(f"[DEV] Password reset link for {to_email}: {link}")
        return False
    body = {
        "sender": {"name": settings.mail_sender_name, "email": settings.mail_sender_email},
        "to": [{"email": to_email}],
        "subject": "Reset your BizPulse password",
        "htmlContent": (
            "<p>Hello,</p>"
            "<p>We received a request to reset your BizPulse password. "
            "This link works for one hour:</p>"
            f'<p><a href="{escape(link)}">Reset my password</a></p>'
            "<p>If you did not ask for this, you can ignore this email. "
            "Your password stays the same.</p>"
        ),
        "textContent": (
            "We received a request to reset your BizPulse password. "
            f"This link works for one hour: {link}\n"
            "If you did not ask for this, ignore this email."
        ),
    }
    request = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "api-key": settings.brevo_api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return 200 <= response.status < 300
    except urllib.error.HTTPError as exc:
        print(f"[MAIL] Brevo refused the request (status {exc.code})")
    except Exception as exc:
        print(f"[MAIL] Could not send the email ({type(exc).__name__})")
    return False
