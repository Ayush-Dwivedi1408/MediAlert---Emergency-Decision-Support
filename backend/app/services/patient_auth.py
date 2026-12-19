"""Patient login tokens (JWT) - completely separate from the admin tokens.

* Own secret: PATIENT_JWT_SECRET (never the admin secret).
* Every token carries typ="patient", so an admin token can never act as a patient token or vice versa.
* get_current_patient(): the FastAPI dependency that patient-only routes will use.
* require_same_patient(): a patient may only touch their OWN record.
"""
import os
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.patient import Patient

_DEFAULT_SECRET = "change-this-patient-jwt-secret"
PATIENT_JWT_SECRET = os.getenv("PATIENT_JWT_SECRET", _DEFAULT_SECRET)
JWT_ALGORITHM = "HS256"
PATIENT_JWT_EXPIRE_MINUTES = int(os.getenv("PATIENT_JWT_EXPIRE_MINUTES", "240"))

if os.getenv("APP_ENV", "local").lower() == "production":
    if PATIENT_JWT_SECRET == _DEFAULT_SECRET or len(PATIENT_JWT_SECRET) < 32:
        raise RuntimeError("PATIENT_JWT_SECRET must be a random value of at least 32 characters in production")
    if PATIENT_JWT_SECRET == os.getenv("ADMIN_JWT_SECRET", ""):
        raise RuntimeError("PATIENT_JWT_SECRET must be different from ADMIN_JWT_SECRET")
elif PATIENT_JWT_SECRET == _DEFAULT_SECRET:
    print("⚠️ PATIENT_JWT_SECRET is not set — using an insecure development default. Set it in .env.")

bearer_scheme = HTTPBearer(auto_error=False)


def create_patient_token(patient_id: str) -> str:
    payload = {
        "sub": patient_id,
        "typ": "patient",
        "exp": datetime.utcnow() + timedelta(minutes=PATIENT_JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, PATIENT_JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_patient_token(token: str) -> dict:
    """Raises JWTError if invalid, expired, or not a patient token."""
    payload = jwt.decode(token, PATIENT_JWT_SECRET, algorithms=[JWT_ALGORITHM])
    if payload.get("typ") != "patient" or not payload.get("sub"):
        raise JWTError("not a patient token")
    return payload


def get_current_patient(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Patient:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login required")
    try:
        payload = decode_patient_token(credentials.credentials)
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session. Please log in again.")
    patient = db.query(Patient).filter(Patient.id == payload["sub"]).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session. Please log in again.")
    if getattr(patient, "is_archived", 0):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is not available.")
    if getattr(patient, "is_active", 1) == 0:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account not verified yet.")
    return patient


def require_same_patient(patient_id: str, current: Patient) -> None:
    if current.id != patient_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only access your own record.")
