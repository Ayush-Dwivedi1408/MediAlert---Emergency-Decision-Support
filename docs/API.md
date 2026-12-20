# API summary

Routes read from `backend/app/main.py` and `routers/` on 2026-12-20. Interactive docs at `http://localhost:8000/docs` (disabled when `APP_ENV=production`). Patient routes require a patient JWT and enforce `require_same_patient`. The earlier router-level `X-API-Key` gate was removed in the deployed code. The only unauthenticated routes are the pre-login ones (`POST /patients/`, `/patients/lookup-id`, `/{id}/verify-pin`, `/{id}/reset-pin`, `/otp/request`, `/otp/verify`, `/verify-email`; admin `login`, `mfa/verify-login`, `forgot-password/*`) and the static symptom/question lists (`GET /symptoms/list`, `/groups`, `/mental-health/questions/{type}`). `/admin/*` routes require an admin JWT (login and forgot-password excepted).

| Prefix | Main routes |
|---|---|
| `/patients` | `POST /lookup-id`, `POST /` (register), `POST /{id}/verify-pin`, `/set-pin`, `/reset-pin`, `POST /otp/request`, `/otp/verify`, `POST /verify-email`, `/{id}/email-change/{request,confirm}`, `GET/PUT /{id}`, `GET /{id}/summary`, `/summary-v2`, `/health-card`, `/ai-summary`, `/audit-history`, `POST /{id}/sos-alert`, `GET /` (admin only) |
| `/visits` | `POST /` (full assessment pipeline), `GET /patient/{id}`, `/patient/{id}/detail`, `/{visit_id}`, `GET /` (admin only) |
| `/symptoms` | `GET /list`, `/groups`, `GET /mental-health/questions/{type}`, `POST /mental-health/screen`, `GET /mental-health/latest/{id}`, `/history/{id}` |
| `/alerts`, `/notifications`, `/issues`, `/feedback` | patient-scoped list/read/resolve/create routes |
| `/data` | `POST /followup`, `GET /followup/visit/{id}[/intelligence]`, `GET /deterioration/{id}`, `/insights/{id}`, `GET /analytics/*` (admin only) |
| `/admin` | `POST /login`, `/mfa/verify-login`, `/logout`, `GET /me`, `/forgot-password/{request,reset}`, `/me/email-change/{request,confirm}` |
| `/admin/{admins,patients,audit,dashboard,issues,notifications,feedback,activity,emergency-logs}` | management, archive/restore/delete, issue workflow, analytics, masked emergency logs |
| `/health` | liveness |

Example assessment request:
```bash
curl -s -X POST http://localhost:8000/visits/ \
  -H "Authorization: Bearer <patient_jwt>" -H "Content-Type: application/json" \
  -d '{"patient_id":"<PATIENT_ID>","symptoms":["cough","high_fever"],"symptoms_freetext":"difficulty breathing",
       "vitals":{"pulse":96,"spo2":93,"temperature":101.5,"respiratory_rate":22,"blood_pressure":"118/76",
                 "supplemental_oxygen":false,"consciousness":"A"}}'
```
The response includes `news2`, `triage`, `prediction` (`diseases`, `first_aid`, `when_to_hospital`, optional `ai_suggestions`) and `alerts`. Field names are from the earlier README and `schemas/visit.py` was not re-read; check `/docs` for the exact schema.
