# 🏥 MediAlert — AI-Assisted Clinical Decision-Support Prototype

> **Full-stack healthcare prototype** (FastAPI · React · SQLite · Groq-hosted LLM) that combines a **NEWS2 calculator based on RCP charts (owner-reported chart review; not a full-document verification)**, **precautionary warning signs**, a **deterministic symptom matcher with a constrained LLM re-ranker**, **PHQ-9 / GAD-7 screening**, general first-aid information, and a separate **admin console**.
>
> ⚠️ **MediAlert is a student/portfolio project. It is *not* a medical device, is *not* clinically validated, and no clinician has reviewed its rules.** It does not diagnose. Always contact a qualified professional — in India call **112** (or **102 / 108** for an ambulance) in an emergency. The project owner reports checking these numbers against official sources; supporting URLs and verification dates are not recorded in the medical references register.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688) ![React](https://img.shields.io/badge/React-18-61DAFB) ![DB](https://img.shields.io/badge/DB-SQLite-003B57) ![Status](https://img.shields.io/badge/status-prototype%20%E2%80%93%20not%20clinically%20validated-orange)

**Contents:** [1 Intro](#1-introduction) · [2 Problem](#2-problem-statement) · [3 Objectives](#3-project-objectives) · [4 Features](#4-key-features) · [5 Screenshots](#5-application-screenshots) · [6 Architecture](#6-system-architecture) · [7 Stack](#7-technology-stack) · [8 AI workflow](#8-ai-workflow-and-prediction-pipeline) · [9 Clinical safety](#9-medical-scoring-and-clinical-safety) · [10 Security](#10-authentication-and-security) · [11 Structure](#11-project-directory-structure) · [12 Install](#12-installation-and-local-setup) · [13 Env](#13-environment-variable-configuration) · [14 Run](#14-running-frontend-and-backend) · [15 API](#15-api-documentation) · [16 Tests](#16-testing) · [17 References](#17-medical-and-technical-references) · [18 Limits](#18-limitations-and-responsible-ai-disclaimer) · [19 Future](#19-future-improvements) · [20 Credits](#20-contributors-and-acknowledgements) · [21 License](#21-license)

---

## 1. Introduction

MediAlert lets a patient register, enter vital signs and symptoms, and receive:

1. a **NEWS2 early-warning score** (Royal College of Physicians, 2017) with explicit handling of missing data;
2. **precautionary warning signs** and a "seek care now / seek assessment" recommendation;
3. a **short list of possibly-related conditions** drawn only from a fixed list of 38, ranked by a deterministic symptom-overlap matcher and explained by an LLM;
4. **PHQ-9 / GAD-7 mental-health screening** with a PHQ-9 item 9 human follow-up prompt;
5. an emergency **first-aid knowledge base**, an SOS alert flow, a QR **health card**, a PDF report, and an AI-written **health-history summary**.

Administrators use a separate, role-based console (patients, audit trail, issues, feedback, notifications, emergency logs).

**Screening vs. decision support vs. diagnosis.** *Screening* (PHQ-9/GAD-7) flags who may benefit from a professional assessment. *Decision support* (NEWS2, warning signs, condition suggestions) prompts a human to look closer. *Diagnosis* requires clinical examination and tests by a qualified clinician. **MediAlert performs the first two only, and does so as an unvalidated prototype.**

## 2. Problem statement

In India, early recognition of acute deterioration and timely escalation are hampered by delayed care-seeking, low awareness of warning signs, and scattered personal health records. MediAlert explores how a lightweight web app could (a) apply a published early-warning score consistently, (b) surface red-flag symptoms, (c) keep a patient's history and emergency information in one place, and (d) do so with **transparent limitations** rather than opaque AI claims.

## 3. Project objectives

- Implement the NEWS2 scoring structure from the RCP charts, document known deviations, and avoid claiming full RCP compliance or clinical validation.
- Keep AI **constrained by candidate lists and output checks, and clearly separated** from safety-relevant logic (an LLM can never lower a warning or invent a condition).
- Demonstrate secure full-stack engineering: dual auth (patient/admin), OTP, lockouts, audit trails, security headers.
- Be honest: separate *implemented*, *partial* and *planned* features, and never claim clinical validation.

## 4. Key features

Status legend (implementation status only; **not medical or clinical verification**): ✅ implemented and recorded in code review · 🟡 partial / dev-mode / caveats · 🔲 not implemented.

| # | Feature | Status | Implementation notes (previous code audit; medical verification is separate) |
|---|---|---|---|
| 1 | Patient registration + PIN login | ✅ | Consent required; email required; 4–6 digit PIN (bcrypt) |
| 2 | Email OTP login / PIN reset / email verification | 🟡 | Email-only; real delivery via Resend **or** local dev outbox file |
| 3 | NEWS2 scoring (RCP 2017) | ✅ | Code implementation recorded by previous code-reading audit, not re-inspected here; owner reports chart-only review (not the full RCP report); Scale 1 only; age/pregnancy gating; missing ≠ 0 |
| 4 | Warning-sign (red-flag) detection | 🟡 | 20 precautionary keys, **unsourced & unvalidated**; require qualified clinical review; includes free-text symptoms |
| 5 | Triage colour (RED/YELLOW/GREEN) | 🟡 | **Disabled by default** — returns "Not classified – clinician review required" |
| 6 | 38-disease symptom matcher + LLM re-rank | ✅ | Hard-coded disease–symptom mappings feed the deterministic matcher (per previous code-reading audit); only some mappings were cross-checked against general medical sources (owner-reported; which ones is not recorded); not all verified against primary guidelines |
| 7 | AI fallback suggestions (no-match case) | 🟡 | Separate, filtered, ≤3 items, disclaimer-labelled |
| 8 | AI health-record summary | ✅ | Groq; non-blocking numeric-consistency check (logs only) |
| 9 | PHQ-9 / GAD-7 screening | 🟡 | Owner-reported scoring checks; item wording differs from the originals; Hindi translation unvalidated; PHQ-9 item 9 is a human follow-up prompt, not a suicide-risk assessment |
| 10 | Alerts, follow-up tracker, deterioration trend, insights | ✅ / 🟡 | Derived from NEWS2; trend and wellness score are **experimental** |
| 11 | Emergency guide (14 topics) | 🟡 | Static educational content; owner reports checking topic content, but topic-level source documentation is incomplete and not independently verified |
| 12 | SOS alert (WhatsApp Business → SMS) | 🟡 | Server-side flow works; **no provider configured → dev-mode (nothing sent)** |
| 13 | Health card + QR, PDF medical report | ✅ | QR holds name, DOB, phone, allergies, medications (see privacy note) |
| 14 | Hindi UI | 🟡 | Runtime dictionary translation; coverage not guaranteed; admin UI English only |
| 15 | PWA / offline banner | 🟡 | Precache + banner exist; API caching rule targets a placeholder host; icons not in ZIP |
| 16 | Admin console (RBAC, MFA login, audit, issues, feedback, emergency logs) | 🟡 | TOTP verify exists; **MFA setup/enable endpoints missing in backend** (see §10) |
| 17 | Docker deployment | 🔲 / 🟡 | Backend Dockerfile only; compose is currently broken (see §12) |
| 18 | Trained ML disease model | 🔲 | None. `scikit-learn`/`xgboost` are listed in `requirements.txt` but **never imported** |
| 19 | Multi-provider AI fallback | 🔲 | Groq only; "fallback" means deterministic safe responses |

## 5. Application screenshots

> Screenshots are from a **local development build** (`localhost:5173`). SOS rows tagged `DEV` mean no real WhatsApp/SMS provider is configured, so nothing was delivered.

### 5.1 Patient app

**Registration** — consent, email, PIN and emergency contact in a two-step form.

<img src="docs/screenshots/01-registration.png" alt="Patient registration" width="100%">

**Clinical assessment** — NEWS2 vitals, symptom picker, free-text description, symptom details and risk factors.

| Vitals + symptoms | Symptom details + context |
|---|---|
| <img src="docs/screenshots/02-assessment-vitals.png" alt="Assessment: vitals and symptoms" width="100%"> | <img src="docs/screenshots/03-assessment-symptom-details.png" alt="Assessment: symptom details" width="100%"> |

**Results** — NEWS2 breakdown with missing-data handling, warning signs, triage state, possible conditions and follow-up.

| NEWS2 + warnings | Triage + possible conditions | Recommendations + follow-up |
|---|---|---|
| <img src="docs/screenshots/04-results-news2.png" alt="Results: NEWS2" width="100%"> | <img src="docs/screenshots/05-results-triage-conditions.png" alt="Results: triage and conditions" width="100%"> | <img src="docs/screenshots/06-results-recommendations.png" alt="Results: recommendations" width="100%"> |

**Mental-health screening** — PHQ-9 / GAD-7 with past screenings.

| Questionnaire | Submit + history |
|---|---|
| <img src="docs/screenshots/07-mental-health-phq9.png" alt="PHQ-9 questionnaire" width="100%"> | <img src="docs/screenshots/08-mental-health-submit.png" alt="PHQ-9 submit and past screenings" width="100%"> |

**Smart health card** — emergency profile, latest vitals, QR code and SOS.

| Card | QR + SOS |
|---|---|
| <img src="docs/screenshots/09-health-card.png" alt="Smart health card" width="100%"> | <img src="docs/screenshots/10-health-card-qr-sos.png" alt="Health card QR and SOS" width="100%"> |

### 5.2 Admin console

| Dashboard | Charts |
|---|---|
| <img src="docs/screenshots/11-admin-dashboard.png" alt="Admin dashboard" width="100%"> | <img src="docs/screenshots/12-admin-dashboard-charts.png" alt="Admin dashboard charts" width="100%"> |

| Patients + audit trail | Emergency notification logs |
|---|---|
| <img src="docs/screenshots/13-admin-patients.png" alt="Admin patients" width="100%"> | <img src="docs/screenshots/14-admin-emergency-logs.png" alt="Emergency logs" width="100%"> |

## 6. System architecture

```mermaid
flowchart LR
  subgraph Client["Browser (React 18 + Vite PWA)"]
    UI["Patient UI<br/>Dashboard · Symptoms · Results · History<br/>Mental Health · Health Card · Emergency Guide"]
    ADM["Admin UI<br/>Patients · Audit · Issues · Feedback · Logs"]
    PDF["jsPDF report · QR · Zustand store"]
  end
  subgraph API["FastAPI backend (uvicorn)"]
    MW["CORS + Security-headers middleware"]
    PR["Patient routers<br/>X-API-Key + patient JWT"]
    AR["Admin routers<br/>admin JWT (+ role)"]
    SV["Services<br/>news2 · triage_engine · clinical_rules<br/>symptom_matching · prediction · mental_health<br/>alerts · deterioration · insights · email · emergency_alert"]
  end
  DB[("SQLite<br/>SQLAlchemy ORM")]
  FS[["data/ files<br/>dev_outbox.jsonl<br/>rule approvals + hash-chained audit log"]]
  GROQ["Groq API<br/>openai/gpt-oss-120b"]
  RESEND["Resend (email)"]
  WA["WhatsApp Business / SMS<br/>(unconfigured → dev mode)"]

  UI -->|REST/JSON| MW
  ADM -->|REST/JSON| MW
  MW --> PR
  MW --> AR
  PR --> SV
  AR --> SV
  SV --> DB
  SV --> FS
  SV -->|httpx| GROQ
  SV -->|httpx| RESEND
  SV -->|httpx| WA
```

**Key design decision — safety logic and AI are decoupled.** NEWS2, warning signs and triage run **without** any LLM call. A Groq outage, missing key or malformed reply can degrade the *condition suggestions* and *summaries* but cannot change the NEWS2 score, warnings or escalation text.

### Request flow for one assessment (`POST /visits/`)

```mermaid
sequenceDiagram
  participant P as Patient UI
  participant V as visits router
  participant N as news2.py
  participant T as triage_engine.py
  participant S as symptom_matching.py
  participant G as Groq
  participant D as SQLite
  P->>V: vitals + symptoms (+ free text), X-API-Key + Bearer JWT
  V->>N: compute_news2(vitals, age, pregnancy status)
  V->>T: assess_triage(NEWS2 result, symptoms incl. free-text matches)
  V->>S: normalize_freetext + score_diseases (38 diseases)
  S-->>V: candidates (≤10)
  V->>G: rank / explain candidates only
  G-->>V: JSON → validated against candidate names
  V->>D: store visit (NEWS2, triage, prediction JSON)
  V->>D: create alerts from NEWS2 / warning signs
  V-->>P: news2 + triage + prediction + alerts
```

## 7. Technology stack

| Layer | Technology (from code) |
|---|---|
| Backend | Python 3.11 (Dockerfile), FastAPI 0.111, Uvicorn, SQLAlchemy 2.0, Pydantic 2 |
| Database | SQLite (default); `DATABASE_URL` allows another SQLAlchemy URL (PostgreSQL **not tested**) |
| AI | **Groq** OpenAI-compatible chat-completions API, model `openai/gpt-oss-120b` (via `httpx`) |
| Auth/crypto | `python-jose` (HS256 JWT), `passlib` + bcrypt (PINs, admin passwords), `pyotp` (admin TOTP), HMAC-SHA256 OTP hashing |
| Email | Resend HTTP API, or a local JSONL "dev outbox" |
| Messaging | Meta WhatsApp Business Cloud API + generic SMS HTTP provider (both unconfigured) |
| Frontend | React 18, Vite 5, React Router 6, Zustand 4, Recharts, jsPDF + autotable, `qrcode`, lucide-react, html2canvas |
| PWA | `vite-plugin-pwa` / Workbox |
| Tests | pytest (backend only) |

> **Not used despite appearing in older docs:** Anthropic/Claude API, JWT-free API-key-only auth, a trained ML model, SHAP, linear-regression deterioration forecasting, a risk score of 0–100.

## 8. AI workflow and prediction pipeline

**What the "AI" actually is:** a **hybrid, rule-first pipeline**. The condition list is produced by a *deterministic matcher* using hard-coded disease–symptom mappings (per the previous code-reading audit; not re-inspected for this revision); a *large language model* (not a trained classifier of ours) only **re-ranks and explains** those pre-filtered candidates, and every name it returns is checked against the candidate list.

```mermaid
flowchart TD
  A["Checkbox symptoms + optional free text"] --> B["normalize_freetext<br/>synonym phrases, symptom-key substrings,<br/>body-part + pain-word pass"]
  B --> C["score_diseases over 38 diseases<br/>score = matched / disease's listed symptoms<br/>keep ≥ 0.15, max 10"]
  C -->|no candidates| N["Deterministic no-match message<br/>(Groq NOT called for ranking)"]
  C -->|candidates| D["Groq prompt: choose ONLY from candidates,<br/>no medicines, JSON only"]
  D --> E["Parse JSON (retry once, fix trailing commas)"]
  E --> F["Hard validation: name must equal a candidate<br/>cap 5 · regex strips medicine/dose text"]
  F -->|≥1 valid| OUT["Ranked suggestions + first-aid text + health literacy"]
  F -->|none valid| N
  N --> G["AI fallback (separate): ≤3 name+reason items,<br/>blocked-word filter, disclaimer, fail-closed"]
  G --> OUT2["Shown in its own labelled box"]
  D -. API/key/parse failure .-> FB["_fallback_response: 'AI ranking could not be completed'"]
```

| Component | Role | Is it ML? |
|---|---|---|
| `data/disease_symptoms.py` | 38 hand-written disease→symptom lists over a 132-symptom vocabulary | No — static data; only some mappings have been cross-checked against general medical sources (owner-reported; which ones is not recorded); not all verified against primary guidelines; source documents are not read by the application code (per previous audit) |
| `symptom_matching.py` | Synonym / substring normalization; overlap scoring | No — deterministic rules |
| Groq `gpt-oss-120b` (`temperature 0.3`, `reasoning_effort low`) | Rank, explain, write first-aid & plain-language text; AI summary; no-match suggestions | **Pre-trained LLM, used via API, not trained or fine-tuned here** |
| `_validate_ai_suggestions`, `_strip_medicine_advice` | Output safety filters (regex) | No |

**Providers & fallbacks (accurate statement).** Groq is the **only** AI provider. There is no secondary model. Fallbacks are: missing key → safe static response; structured no-match → deterministic message (+ optional filtered AI suggestions); JSON failure → one retry, then safe static response; any exception → safe static response. NEWS2/triage are independent of all of these.

**Known caveats:** `match_score` is *the fraction of a disease's listed symptoms that are present* (not a probability, not Jaccard). The LLM is still asked to emit a `probability` field; the Results page converts it into "High / Moderate match" labels and a bar — that number is **unvalidated model output, not a calibrated probability**. Free-text matching is substring-based and can produce false hits (e.g. "back" inside another word). The 38-disease list excludes some high-stakes conditions (e.g. heart attack, AIDS) by design; *"Paralysis (Brain Hemorrhage)"* overlaps with stroke and relies on the warning-sign rules for urgency.

**AI health summary** (`GET /patients/{id}/ai-summary`): the last 5 visits, follow-ups and mental-health screenings are formatted into a prompt; a regex check logs any number in the summary that does not appear in the source data. It is non-blocking and does **not** prove medical accuracy.

## 9. Medical scoring and clinical safety

According to the previous code-reading audit (not re-inspected for this documentation revision), the active scoring version is `clinical_v2`. The old custom 0–100 risk score and P1–P4 labels were recorded as retired, and `services/severity.py` was recorded as dead code (no importer).

### 9.1 NEWS2 (implementation recorded by previous code-reading audit — `services/news2.py`)

- Source connection: RCP NEWS2 (Dec 2017) charts and RCP March 2020 incomplete-score guidance. Code-level implementation is recorded by the previous code-reading audit and was **not re-inspected** for this documentation revision. The owner reports reviewing the charts only; the complete RCP report was **not checked line by line**. RCP compliance and clinical validation are **not claimed**.
- Parameters: respiratory rate, SpO₂ (**Scale 1 only**), supplemental O₂ (+2), systolic BP, pulse, consciousness (ACVPU; new confusion = 3), temperature (°F input → exact °C conversion). Max 20.
- Aggregate: ≥7 **HIGH**, 5–6 **MEDIUM**, single parameter = 3 **LOW-MEDIUM**, else **LOW**.
- **Missing data is never scored as 0** → status `INCOMPLETE`, total is a *minimum*; no data → `NO_DATA`.
- **Population gating:** age <16 → not calculated; 16–17 → review flag; pregnancy (self-reported, female only) *yes* → not calculated, *unsure* → caution flag.
- **Documented departures from the RCP chart:** Scale 2 disabled; value between two printed chart values takes the **higher** score; used outside hospital settings (not established by RCP). Pregnancy status is self-reported; age gating is applied as described above. These are implementation details carried from the previous code-reading audit, not re-inspected here.
- NEWS2 is **not** a wellness score and **not** a triage colour; the code sets `used_to_assign_colour = False`.

### 9.2 Warning signs & triage (implementation recorded by previous code-reading audit; `triage_engine.py`, `clinical_rules.py`)

- 20 symptom keys can raise a *precautionary warning / clinical concern* (`HIGH` / `ELEVATED`) — all marked **UNVALIDATED_PRECAUTIONARY** and **not clinically validated**. The list has no single identified source and requires qualified clinical review. Concern is the *maximum* of warning signs, NEWS2 category and any active rule set; **a low or incomplete NEWS2 never lowers it.** (Implementation details are from the previous code-reading audit and were not re-inspected.)
- A RED/YELLOW/GREEN **colour** is assigned only by an **approved rule set**. Three rule sets exist; **all are disabled by default**, so `triage_category = null` and the label is *"Not classified – clinician review required"*. Activation needs a recorded approver, role, date and evidence reference, written to an append-only **SHA-256 hash-chained audit log**. (MediAlert cannot verify the approver's credentials — it is an accountability trail, not clinical approval.) BLACK is never assigned.
- The MoHFW 2023 adult RED criteria rule set is recorded as implemented but inactive by the previous code-reading audit; that code status was not re-inspected. Its criteria were extracted via an automated web-fetch summary and are **not verified against the original document**. The exact source title and URL remain unconfirmed. The MoHFW 2024 reference also remains partially verified only: its original PDF is not archived, its official URL is unverified, and the recorded p.20/p.22 Yellow/Green inconsistency is unresolved.

### 9.3 Mental-health screening (implementation recorded by previous code-reading audit; `services/mental_health.py`)

| Tool | Items | Range | Bands implemented |
|---|---|---|---|
| PHQ-9 | 9 | 0–27 | 0–4 minimal · 5–9 mild · 10–14 moderate · 15–19 moderately severe · 20–27 severe |
| GAD-7 | 7 | 0–21 | 0–4 minimal · 5–9 mild · 10–14 moderate · 15–21 severe |

The previous code-reading audit recorded PHQ-9 / GAD-7 scoring implementations; code was **not re-inspected** for this revision. The project owner reports checking scoring, but this is **owner-reported**, not independent or clinical validation. The score ranges above are retained as recorded in the register. **Both instruments use wording that differs from the originals**; exact item-by-item conformity is not established. Hindi translations have **not been validated**. PHQ-9 item 9 > 0 is only a **prompt for human follow-up**, not a suicide-risk assessment. The functional-difficulty question is **not collected**. Helpline verification is owner-reported; official URLs and dates are not recorded in the register. Details: [`docs/MEDICAL_REFERENCES.md`](docs/MEDICAL_REFERENCES.md) (section 4, B1–B3).

### 9.4 Other safety behaviour

- **No-medicine policy:** the LLM prompt forbids drug/dose advice and a regex strips any step that mentions one; PHQ-9/GAD-7 recommendation strings (static) still mention "consider medication" as a referral prompt — pending clinician review.
- **Experimental indicators** — *Deterioration trend* and *Insights wellness score* are experimental, non-clinical indicators. Their implementation details were recorded in the previous code-reading audit and have not been re-inspected for this documentation revision. They must not be used for triage.
- **Evidence levels recorded in code:** `guideline_referenced` (NEWS2 bands) · `software_tested` (yes) · `clinician_reviewed` (**no**) · `prospectively_validated` (**no**).

## 10. Authentication and security

```mermaid
flowchart LR
  subgraph Patient
    R["Register (consent + email + PIN)"] --> L["Login: Patient ID + PIN (bcrypt)"]
    L -->|5 failures| LK["3-min PIN lock (OTP still allowed)"]
    OTP["Email OTP (6-digit, HMAC-hashed,<br/>5-min expiry, 3 req/10 min, 5 tries)"] --> J["Patient JWT HS256 · 240 min"]
    L --> J
  end
  subgraph Admin
    AL["Email + password (bcrypt)"] -->|5 failures| AK["3-min account lock"]
    AL --> M{"MFA enabled?"}
    M -->|yes| TP["TOTP code → short-lived scoped token"] --> AJ["Admin JWT HS256 · 480 min"]
    M -->|no| AJ
    FP["Forgot password: email OTP"] --> AL
  end
```

**Roles.** *Patient* (own record only, enforced by `require_same_patient`), *admin*, *super_admin* (create/edit admins, delete patients). Patient and admin JWTs use **different secrets and token types**, so one cannot be replayed as the other.

**Implemented controls:** router-level `X-API-Key` on all patient APIs; bcrypt PIN/password hashing; hashed OTP storage with constant-time compare; generic errors and dummy hashing to blunt account enumeration; per-account lockouts; HTTP security headers (CSP `default-src 'none'`, `X-Frame-Options: DENY`, `nosniff`, referrer & permissions policy); CORS allow-list from env; Swagger/ReDoc/OpenAPI **disabled when `APP_ENV=production`**; production start-up refuses default/short JWT secrets and the default API key; admin audit trail of patient edits (`audit_logs`) and admin activity log (with IP); idle-timeout hook in the frontend.

**Security gaps found in the audit (fix before any real deployment):**

| Issue | Detail |
|---|---|
| **Admin MFA setup missing** | `POST /admin/mfa/{setup,enable,disable}` are called by the frontend (`client.js`, `AdminSecurityPage.jsx`) but **are not defined in any backend router**. Only the *verify-at-login* step exists, so MFA cannot be enabled through the app. |
| `X-API-Key` is not a secret | It is shipped in the browser bundle (`VITE_API_KEY`, default `dev-secret`). Treat it as a coarse gate only; real authorisation is the JWT. |
| Rate limits are in-memory / DB heuristics | The "unknown-ID" PIN failure counter lives in process memory. |
| TOTP secret stored in plain text | `admins.mfa_secret` is not encrypted at rest. |
| API key prefix is logged | `prediction.py` prints the first 12 characters of `GROQ_API_KEY` at start-up — remove. |
| Hard-coded developer path | `db/session.py` default `DATABASE_URL` points at `/Users/<developer>/Desktop/...`. Always set `DATABASE_URL`. |
| Sensitive files in the ZIP | `data/*.db*` backups, `data/dev_outbox.jsonl` (contains OTP codes by design), `backend/server.log`, an `.env.bak_*` file (not opened). **Do not commit them**; no `.gitignore` is present. |
| QR health card privacy | The QR encodes name, age, DOB, phone numbers, allergies, medications in clear JSON — anyone who scans it reads them. |

## 11. Project directory structure

```text
medialert_project/
├── README.md
├── LICENSE                      # MIT License
├── docker-compose.yml            # backend + frontend services (frontend Dockerfile missing)
├── docs/
│   ├── MEDICAL_REFERENCES.md     # references with per-item verification status (owner-reported vs documented; not clinical validation)
│   ├── clinical_scoring_methodology.md · clinical_reference_register.md
│   ├── clinical_limitations.md · scoring_audit_report.md
├── data/                         # runtime: SQLite DB, dev_outbox.jsonl, rule approvals/audit log  (git-ignore!)
├── backend/
│   ├── Dockerfile · requirements.txt (incomplete – see §12)
│   ├── app/
│   │   ├── main.py               # app factory, CORS, middleware, router mounting, /health
│   │   ├── auth.py / auth_admin.py   # API-key dependency · admin JWT + super-admin dependency
│   │   ├── db/                   # engine, session, Base
│   │   ├── models/               # 17 ORM tables (patients, visits, alerts, followups, mental_health, admins, otps, audit, notifications, issues, feedback, logs)
│   │   ├── schemas/              # Pydantic request/response models
│   │   ├── routers/              # patients, visits, symptoms(+mental health), alerts, predict(analytics/follow-up/insights), issues, feedback, notifications, admin_*
│   │   ├── services/             # news2, triage_engine, clinical_rules, prediction, symptom_matching, mental_health, alerts, deterioration, insights, followup_intelligence, health_card, email, emergency_alert, patient_auth, admin_security, otp_security, audit/activity/notification/issue services
│   │   ├── data/                 # disease_symptoms.py (38 diseases) · test_cases.py (24 synthetic cases)
│   │   └── middleware/           # security headers
│   ├── tests/                    # pytest: NEWS2, triage/rules, trends/insights/alerts, migration
│   ├── docs/                     # disease evidence mapping + evaluation report
│   ├── evaluate_structured_matching.py   # offline evaluation of the matcher
│   └── migrate_*.py              # idempotent SQLite migrations (also some at repo root)
├── frontend/
│   ├── vite.config.js · package.json
│   └── src/
│       ├── App.jsx               # router, layout, auth guards, offline banner
│       ├── api/client.js         # all API calls (X-API-Key + Bearer)
│       ├── pages/                # 14 patient pages + 9 admin pages
│       ├── components/           # layouts, notification bells, modals, idle banner
│       ├── data/emergencyKnowledgeData.js   # static first-aid content (14 topics)
│       ├── i18n/                 # runtime Hindi dictionary translator
│       ├── store/ · hooks/ · styles/ · utils/ (pdfReport.js, sos.js)
└── _patches/                     # one-off developer scripts and audit notes (not part of the app)
```

## 12. Installation and local setup

**Prerequisites:** Python 3.11+, Node.js 18+ and npm, git. A Groq API key is optional (without it, AI parts return the safe fallback).

```bash
git clone <your-repo-url> medialert_project
cd medialert_project
```

### Backend

> ⚠️ `backend/requirements.txt` is **incomplete**: it lacks packages the code imports (`python-jose`, `passlib`, `bcrypt`, `pyotp`, `qrcode`/`Pillow`, `email-validator`) and lists four unused ones (`scikit-learn`, `xgboost`, `pandas`, `joblib`). Until it is corrected, install as below.

```bash
cd backend
python3 -m venv venv && source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install "python-jose[cryptography]" "passlib[bcrypt]" "bcrypt==4.0.1" pyotp "qrcode[pil]" email-validator pytest
```

(`bcrypt==4.0.1` is the pin used during development to stay compatible with `passlib`.)

Create the database folder and the first **Super Admin** (interactive prompts; nothing is hard-coded):

```bash
mkdir -p ../data
export DATABASE_URL="sqlite:///$(cd .. && pwd)/data/medialert.db"
python3 -c "from app.db.session import engine; from app.db.base import Base; import app.main"   # creates tables
python3 migrate_admin_v1.py                              # prompts for name / email / password
```

> The other `migrate_*.py` scripts upgrade *older* databases. On a fresh database `Base.metadata.create_all` already creates the current schema.

### Frontend

```bash
cd ../frontend
npm install
```

### Docker (currently **not working as shipped**)

`docker-compose.yml` builds `./frontend`, but **no frontend Dockerfile exists**; it passes `ANTHROPIC_API_KEY` although the code reads `GROQ_API_KEY`; and its health-check uses `curl`, which `python:3.11-slim` does not include. Treat Docker as *planned* until fixed. The backend image alone can be built from `backend/Dockerfile`.

## 13. Environment variable configuration

Create a `.env` file (the author keeps it in the **project root**; `python-dotenv` also finds one in `backend/`). **Never commit it.** All names below were read from the code.

| Variable | Used by | Default | Purpose |
|---|---|---|---|
| `APP_ENV` | main, auth, email | `local` | `production` hides API docs and enforces strong secrets |
| `API_KEY` | `auth.py` | `dev-secret` | Coarse gate on patient APIs (also set `VITE_API_KEY` in the frontend) |
| `ADMIN_JWT_SECRET` | admin tokens | insecure dev default | ≥32 random chars in production |
| `PATIENT_JWT_SECRET` | patient tokens | insecure dev default | ≥32 chars, **different** from admin secret |
| `ADMIN_JWT_EXPIRE_MINUTES` / `PATIENT_JWT_EXPIRE_MINUTES` | tokens | `480` / `240` | Session length |
| `OTP_HASH_SECRET` | OTP hashing | dev-only value | **Required** in production |
| `DATABASE_URL` | `db/session.py` | developer's absolute Mac path | Always set explicitly |
| `CORS_ORIGINS` | main | `http://localhost:5173,http://localhost:3000` | Comma-separated allow-list |
| `GROQ_API_KEY` | `prediction.py` | empty | Enables AI ranking/summary/suggestions |
| `EMAIL_PROVIDER` | email service | `resend` if key present, else `outbox` | `outbox` = write to `data/dev_outbox.jsonl` (refused in production) |
| `RESEND_API_KEY`, `EMAIL_FROM` | email service | — / `onboarding@resend.dev` sender | Real email delivery |
| `DEV_OUTBOX_PATH` | email service | `<root>/data/dev_outbox.jsonl` | Dev outbox file |
| `WHATSAPP_BUSINESS_TOKEN`, `WHATSAPP_BUSINESS_PHONE_ID` | SOS | empty | Enable WhatsApp Business delivery |
| `SMS_PROVIDER_API_KEY`, `SMS_PROVIDER_API_URL`, `SMS_PROVIDER_FROM` | SOS | empty | SMS fallback (request body is a placeholder to adapt) |
| `MEDIALERT_DATA_DIR`, `MEDIALERT_RULE_APPROVALS_PATH`, `MEDIALERT_RULE_AUDIT_PATH` | clinical rules | `<root>/data/…` | Location of rule approvals / audit log |
| `VITE_API_URL`, `VITE_API_KEY` | frontend | `http://localhost:8000`, `dev-secret` | API base URL and key |

Minimal local `.env`:

```dotenv
APP_ENV=local
API_KEY=dev-secret
ADMIN_JWT_SECRET=replace-with-long-random-string
PATIENT_JWT_SECRET=replace-with-a-different-long-random-string
OTP_HASH_SECRET=replace-with-another-random-string
DATABASE_URL=sqlite:////absolute/path/to/medialert_project/data/medialert.db
EMAIL_PROVIDER=outbox
GROQ_API_KEY=
```

## 14. Running frontend and backend

```bash
# Terminal 1 – backend (http://localhost:8000, docs at /docs when APP_ENV != production)
cd backend && source venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2 – frontend (http://localhost:5173)
cd frontend
npm run dev
```

- Health check: `curl http://localhost:8000/health`
- Patient app: `http://localhost:5173/` · Admin sign-in: `http://localhost:5173/admin/login`
- With `EMAIL_PROVIDER=outbox`, OTP emails are appended to `data/dev_outbox.jsonl` (local development only).
- Production build: `cd frontend && npm run build` (output `frontend/dist`).

## 15. API documentation

Interactive docs: `http://localhost:8000/docs` (disabled in production). Summary of route groups (verified from the routers):

| Prefix | Auth | Main endpoints |
|---|---|---|
| `/patients` | API key (+ patient JWT, except onboarding) | `POST /lookup-id`, `POST /` (register), `POST /{id}/verify-pin`, `POST /{id}/set-pin`, `POST /otp/request`, `POST /otp/verify`, `POST /{id}/reset-pin`, `POST /verify-email`, `…/email-change/{request,confirm}`, `GET /{id}`, `PUT /{id}`, `GET /{id}/summary`, `GET /{id}/summary-v2`, `GET /{id}/health-card`, `GET /{id}/ai-summary`, `GET /{id}/audit-history`, `POST /{id}/sos-alert`; `GET /` (admin JWT) |
| `/visits` | API key + patient JWT | `POST /` (full pipeline), `GET /patient/{id}`, `GET /patient/{id}/detail`, `GET /{visit_id}`; `GET /` (admin JWT) |
| `/symptoms` | API key (+ JWT for screening) | `GET /list`, `GET /groups`, `GET /mental-health/questions/{PHQ9\|GAD7}?lang=`, `POST /mental-health/screen`, `GET /mental-health/{latest,history}/{id}` |
| `/alerts` | API key + patient JWT | `GET /patient/{id}`, `POST /patient/{id}/mark-read`, `POST /{id}/resolve`, `POST /{id}/status`; `GET /` (admin JWT) |
| `/data` | API key + patient JWT | `POST /followup`, `GET /followup/visit/{id}[/intelligence]`, `GET /deterioration/{id}`, `GET /insights/{id}`; `GET /analytics/{overview,risk-distribution}` (admin JWT) |
| `/issues`, `/feedback`, `/notifications` | API key + patient JWT | create / list own items, mark read, satisfaction rating |
| `/admin` | none → admin JWT | `POST /login`, `POST /mfa/verify-login`, `POST /logout`, `GET /me`, `POST /forgot-password/{request,reset}`, `POST /me/email-change/{request,confirm}` |
| `/admin/{admins,patients,audit,dashboard,issues,notifications,feedback,activity,emergency-logs}` | admin JWT (super-admin for admin CRUD and patient delete) | list/create/update/archive/restore patients, issue workflow (assign/accept/investigate/respond/reject/notes/status/close), dashboard overview, activity & audit logs, masked emergency logs |
| `/health` | none | liveness |

Example (patient flow, using the patient JWT returned by login):

```bash
curl -s -X POST http://localhost:8000/visits/ \
  -H "X-API-Key: dev-secret" -H "Authorization: Bearer <patient_jwt>" -H "Content-Type: application/json" \
  -d '{"patient_id":"<PATIENT_ID>","symptoms":["cough","high_fever"],"symptoms_freetext":"difficulty breathing",
       "vitals":{"pulse":96,"spo2":93,"temperature":101.5,"respiratory_rate":22,"blood_pressure":"118/76",
                 "supplemental_oxygen":false,"consciousness":"A"}}'
```

Response keys include `news2`, `triage`, `prediction` (`diseases`, `first_aid`, `when_to_hospital`, optional `ai_suggestions`), `alerts`. `risk_score` and `triage_level` are deliberately `null` (retired).

### Database (core relationships)

```mermaid
erDiagram
  PATIENTS ||--o{ VISITS : has
  PATIENTS ||--o{ ALERTS : receives
  VISITS   ||--o{ ALERTS : triggers
  VISITS   ||--o{ FOLLOWUPS : "followed by"
  PATIENTS ||--o{ FOLLOWUPS : has
  PATIENTS ||--o{ MENTAL_HEALTH_SCREENINGS : completes
  ADMINS   ||..o{ AUDIT_LOGS : "edits patient (by id)"
  ADMINS   ||..o{ ADMIN_ACTIVITY_LOGS : performs
  PATIENTS ||..o{ NOTIFICATIONS : "id reference"
  PATIENTS ||..o{ ISSUES : reports
  PATIENTS ||..o{ FEEDBACK : submits
  PATIENTS ||..o{ EMERGENCY_NOTIFICATION_LOGS : "SOS log"
  PATIENTS ||..o{ PATIENT_OTPS : "login/reset codes"
  ADMINS   ||..o{ ADMIN_OTPS : "reset codes"
```

Solid lines are real foreign keys; dotted lines are plain ID columns without a DB constraint. Additional tables: `issue_responses`, `issue_notes`.

## 16. Testing

```bash
cd backend && source venv/bin/activate
python3 -m pytest tests -q
```

**Result recorded when an earlier version of this README was prepared (Python 3.12, fresh environment): `127 passed in 0.20s`. It was not re-run for this documentation revision.**

| File | Covers |
|---|---|
| `test_news2.py` | every NEWS2 band edge, °F→°C boundaries, missing data, age gating, pregnancy, Scale 2 fallback |
| `test_triage_and_rules.py` | triage precedence, disabled rule sets, approval + hash-chained audit log |
| `test_trend_insights_alerts.py` | deterioration trend, wellness indicator, alert generation |
| `test_migration.py` | idempotent `migrate_clinical_scoring_v2` |

**Not covered by automated tests:** auth/OTP/lockout flows, HTTP endpoints, the Groq pipeline and its validators, PHQ-9/GAD-7 scoring, email/SOS, and the entire frontend. Passing tests show the code implements the stated rules — **they are not clinical validation.**

**Offline matcher evaluation:** `python3 backend/evaluate_structured_matching.py` runs 24 *synthetic* cases against the deterministic matcher only (no LLM). The recorded run (not re-run for this documentation revision) reports Top-1 = 5/5 on five "strong" cases and 3/3 correct empty results on no-match cases — a **sanity check on a tiny hand-made set, not an accuracy claim**. The end-to-end (LLM-inclusive) pipeline has **not** been measured.

## 17. Medical and technical references

Full detail, verification status and the feature-to-document audit: **[`docs/MEDICAL_REFERENCES.md`](docs/MEDICAL_REFERENCES.md)**. The finalized register distinguishes implementation connections recorded by the previous code-reading audit from owner-reported checks and documentation gaps. **No reference is fully verified (document read in full and content cross-checked), and no feature has undergone clinical validation or clinician approval.** Code-level connections below have not been re-inspected for this README revision.

**Implementation connections recorded by the previous code-reading audit (not re-inspected here)**
- Royal College of Physicians (RCP). *National Early Warning Score (NEWS) 2: Standardising the assessment of acute-illness severity in the NHS.* London: RCP; Dec 2017 — [PDF](https://www.rcp.ac.uk/media/a4ibkkbf/news2-final-report_0_0.pdf). The project owner reports reviewing the NEWS2 charts only, not the complete report line by line. Full RCP compliance and clinical validation are not claimed.
- RCP. *NEWS2: Additional implementation guidance.* Mar 2020 — [PDF](https://www.rcp.ac.uk/media/umzn4ntq/news2_additional-guidance-002-_0.pdf). Partially verified by owner report; exact section/page mapping is not recorded.
- Kroenke K, Spitzer RL, Williams JBW. *The PHQ-9: Validity of a Brief Depression Severity Measure.* J Gen Intern Med 2001;16(9):606–613 — [DOI](https://doi.org/10.1046/j.1525-1497.2001.016009606.x) · [PMC1495268](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC1495268/). The previous code-reading audit recorded PHQ-9 scoring implementation. Scoring checks are owner-reported; item wording differs from the original.
- Spitzer RL, Kroenke K, Williams JBW, Löwe B. *A Brief Measure for Assessing Generalized Anxiety Disorder: The GAD-7.* Arch Intern Med 2006;166(10):1092–1097 — [DOI](https://doi.org/10.1001/archinte.166.10.1092). The previous code-reading audit recorded GAD-7 scoring implementation. Scoring checks are owner-reported; item wording differs from the original and exact conformity remains pending.

**Consulted / cited references and verification limitations**
- NICE. *Acutely ill adults in hospital: recognising and responding to deterioration* (CG50; 2007) — [link](https://www.nice.org.uk/guidance/cg50). Design guidance only; owner-reported partial verification; no NICE rule is recorded as implemented.
- Ministry of Health and Family Welfare (MoHFW), Government of India. *Operational Guidelines on Improving Patient Care Services across Hospitals* (2024; Office Order Z-28016/35/2024-PMSSY-IV). Owner-reported partial verification only. Original PDF is not archived, official URL is unverified, and the recorded p.20/p.22 Yellow/Green inconsistency remains unresolved. Used for terminology / design guidance only (its rule set is recorded as disabled); no numeric criteria are attributed to this document.
- Directorate General of Health Services (DGHS), MoHFW. *Hospital Manual* (Apr 2025). Policy-level citation only; owner-reported partial verification; clause wording was not confirmed in the previous audit.
- MoHFW, Government of India. 2023 District Hospital emergency-care guidelines (exact title unconfirmed). The adult RED criteria are recorded as implemented but inactive by the previous code-reading audit; they were reportedly extracted from an automated web-fetch summary and are **not verified against the original document**. No URL is published here.
- A7 warning-sign register: 20 precautionary keys, no single source identified; unvalidated and requiring qualified clinical review.
- A8 disease–symptom mappings: WHO, ICMR Standard Treatment Workflows, NICE, GINA, India NTEP / NVBDCP and other source families are named as background only. Hard-coded mappings are used by the deterministic matcher; source documents are not read by application code (per previous audit). Only some mappings were cross-checked against general medical sources (owner-reported; which ones is not recorded); it is not claimed that all 38 mappings were verified against primary guidelines. No specific source URLs are recorded.
- ICMR AI-ethics reference and the “Disease Prediction Using Machine Learning” dataset are incomplete references; exact title/year or origin/licence is not confirmed. Do not cite them as verified sources.
- WHO. *Mental Health Gap Action Programme (mhGAP) guideline for mental, neurological and substance use disorders*, 3rd ed. (2023) — [link](https://who.int/publications/i/item/9789240084278). Design guidance only; no recommendation-level mapping to the application is recorded.
- American Heart Association (AHA). *Part 7: Adult Basic Life Support: 2025 American Heart Association Guidelines for Cardiopulmonary Resuscitation and Emergency Cardiovascular Care.* Circulation 2025;152(16_suppl_2):S448–S478 — [DOI](https://doi.org/10.1161/CIR.0000000000001369) · [PubMed 41122888](https://pubmed.ncbi.nlm.nih.gov/41122888/). Owner reports guideline/chart-only review. DOI/code mapping and step content were not independently reconfirmed in this revision; no line-by-line verification is claimed. Adult BLS only.
- World Health Organization (WHO) and International Committee of the Red Cross (ICRC). *Basic Emergency Care: Approach to the acutely ill and injured* (2018) — [link](https://www.who.int/publications/i/item/9789241513081). Owner reports selected-sections review; exact module/page mapping to MediAlert steps is incomplete.
- Other first-aid topics: owner reports checking the topic content, but exact titles, editions, URLs and page-level mappings are missing. This is user-reported verification with documentation pending, not independent source verification. Until documented, describe these as general public first-aid information.
- Emergency numbers and helplines (112; 102 / 108; poison and mental-health helplines): the project owner reports checking the numbers against official sources. This is **owner-reported**, not independently documented in the register; supporting official URLs and verification dates are not recorded there.

**Not incorporated / incomplete references**
- Paediatric BLS and special-circumstance references (including candidate AHA/ILCOR material): incomplete; the register does not identify which references were added or where. MediAlert paediatric BLS is not covered.
- *2024 American Heart Association and American Red Cross Guidelines for First Aid*: general reference only; exact DOI/official URL and topic mapping are not confirmed.
- Original MoHFW 2023 and 2024 PDFs: not archived in the project repository; original-document verification is not done.
- Five priority disease mappings (TB, dengue, malaria, typhoid and “Paralysis (Brain Hemorrhage)”): pending; not all checked against original guidelines.

**Technical:** FastAPI, SQLAlchemy, Pydantic, React, Vite, [Groq API](https://console.groq.com/docs), [Resend](https://resend.com/docs), Meta WhatsApp Business Cloud API.

## 18. Limitations and responsible-AI disclaimer

- **Not a medical device; not clinically validated; not clinician-reviewed.** Use only for learning and demonstration. Never delay professional or emergency care because of this app.
- **Condition suggestions are not diagnoses.** They come from a small hand-written symptom table (38 conditions; only some cross-checked against general medical sources, not all verified against primary guidelines) plus an LLM that can be wrong. The LLM "probability" is not calibrated. Conditions outside the list cannot be suggested except through the clearly-labelled AI fallback box.
- **NEWS2** was designed for hospital observation charts; self-measured home vitals are unreliable; MediAlert uses Scale 1 only (Scale 2 is disabled), applies age/pregnancy gating, and uses the higher score for values between printed chart values. Pregnancy status is self-reported. The owner reports reviewing the charts, not the complete RCP report line by line; the code details are from the previous code-reading audit and were not re-inspected for this revision. **Complete RCP compliance and clinical validation are not claimed.** A *low NEWS2 never means "safe"*.
- **Warning-sign rules comprise 20 precautionary, unvalidated keys with no single identified source**; they require qualified clinical review. The triage colour is switched off by default. The MoHFW 2023 RED criteria are not verified against the original document; the MoHFW 2024 reference retains unresolved PDF/URL and internal-consistency limitations.
- **Mental-health scores are screening results, not diagnoses**; PHQ-9 and GAD-7 wording differs from the original instruments; Hindi translation is unvalidated; scoring checks are owner-reported. PHQ-9 item 9 is a human follow-up prompt, not a suicide-risk assessment.
- **First-aid content is general public educational information**, not a clinical protocol or a replacement for professional emergency care. The owner reports chart/guideline-only review of AHA 2025 and selected-sections review of WHO–ICRC Basic Emergency Care; AHA DOI/code mapping was not independently reconfirmed in this revision, and WHO–ICRC module/page mapping is incomplete. Other topic checks are owner-reported with documentation pending; do not describe all topics as source-verified.
- **Emergency numbers and helplines:** the project owner reports checking the listed numbers against official sources, but supporting official URLs and verification dates are not recorded in the medical references register; these checks are not independently documented there.
- **Data & privacy:** health data is stored in plain SQLite without encryption at rest; consent is captured but no formal data-protection (e.g., DPDP Act) compliance review has been done; synthetic/test data only.
- **Operational:** SOS and SMS/WhatsApp are dev-mode stubs; MFA setup is missing; Docker is broken; requirements are incomplete; no CI; no authentication/endpoint tests.

## 19. Future improvements

*Priority order, each item is **planned**, not implemented.*

1. Fix `requirements.txt`, add `.gitignore`, remove secrets/backups/logs from the repo, remove the hard-coded `DATABASE_URL` default and the API-key-prefix log line.
2. Implement `/admin/mfa/{setup,enable,disable}` and encrypt TOTP secrets.
3. Add the missing frontend Dockerfile, correct compose env vars, health-check without `curl`.
4. Source-by-source verification of the highest-risk disease mappings and every first-aid topic; store exact document details, page-level citations and verification dates in data files.
5. Qualified clinician review of all 20 precautionary warning-sign keys and of the MoHFW RED rule set; resolve the MoHFW 2023 original-document and 2024 PDF/URL limitations before considering any rule activation or triage colour.
6. Replace the displayed LLM `probability` with the deterministic match label only.
7. API/auth/PHQ-GAD tests, CI, and an end-to-end evaluation of the full pipeline on a clinician-labelled dataset.
8. Review PHQ-9/GAD-7 item wording against the originals; add the functional-difficulty questions where appropriate; obtain validated Hindi translations; record official source URLs and verification dates for every emergency number and helpline.
9. Real SMS/WhatsApp providers; PostgreSQL + Alembic; encryption at rest; DPDP-aligned consent and retention policy; paediatric NEWS and pregnancy-aware scoring (separate, sourced tools).

## 20. Contributors and acknowledgements

- **Ayush Dwivedi** — design, development and documentation · B.Tech student (CSE), SRM Institute of Science and Technology, Delhi-NCR Campus. *(Add GitHub / LinkedIn links.)*
- Acknowledgements: the Royal College of Physicians for the openly available NEWS2 charts (copyright RCP — acknowledged here as the RCP requires); the authors of PHQ-9 and GAD-7; WHO, ICRC, AHA, NICE and MoHFW for public guidance; Groq, Resend, FastAPI, SQLAlchemy and React open-source communities.

## 21. License

This project is licensed under the **MIT License**. See the [`LICENSE`](LICENSE) file in the repository root for the full license text.

The MIT License applies to the original project code and accompanying materials that the project owner is authorized to license. Third-party libraries, APIs, datasets, medical references and other external materials remain subject to their respective licenses and terms.

> **Emergency (India):** 112 (national) · 102 / 108 (ambulance). If you or someone else may be in immediate danger, call first, use this app later.
