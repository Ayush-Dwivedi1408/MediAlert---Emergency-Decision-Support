"""OTP helpers: secure code generation, hashed storage, demo-mode switch."""
import hashlib
import hmac
import os
import secrets


def is_production() -> bool:
    return os.getenv("APP_ENV", "local").lower() == "production"


def generate_otp() -> str:
    """6-digit code from the OS cryptographic random source (not `random`)."""
    return f"{secrets.randbelow(10**6):06d}"


def _hash_secret() -> bytes:
    s = os.getenv("OTP_HASH_SECRET", "")
    if not s:
        if is_production():
            raise RuntimeError("OTP_HASH_SECRET must be set in production")
        s = "dev-only-otp-hash-secret"  # local development only
    return s.encode()


def hash_otp(code: str) -> str:
    """Keyed hash (HMAC-SHA256) — the plain code is never stored in the database."""
    return hmac.new(_hash_secret(), (code or "").encode(), hashlib.sha256).hexdigest()


def verify_otp_hash(stored_hash: str, supplied_code: str) -> bool:
    return hmac.compare_digest(stored_hash or "", hash_otp(supplied_code))


def otp_demo_enabled(env_var: str) -> bool:
    """Demo mode shows the OTP on screen instead of sending it. Default: OFF."""
    return os.getenv(env_var, "false").strip().lower() in ("1", "true", "yes")
