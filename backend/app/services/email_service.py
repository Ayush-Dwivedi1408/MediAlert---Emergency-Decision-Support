"""Email delivery for MediAlert (patient + admin OTP emails and notices).

Providers, chosen with the env var EMAIL_PROVIDER:
  resend  - real delivery through the Resend HTTP API (needs RESEND_API_KEY and EMAIL_FROM).
  outbox  - LOCAL DEVELOPMENT ONLY. Nothing is sent; every email is appended to
            data/dev_outbox.jsonl so the full OTP flow can be tested before Resend is set up.
            It is refused (nothing is delivered) when APP_ENV=production.
If EMAIL_PROVIDER is not set: "resend" when RESEND_API_KEY exists, otherwise "outbox".

Rules: every function returns True/False and never raises. OTP codes are never printed or logged.
(The dev outbox FILE contains the code on purpose - that file only exists outside production.)
"""
import html
import json
import os
from datetime import datetime
from pathlib import Path

import httpx

RESEND_URL = "https://api.resend.com/emails"
_DEFAULT_FROM = "MediAlert <onboarding@resend.dev>"


def _is_production() -> bool:
    return os.getenv("APP_ENV", "local").lower() == "production"


def active_provider() -> str:
    """'resend', 'outbox', or 'none' (outbox requested while in production = refuse to send)."""
    p = os.getenv("EMAIL_PROVIDER", "").strip().lower()
    if p not in ("resend", "outbox"):
        p = "resend" if os.getenv("RESEND_API_KEY") else "outbox"
    if p == "outbox" and _is_production():
        return "none"
    return p


def _outbox_path() -> Path:
    custom = os.getenv("DEV_OUTBOX_PATH", "").strip()
    if custom:
        return Path(custom)
    # backend/app/services/email_service.py -> project root is 3 levels above this folder
    return Path(__file__).resolve().parents[3] / "data" / "dev_outbox.jsonl"


def _send_outbox(to: str, subject: str, text: str) -> bool:
    try:
        path = _outbox_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"time": datetime.utcnow().isoformat() + "Z", "to": to,
                                "subject": subject, "text": text}) + "\n")
        print("📧 [DEV OUTBOX] email saved to the dev outbox file (not actually sent).")
        return True
    except Exception as e:
        print(f"⚠️ Dev outbox write failed: {type(e).__name__}")
        return False


def _send_resend(to: str, subject: str, text: str, html_body) -> bool:
    api_key = os.getenv("RESEND_API_KEY", "")
    if not api_key:
        print("⚠️ RESEND_API_KEY is not set — email not sent.")
        return False
    payload = {"from": os.getenv("EMAIL_FROM", _DEFAULT_FROM), "to": [to], "subject": subject, "text": text}
    if html_body:
        payload["html"] = html_body
    try:
        resp = httpx.post(RESEND_URL, headers={"Authorization": f"Bearer {api_key}"}, json=payload, timeout=10)
    except Exception as e:
        print(f"⚠️ Email send failed: {type(e).__name__}")
        return False
    if not (200 <= resp.status_code < 300):
        print(f"⚠️ Email provider rejected the message (HTTP {resp.status_code}).")
        return False
    return True


def send_email(to: str, subject: str, text: str, html_body=None) -> bool:
    """True only if the provider accepted the message. Never raises, never logs the body."""
    if not to or "@" not in to:
        return False
    provider = active_provider()
    if provider == "outbox":
        return _send_outbox(to, subject, text)
    if provider == "resend":
        return _send_resend(to, subject, text, html_body)
    print("⚠️ No usable email provider (the dev outbox is disabled in production). Email not sent.")
    return False


# ── OTP email templates ─────────────────────────────────────────────────────
_PURPOSES = {
    "patient_login": ("Your MediAlert login code", "Login verification",
                      "Use this code to sign in to your MediAlert account."),
    "patient_verify_email": ("Verify your email for MediAlert", "Email verification",
                             "Use this code to verify your email address and finish creating your MediAlert account."),
    "patient_email_change": ("Confirm your new MediAlert email address", "Confirm your new email",
                             "Use this code to confirm this email address for your MediAlert account."),
    "patient_reset_pin": ("Your MediAlert PIN reset code", "PIN reset",
                          "Use this code to reset your MediAlert PIN."),
    "admin_reset": ("Your MediAlert admin password reset code", "Admin password reset",
                    "A password reset was requested for your MediAlert admin account. Use this code to continue."),
    "admin_email_change": ("Confirm your new MediAlert admin email address", "Confirm your new admin email",
                           "Use this code to confirm this email address for your MediAlert admin account."),
}


