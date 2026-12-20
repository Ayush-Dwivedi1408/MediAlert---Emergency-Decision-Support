# Setup and configuration

**Prerequisites:** Python 3.11+, Node.js 18+, npm, git. A Groq API key is optional; without it the AI parts return a safe static response. Do **not** commit `.env`.

## Backend
```bash
cd backend
python3 -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt   # includes psycopg2-binary, python-jose, passlib, bcrypt, pyotp, qrcode
pip install pytest                # only needed for the tests
mkdir -p ../data
export DATABASE_URL="sqlite:///$(cd .. && pwd)/data/medialert.db"   # optional; default is sqlite:///./data/medialert.db. For PostgreSQL use a postgresql:// URL (a postgres:// URL is rewritten automatically)
python3 migrate_admin_v1.py       # creates tables and asks for the first Super Admin (name, email, password prompts)
uvicorn app.main:app --reload --port 8000
```
Tables are also created automatically when the app starts (`Base.metadata.create_all`). `bcrypt==4.0.1` is a compatibility pin for `passlib`.

## Frontend
```bash
cd frontend && npm install && npm run dev      # http://localhost:5173
```
Admin sign-in: `http://localhost:5173/admin/login`. Health check: `curl http://localhost:8000/health`. With `EMAIL_PROVIDER=outbox`, OTP emails are written to `data/dev_outbox.jsonl` (local development only; never commit it). Production build: `cd frontend && npm run build`.

## Tests
```bash
cd backend && python3 -m pytest tests -q
```

## Deployment
The live build runs the frontend on Vercel, the backend on Render and the database on Neon (PostgreSQL). Set `DATABASE_URL`, the JWT secrets, `CORS_ORIGINS` (your Vercel URL) and `VITE_API_URL` in the respective dashboards.

## Docker
Not working as shipped (see LIMITATIONS #19); only the backend image can be built.

## Environment variables (read by the code)
| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `local` | `production` hides API docs and enforces strong secrets |
| `PATIENT_JWT_SECRET`, `ADMIN_JWT_SECRET` | insecure dev default | ≥ 32 random characters and different from each other in production |
| `PATIENT_JWT_EXPIRE_MINUTES` / `ADMIN_JWT_EXPIRE_MINUTES` | `240` / `480` | Session length |
| `OTP_HASH_SECRET` | dev value | Required in production |
| `DATABASE_URL` | `sqlite:///./data/medialert.db` | SQLite or PostgreSQL connection URL |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | Comma-separated allow-list |
| `GROQ_API_KEY` | empty | Enables AI ranking, summary, suggestions |
| `EMAIL_PROVIDER` | `resend` if a key exists, else `outbox` | `outbox` is refused in production |
| `RESEND_API_KEY`, `EMAIL_FROM` | empty / `onboarding@resend.dev` | Real email delivery |
| `DEV_OUTBOX_PATH` | `<root>/data/dev_outbox.jsonl` | Dev outbox file |
| `WHATSAPP_BUSINESS_TOKEN`, `WHATSAPP_BUSINESS_PHONE_ID` | empty | WhatsApp Business delivery |
| `SMS_PROVIDER_API_KEY`, `SMS_PROVIDER_API_URL`, `SMS_PROVIDER_FROM` | empty | SMS fallback (request body is a placeholder) |
| `MEDIALERT_DATA_DIR`, `MEDIALERT_RULE_APPROVALS_PATH`, `MEDIALERT_RULE_AUDIT_PATH` | `<root>/data/...` | Rule approvals and audit log |
| `VITE_API_URL` | `http://localhost:8000` | API base URL for the frontend |

Defaults other than those read directly from `getenv` calls were carried over from the earlier README. Check `.env.example`.
