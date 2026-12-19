import base64
import io
import hashlib
import random
import re
import secrets

import pyotp
import qrcode
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status, Request
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from pydantic import BaseModel
from jose import JWTError
from datetime import datetime, timedelta

from app.db.session import SessionLocal, get_db
from app.models.admin import Admin
from app.models.admin_otp import AdminOTP
from app.schemas.admin import (
    AdminLogin, TokenResponse, MFARequiredResponse, MFAVerifyLoginRequest,
    MFASetupResponse, MFAEnableRequest, MFADisableRequest,
    AdminOTPRequest, AdminResetPasswordRequest,
)
from app.services.admin_security import (
    verify_password, hash_password, create_access_token, create_mfa_pending_token, decode_access_token,
)
from app.services.admin_activity_service import log_activity
from app.auth_admin import get_current_admin
from app.services.otp_security import generate_otp, hash_otp, verify_otp_hash, otp_demo_enabled
from app.services.email_service import send_otp_email, send_password_changed_notice, send_admin_email_changed_notice

router = APIRouter()

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 3


def _check_not_locked(admin: Admin):
    if admin.locked_until and admin.locked_until > datetime.utcnow():
        remaining = int((admin.locked_until - datetime.utcnow()).total_seconds())
        mins, secs = divmod(max(remaining, 0), 60)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed attempts. Try again in {mins}m {secs}s.",
        )


def _register_failed_attempt(db: Session, admin: Admin):
    """Shared by both the password and MFA-code stages — an attacker
    guessing either one still trips the same account-wide lockout."""
    admin.failed_login_attempts = (admin.failed_login_attempts or 0) + 1
    if admin.failed_login_attempts >= MAX_FAILED_ATTEMPTS:
        admin.locked_until = datetime.utcnow() + timedelta(minutes=LOCKOUT_MINUTES)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many failed attempts. Account locked for {LOCKOUT_MINUTES} minutes.",
        )
    db.commit()


def _clear_failed_attempts(admin: Admin):
    admin.failed_login_attempts = 0
    admin.locked_until = None


def _client_ip(request: Request):
    return request.client.host if request.client else None


def _finish_login(db: Session, admin: Admin, request: Request) -> TokenResponse:
    """Shared by both the no-MFA path and the post-MFA-verify path — issues
    the real session token, updates last_login_at, and logs the event."""
    admin.last_login_at = datetime.utcnow()
    log_activity(
        db, admin, "Login",
        details=f"{admin.name} logged in" + (" (MFA)" if admin.mfa_enabled else ""),
        ip_address=_client_ip(request),
    )
    db.commit()
    db.refresh(admin)
    token = create_access_token(admin_id=admin.id, role=admin.role)
    return TokenResponse(access_token=token, admin=admin)


@router.post("/login")
def admin_login(data: AdminLogin, request: Request, db: Session = Depends(get_db)):
    admin = db.query(Admin).filter(func.lower(Admin.email) == (data.email or "").strip().lower()).first()

    if admin:
        _check_not_locked(admin)

    # Same generic error whether the email doesn't exist or the password is wrong,
    # so login attempts can't be used to enumerate valid admin emails.
    if not admin or not verify_password(data.password, admin.password_hash):
        if admin:
            _register_failed_attempt(db, admin)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if not admin.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This admin account has been deactivated")

    _clear_failed_attempts(admin)
    db.commit()

    if admin.mfa_enabled:
        pending = create_mfa_pending_token(admin.id)
        return MFARequiredResponse(pending_token=pending)

    return _finish_login(db, admin, request)