def _html_page(heading: str, intro: str, code=None, footer_lines=()) -> str:
    h = html.escape
    code_block = (
        f'<div style="margin:22px 0;padding:16px;text-align:center;background:#F1F5F9;border-radius:10px;'
        f'font-family:Menlo,Consolas,monospace;font-size:32px;font-weight:800;letter-spacing:8px;color:#0F172A">'
        f'{h(code)}</div>' if code else ""
    )
    footer = "".join(f'<p style="margin:6px 0;font-size:12.5px;color:#64748B">{h(x)}</p>' for x in footer_lines)
    return (
        '<div style="background:#F8FAFC;padding:24px;font-family:Arial,Helvetica,sans-serif">'
        '<div style="max-width:480px;margin:0 auto;background:#FFFFFF;border-radius:14px;overflow:hidden;'
        'border:1px solid #E2E8F0">'
        '<div style="background:#0F172A;padding:18px 24px;color:#FFFFFF;font-size:20px;font-weight:800">'
        'Medi<span style="color:#EF4444">Alert</span></div>'
        '<div style="padding:24px;color:#0F172A">'
        f'<h2 style="margin:0 0 10px;font-size:18px">{h(heading)}</h2>'
        f'<p style="margin:0;font-size:14.5px;line-height:1.5">{h(intro)}</p>'
        f'{code_block}{footer}'
        '</div>'
        '<div style="padding:14px 24px;background:#F8FAFC;font-size:11.5px;color:#94A3B8">'
        'MediAlert provides decision support only and is not a substitute for professional medical care.</div>'
        '</div></div>'
    )


def render_otp_email(purpose: str, code: str, minutes: int):
    """Returns (subject, plain_text, html). Raises KeyError for an unknown purpose."""
    subject, heading, intro = _PURPOSES[purpose]
    lines = [
        f"This code expires in {minutes} minutes and can be used only once.",
        "Never share this code with anyone. MediAlert staff will never ask for it.",
        "If you did not request this, you can safely ignore this email.",
    ]
    text = f"MediAlert - {heading}\n\n{intro}\n\nYour verification code: {code}\n\n" + "\n".join(lines) + "\n"
    return subject, text, _html_page(heading, intro, code, lines)


def send_otp_email(to: str, code: str, minutes: int, purpose: str = "admin_reset") -> bool:
    """Default purpose keeps the old admin password-reset call working unchanged."""
    try:
        subject, text, html_body = render_otp_email(purpose, str(code), minutes)
    except KeyError:
        print("⚠️ Unknown OTP email purpose — email not sent.")
        return False
    return send_email(to, subject, text, html_body)


def send_password_changed_notice(to: str) -> bool:
    subject = "Your MediAlert admin password was changed"
    lines = [
        "If you made this change, no further action is needed.",
        "If you did NOT change your password, contact your Super Admin immediately.",
    ]
    intro = "The password for your MediAlert admin account was just changed."
    text = f"MediAlert - Password changed\n\n{intro}\n\n" + "\n".join(lines) + "\n"
    return send_email(to, subject, text, _html_page("Password changed", intro, None, lines))


def _mask_email(addr: str) -> str:
    name, _, domain = (addr or "").partition("@")
    return (name[:1] + "***@" + domain) if domain else "a new address"


def send_admin_email_changed_notice(old_email: str, new_email: str) -> bool:
    """Sent to the PREVIOUS address, so a hijacked session cannot quietly redirect the account's e-mail."""
    subject = "The email address on your MediAlert admin account was changed"
    intro = f"The registered email for your MediAlert admin account was changed to {_mask_email(new_email)}."
    lines = [
        "If you made this change, no further action is needed.",
        "If you did NOT change it, contact your Super Admin immediately.",
    ]
    text = f"MediAlert - Email address changed\n\n{intro}\n\n" + "\n".join(lines) + "\n"
    return send_email(old_email, subject, text, _html_page("Email address changed", intro, None, lines))
