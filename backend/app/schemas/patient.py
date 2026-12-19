import re
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")


def normalize_email(value):
    """None/blank -> None. Otherwise trimmed, lower-cased and format-checked (raises ValueError)."""
    if value is None:
        return None
    v = str(value).strip().lower()
    if not v:
        return None
    if len(v) > 254 or not _EMAIL_RE.match(v):
        raise ValueError("Enter a valid email address")
    return v


class PatientCreate(BaseModel):
    name: str = Field(..., min_length=1)
    age: int = Field(..., ge=0, le=120)
    gender: str
    allergies: Optional[str] = None
    known_conditions: Optional[str] = None
    current_medications: Optional[str] = None
    blood_group: Optional[str] = None
    emergency_contact: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    mobile_number: Optional[str] = None
    date_of_birth: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_phone: Optional[str] = None
    preferred_language: Optional[str] = "en"
    consent_given: Optional[bool] = False
    email: Optional[str] = None  # validated here; stored UNVERIFIED until the OTP flow verifies it

    @field_validator("email")
    @classmethod
    def _clean_email(cls, v):
        return normalize_email(v)

    # Optional here so admin-created patients (AdminPatientCreate extends this)
    # aren't forced to set one up front. The public self-registration endpoint
    # enforces these as required — see create_patient() in routers/patients.py.
    pin: Optional[str] = None
    confirm_pin: Optional[str] = None

class PatientOut(BaseModel):
    id: str
    name: str
    age: int
    gender: str
    allergies: str
    known_conditions: str
    current_medications: str
    blood_group: Optional[str] = None
    emergency_contact: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    mobile_number: Optional[str] = None
    date_of_birth: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_phone: Optional[str] = None
    preferred_language: Optional[str] = None
    consent_given: Optional[bool] = None
    email: Optional[str] = None
    email_verified: Optional[bool] = None
    mobile_verified: Optional[bool] = None
    created_at: datetime

    class Config:
        from_attributes = True

class PatientSummary(BaseModel):
    id: str
    name: str
    age: int
    gender: str
    total_visits: int = 0
    last_visit_date: Optional[datetime] = None
    last_risk_score: Optional[float] = None
    last_triage: Optional[str] = None

    class Config:
        from_attributes = True


# ── PIN & OTP (Point 14 — patient account security) ─────────────────────────
PIN_PATTERN = r"^\d{4,6}$"


class PinSetRequest(BaseModel):
    """Used from the dashboard's 'Secure Your Account' prompt — the patient
    is already authenticated at this point, so no OTP is required."""
    pin: str = Field(..., pattern=PIN_PATTERN, description="4-6 digit PIN")
    confirm_pin: str


class PinVerifyRequest(BaseModel):
    pin: str


class OTPRequest(BaseModel):
    patient_id: str
    purpose: str = Field(..., pattern="^(login|reset_pin|verify_email)$")


class OTPVerifyRequest(BaseModel):
    patient_id: str
    code: str
    purpose: str = Field(..., pattern="^(login|reset_pin)$")


class ResetPinRequest(BaseModel):
    code: str
    new_pin: str = Field(..., pattern=PIN_PATTERN, description="4-6 digit PIN")
    confirm_pin: str


# -- Email verification / email change (Phase 2c) ---------------------------
class VerifyEmailRequest(BaseModel):
    patient_id: str
    code: str


class EmailChangeRequest(BaseModel):
    new_email: str

    @field_validator("new_email")
    @classmethod
    def _clean_new_email(cls, v):
        cleaned = normalize_email(v)
        if not cleaned:
            raise ValueError("Enter a valid email address")
        return cleaned


class EmailChangeConfirm(BaseModel):
    code: str