@router.post("/mfa/verify-login", response_model=TokenResponse)
def verify_mfa_login(data: MFAVerifyLoginRequest, request: Request, db: Session = Depends(get_db)):
    try:
        payload = decode_access_token(data.pending_token)
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login session expired. Please log in again.")

    if payload.get("scope") != "mfa_pending":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid login session")

    admin = db.query(Admin).filter(Admin.id == payload.get("sub")).first()
    if not admin or not admin.is_active or not admin.mfa_enabled or not admin.mfa_secret:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid login session")

    _check_not_locked(admin)

    totp = pyotp.TOTP(admin.mfa_secret)
    if not totp.verify(data.code, valid_window=1):  # ±30s clock drift tolerance
        _register_failed_attempt(db, admin)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect authentication code")

    _clear_failed_attempts(admin)
    return _finish_login(db, admin, request)


@router.post("/logout")
def admin_logout(request: Request, db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    """The JWT itself isn't revoked server-side (it just expires naturally
    after 8 hours) — this endpoint exists purely to record the logout event
    in the activity log before the frontend clears its local token."""
    log_activity(
        db, admin, "Logout",
        details=f"{admin.name} logged out",
        ip_address=_client_ip(request),
    )
    db.commit()
    return {"status": "logged_out"}


@router.get("/me", response_model=None)
def get_me(admin: Admin = Depends(get_current_admin)):
    return {
        "id": admin.id,
        "name": admin.name,
        "email": admin.email,
        "role": admin.role,
        "is_active": bool(admin.is_active),
        "mfa_enabled": bool(admin.mfa_enabled),
    }


# ── Forgot password (email OTP) and verified admin email change ─────────────
# Codes are 6 digits, stored hashed, valid 5 minutes, single use, max 5 wrong tries (then a 3-minute lockout),
# 30 s between sends and max 3 sends per 10 minutes. Every answer is the same whether or not the email belongs to
# an admin, and the code is ONLY ever e-mailed to the admin's registered address - never put in a response.
OTP_EXPIRY_MINUTES = 5
OTP_WINDOW_MINUTES = 10
OTP_MAX_REQUESTS_PER_WINDOW = 3
OTP_MAX_VERIFY_ATTEMPTS = 5
OTP_RESEND_COOLDOWN_SECONDS = 30
OTP_LOCKOUT_MINUTES = 3
_RESET_FAIL_MESSAGE = "Invalid or expired code. Please request a new one."
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")


class AdminEmailChangeRequest(BaseModel):
    new_email: str
    password: str


class AdminEmailChangeConfirm(BaseModel):
    code: str


def _generate_otp_code() -> str:
    return generate_otp()


def _clean_email(value):
    v = (value or "").strip().lower()
    return v if v and len(v) <= 254 and _EMAIL_RE.match(v) else None


def _otp_key(admin, email: str) -> str:
    # Real admins are tracked by id; any other address gets a stable fake key, so rate limits and lockouts
    # behave identically for addresses that are not admin accounts.
    return admin.id if admin else "unknown:" + hashlib.sha256((email or "").encode()).hexdigest()[:24]


def _lockout_error(seconds):
    mins, secs = divmod(max(int(seconds), 0), 60)
    return HTTPException(status_code=429, detail=f"Too many incorrect attempts. Try again in {mins}m {secs}s.")


def _lock_remaining(db: Session, key: str) -> int:
    now = datetime.utcnow()
    lock = (
        db.query(AdminOTP)
        .filter(AdminOTP.admin_id == key, AdminOTP.purpose == "lock", AdminOTP.expires_at > now)
        .order_by(AdminOTP.id.desc())
        .first()
    )
    return int((lock.expires_at - now).total_seconds()) if lock else 0


def _enforce_request_limits(db: Session, key: str, purpose: str, now: datetime):
    remaining = _lock_remaining(db, key)
    if remaining:
        raise _lockout_error(remaining)
    recent = (
        db.query(AdminOTP)
        .filter(AdminOTP.admin_id == key, AdminOTP.purpose == purpose,
                AdminOTP.created_at >= now - timedelta(minutes=OTP_WINDOW_MINUTES))
        .order_by(AdminOTP.id.desc())
        .all()
    )
    if recent and (now - recent[0].created_at).total_seconds() < OTP_RESEND_COOLDOWN_SECONDS:
        raise HTTPException(status_code=429, detail="Please wait a little before requesting another code.")
    if len(recent) >= OTP_MAX_REQUESTS_PER_WINDOW:
        raise HTTPException(status_code=429, detail="Too many code requests. Please wait a few minutes and try again.")


def _store_code(db: Session, key: str, purpose: str, secret_value: str, target, now: datetime):
    # An earlier unused code of the same kind stops working the moment a new one is issued.
    db.query(AdminOTP).filter(AdminOTP.admin_id == key, AdminOTP.purpose == purpose, AdminOTP.used == 0).update(
        {"used": 1}, synchronize_session=False)
    db.add(AdminOTP(
        admin_id=key, code=hash_otp(secret_value), purpose=purpose, channel="email", target=target,
        expires_at=now + timedelta(minutes=OTP_EXPIRY_MINUTES),
    ))
    db.commit()


def _deliver_admin_otp(key: str, to: str, code: str, purpose: str):
    # Runs after the response was sent (same speed for real and fake addresses). If the email cannot be
    # delivered the code is burnt - there is no fallback that skips the email.
    email_purpose = "admin_reset" if purpose == "reset_password" else "admin_email_change"
    if send_otp_email(to, code, OTP_EXPIRY_MINUTES, email_purpose):
        return
    print(f"WARNING: admin OTP email could not be delivered (purpose={purpose}).")
    db = SessionLocal()
    try:
        db.query(AdminOTP).filter(AdminOTP.admin_id == key, AdminOTP.purpose == purpose, AdminOTP.used == 0).update(
            {"used": 1}, synchronize_session=False)
        db.commit()
    finally:
        db.close()


def _verify_code(db: Session, key: str, code: str, purpose: str):
    now = datetime.utcnow()
    remaining = _lock_remaining(db, key)
    if remaining:
        raise _lockout_error(remaining)
    otp = (
        db.query(AdminOTP)
        .filter(AdminOTP.admin_id == key, AdminOTP.purpose == purpose, AdminOTP.used == 0)
        .order_by(AdminOTP.id.desc())
        .first()
    )
    if not otp or otp.expires_at < now:
        raise HTTPException(status_code=400, detail=_RESET_FAIL_MESSAGE)
    if not verify_otp_hash(otp.code, (code or "").strip()):
        otp.attempts = (otp.attempts or 0) + 1
        if otp.attempts >= OTP_MAX_VERIFY_ATTEMPTS:
            otp.used = 1   # this code is burnt
            db.add(AdminOTP(admin_id=key, code="-", purpose="lock", used=1,
                            expires_at=now + timedelta(minutes=OTP_LOCKOUT_MINUTES)))
            db.commit()
            raise _lockout_error(OTP_LOCKOUT_MINUTES * 60)
        db.commit()
        raise HTTPException(status_code=400, detail=_RESET_FAIL_MESSAGE)
    return otp


@router.post("/forgot-password/request")
def request_password_reset(data: AdminOTPRequest, background: BackgroundTasks, db: Session = Depends(get_db)):
    now = datetime.utcnow()
    email = (data.email or "").strip().lower()
    admin = db.query(Admin).filter(func.lower(Admin.email) == email).first()
    key = _otp_key(admin, email)
    db.query(AdminOTP).filter(AdminOTP.created_at < now - timedelta(days=1)).delete(synchronize_session=False)
    _enforce_request_limits(db, key, "reset_password", now)

    eligible = bool(admin and admin.is_active)
    code = _generate_otp_code()
    # The code only ever goes to the REGISTERED address on the account, never to an address typed in the request.
    _store_code(db, key, "reset_password", code if eligible else secrets.token_hex(16),
                (admin.email or "").lower() if eligible else None, now)
    if eligible:
        background.add_task(_deliver_admin_otp, key, admin.email, code, "reset_password")
    return {"status": "otp_sent", "expires_in_seconds": OTP_EXPIRY_MINUTES * 60}


@router.post("/forgot-password/reset")
def reset_password(data: AdminResetPasswordRequest, background: BackgroundTasks, db: Session = Depends(get_db)):
    if data.new_password != data.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")
    if len(data.new_password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")

    email = (data.email or "").strip().lower()
    admin = db.query(Admin).filter(func.lower(Admin.email) == email).first()
    key = _otp_key(admin, email)
    # NOTE: a login lockout does not block this - resetting the password is the way back in.
    otp = _verify_code(db, key, data.code, "reset_password")

    # Contact ownership: the code must have been e-mailed to the address that is on the account NOW.
    if not admin or not admin.is_active or (otp.target or "") != (admin.email or "").lower():
        otp.used = 1
        db.commit()
        raise HTTPException(status_code=400, detail=_RESET_FAIL_MESSAGE)

    otp.used = 1   # single use - the same code can never be replayed
    db.query(AdminOTP).filter(AdminOTP.admin_id == key, AdminOTP.used == 0).update({"used": 1}, synchronize_session=False)
    admin.password_hash = hash_password(data.new_password)
    admin.failed_login_attempts = 0
    admin.locked_until = None
    log_activity(
        db, admin, "Reset Own Password",
        details=f"{admin.name} reset their password via forgot-password email OTP",
        ip_address=None,
    )
    db.commit()
    background.add_task(send_password_changed_notice, admin.email)
    return {"status": "password_reset"}


@router.post("/me/email-change/request")
def request_email_change(
    data: AdminEmailChangeRequest, background: BackgroundTasks,
    db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin),
):
    # Changing the registered email needs: a valid session, the CURRENT password, and a code sent to the NEW address.
    _check_not_locked(admin)
    if not verify_password(data.password, admin.password_hash):
        _register_failed_attempt(db, admin)
        raise HTTPException(status_code=400, detail="Incorrect password")
    new_email = _clean_email(data.new_email)
    if not new_email:
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    if new_email == (admin.email or "").lower():
        raise HTTPException(status_code=400, detail="This is already your registered email address.")
    if db.query(Admin).filter(func.lower(Admin.email) == new_email, Admin.id != admin.id).first():
        raise HTTPException(status_code=409, detail="This email address is already used by another admin account.")
    now = datetime.utcnow()
    _enforce_request_limits(db, admin.id, "email_change", now)
    code = _generate_otp_code()
    _store_code(db, admin.id, "email_change", code, new_email, now)
    background.add_task(_deliver_admin_otp, admin.id, new_email, code, "email_change")
    return {"status": "otp_sent", "expires_in_seconds": OTP_EXPIRY_MINUTES * 60}


@router.post("/me/email-change/confirm")
def confirm_email_change(
    data: AdminEmailChangeConfirm, background: BackgroundTasks,
    db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin),
):
    otp = _verify_code(db, admin.id, data.code, "email_change")
    new_email = (otp.target or "").lower()
    if not new_email or db.query(Admin).filter(func.lower(Admin.email) == new_email, Admin.id != admin.id).first():
        otp.used = 1
        db.commit()
        raise HTTPException(status_code=409, detail="This email address is already used by another admin account.")
    old_email = admin.email
    otp.used = 1
    # Codes e-mailed to the OLD address (for example a password-reset code) stop working.
    db.query(AdminOTP).filter(AdminOTP.admin_id == admin.id, AdminOTP.used == 0).update({"used": 1}, synchronize_session=False)
    admin.email = new_email
    log_activity(
        db, admin, "Changed Own Email",
        details=f"{admin.name} changed their registered email after verifying the new address",
        ip_address=None,
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="This email address is already used by another admin account.")
    background.add_task(send_admin_email_changed_notice, old_email, new_email)
    return {"status": "email_updated", "email": new_email}
