# Security and privacy

Verified against the code on 2026-12-20 unless marked otherwise.

## Auth model
| Item | Value (from code) |
|---|---|
| Patient login | Patient ID + PIN (bcrypt); 5 failed PINs → 3-minute lock (OTP login still allowed) |
| Email OTP | 6 digits, HMAC-hashed, expires in 5 min, max 3 requests per 10 min, 30 s resend cooldown, 5 verify attempts then 3-minute lock |
| Patient JWT | HS256, 240 min default (`PATIENT_JWT_EXPIRE_MINUTES`), own secret, stored in `sessionStorage` |
| Admin JWT | HS256, 480 min default (`ADMIN_JWT_EXPIRE_MINUTES`), different secret and token type |
| Admin MFA | TOTP verify at login exists (`/admin/mfa/verify-login`); setup/enable/disable endpoints are **missing** though the frontend calls them |
| Library | `python-jose[cryptography]==3.3.0` (pinned in `requirements.txt`). Published advisories (CVE-2024-33663, CVE-2024-33664) were fixed in 3.4.0, so check and upgrade |

## Implemented controls
bcrypt hashing; hashed OTP storage; generic OTP errors; dummy PIN-failure counters for unknown IDs; per-account lockouts; security headers on API responses (`X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, CSP `default-src 'none'` except on docs paths); CORS allow-list; Swagger/ReDoc/OpenAPI disabled when `APP_ENV=production`; production start-up refuses weak or identical JWT secrets; patients can access only their own record (`require_same_patient`); admin audit trail and activity log.

## What the controls do not cover
-  Authorisation is the JWTs only; pre-login routes (register, lookup-id, verify-pin, OTP) are open to anyone, so they rely on their own lockouts and generic errors.
- The CSP above is on **API responses**. It says nothing about XSS protection of the React app, and tokens sit in browser storage (patient JWT in `sessionStorage`, admin JWT in `localStorage`), readable by any script that runs in the page.
- `POST /patients/lookup-id` (name + mobile + DOB → patient ID) has **no throttling** in the endpoint, and mobile matching accepts a prefix/suffix match (`endswith`). Impact is disclosure of a patient ID, which still needs a PIN or email OTP to log in.
- A 4–6 digit PIN with 5 tries per 3 minutes is brute-forceable over time for a known ID; the OTP route is the mitigation.
- No SOS cooldown or de-duplication in the endpoint (see LIMITATIONS).
- TOTP secrets (`admins.mfa_secret`) are stored as plain base32 strings.
- Rate limits are in-memory/DB-based per account, not distributed.

## Privacy and data flow
- Data is stored in SQLite locally and PostgreSQL (Neon) in the deployed build. 
- The deployed demo is public: anyone can register and call the pre-login endpoints. Use synthetic data only.
-  Use synthetic data only. A real deployment would need a data-processing and consent review (e.g. India's DPDP Act); none has been done.
- Registration requires an explicit consent checkbox (`LoginPage.jsx`). There is no parental-consent flow for patients under 18.
- The QR health card is plain JSON readable by anyone who scans it: id, name, age, gender, blood group, allergies, conditions, medications, mobile number, date of birth and emergency contact name and phone. It deliberately excludes mental-health fields (the on-screen card shows them).
- `prediction.py` prints the first 12 characters of `GROQ_API_KEY` at start-up.

## Before publishing the repository
The zip contained `.env`, `.env.bak*`, database files and backups, `dev_outbox.jsonl` (OTPs), `server.log`, `.DS_Store`, `__MACOSX/` and `node_modules`/`venv` folders. None were read for this review. Add the provided `.gitignore`, make sure none of them were ever committed (`git log --all -- .env`), and rotate any key that was ever in a committed file. Screenshots in `docs/screenshots` have the email column blurred in `13-admin-patients.png`.
