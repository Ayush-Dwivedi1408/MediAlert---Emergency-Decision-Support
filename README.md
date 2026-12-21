# 🏥 MediAlert — AI-Powered Emergency Decision Support System

> A full-stack prototype that applies the **NEWS2 early-warning score** with deterministic safety rules, and uses an LLM only to **rank and explain** candidates produced by a rule-based symptom matcher.

> ⚠️ **Not a medical device. Not clinically validated. No clinician has reviewed the rules.** MediAlert does not diagnose. In an emergency in India call **112** (or **102 / 108** for an ambulance).

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688) ![React](https://img.shields.io/badge/React-18-61DAFB) ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00) ![Tests](https://img.shields.io/badge/tests-127%20passing-brightgreen) ![Status](https://img.shields.io/badge/status-prototype-orange)

## Contents
[1 Live demo and links](#1-live-demo-and-links) · [2 Application screenshots](#2-application-screenshots) · [3 Problem statement and solution](#3-problem-statement-and-solution) · [4 Key features](#4-key-features) · [5 Architecture](#5-architecture) · [6 Tech stack](#6-tech-stack) ·[7 Database design](#7-database-design) · [8 AI pipeline and evaluation](#8-ai-pipeline-and-evaluation) · [9 Security and medical safety](#9-security-and-medical-safety)  · [10 Testing results](#10-testing-results) · [11 Installation and deployment](#11-installation-and-deployment) · [12 Limitations](#12-limitations) · [13 Author and license](#13-author-and-license)

---

## 1. Live demo links
| | |
|---|---|
| 🌐 **Live demo** | <https://medialert-support.vercel.app> |

 The backend is on a free tier, so the first request after idle time can be slow.The demo is public: **use synthetic data only.**

## 2. Application screenshots

| Dashboard | Patient health card (QR + SOS) |
|---|---|
|<img src="docs/screenshots/11-admin-dashboard.png" width="100%" alt="MediAlert admin dashboard"> | <img src="docs/screenshots/09-health-card.png" width="100%" alt="Patient health card"> |

| NEWS2 results | AI symptom assessment |
|---|---|
| <img src="docs/screenshots/04-results-news2.png" width="100%" alt="NEWS2 results"> | <img src="docs/screenshots/05-results-triage-conditions.png" width="100%" alt="AI symptom assessment"> |

More screens: [`docs/SCREENSHOTS.md`](docs/SCREENSHOTS.md)

## 3. Problem statement and solution
**Problem.** Early recognition of acute deterioration can be hampered by delayed care-seeking, low awareness of warning signs and scattered personal health records. Many "AI health" tools also hide how they reach a result.

**Solution.** MediAlert keeps everything safety-relevant **rule-based and testable**, and confines the LLM to a narrow, restricted role:

1. Implement **NEWS2** scoring using the published chart structure, document implementation deviations, and make no claims of RCP compliance or clinical validation.
2. Surface red-flag symptoms with precautionary rules that can only *raise* concern, never lower it.
3. Organise patient history, screening records, and emergency information in one place through a digital health card with QR access.
4. Use the LLM only to **rank and explain candidates** from a deterministic matcher, with its output validated before display.
5. State limitations openly instead of making opaque AI claims.

## 4. Key features
- **NEWS2 scoring** Rule-based scoring with age and pregnancy applicability checks. Missing vital readings are never treated as normal; incomplete assessments are clearly identified.
- **Warning signs**: 20 precautionary symptom keys raise a "seek care" concern; A low NEWS2 score never overrides these warnings.
- **Condition suggestions** from a fixed list of 38 diseases (deterministic matcher + LLM re-rank), with first-aid information.
- **PHQ-9 / GAD-7 screening** with a human follow-up prompt for PHQ-9 item 9.
- **Smart health card**: QR code, PDF export, SOS flow (WhatsApp → SMS; dev-mode only, no provider configured).
- **History, follow-ups and alerts**, plus an experimental deterioration trend.
- **Email OTP login**, PIN reset and email verification; Hindi UI toggle; installable PWA.
- **Admin console**: role-based access, patient management, audit trail, issues, feedback, notifications, emergency logs.

## 5. Architecture
```mermaid
flowchart LR
  UI["React 18 + Vite PWA<br/>patient UI · admin UI"] -->|REST + JWT| API["FastAPI backend"]
  API --> SAFE["Safety logic, no LLM<br/>news2 · triage_engine · clinical_rules"]
  API --> MATCH["symptom_matching<br/>38 diseases, deterministic"]
  MATCH --> LLM["Groq LLM<br/>rank + explain candidates only"]
  API --> DB[("Database<br/>SQLAlchemy")]
  API --> MAIL["Email: Resend / dev outbox"]
  API --> SOS["SOS: WhatsApp / SMS"]
```
The key design decision is the split: everything on the `SAFE` path runs with **no LLM call**, so it is reproducible and unit-tested.

## 6. Tech stack
| Layer | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, SQLAlchemy 2, Pydantic 2 |
| Frontend | React 18, JavaScript, HTML, CSS, Vite, Zustand, Recharts, jsPDF |
| Database | **PostgreSQL** (Neon) in the deployed app; **SQLite** for local development |
| Auth | JWT (HS256), bcrypt, TOTP (`pyotp`), HMAC-hashed email OTP |
| AI | Groq API, pre-trained `openai/gpt-oss-120b` (used via API, **not trained or fine-tuned here**) |
| Deployment | Vercel (frontend), Render (backend), Neon (PostgreSQL) |
| Tooling | Git, GitHub, pytest |

## 7. Database design
The application uses SQLAlchemy models to manage:
- Patients and administrators.
- Visits, alerts and follow-ups.
- Mental health screenings.
- Audit and activity logs.
- Issues, feedback and notifications.
- Emergency notification logs and OTP records.

The deployed application uses PostgreSQL, while SQLite is used for local development.

## 8. AI pipeline and evaluation

### What the "AI" actually is
MediAlert has **no trained machine-learning model**. The AI part is a **rule-first hybrid**:

| Step | Who does it | Deterministic? |
|---|---|---|
| NEWS2 score, warning signs, escalation text | Plain Python rules (`news2.py`, `clinical_rules.py`) | ✅ Yes, no LLM |
| Free-text normalisation (synonyms, substrings, body-part + pain-word pass) | `symptom_matching.py` | ✅ Yes |
| Candidate generation: score 38 diseases, keep ≥ 0.15, max 10 | `symptom_matching.py` | ✅ Yes |
| Ranking + explanation of **those candidates only** | Pre-trained LLM via Groq API (temperature 0.3) | ❌ No: final order can vary |
| Validation of the LLM output | Python checks | ✅ Yes |

**Why this design:** a symptom checker that lets a free-form LLM name diseases can hallucinate conditions. Here the matcher decides *which* conditions are even allowed, and the LLM can only choose among them.

```mermaid
flowchart TD
  A["Checkbox symptoms + optional free text"] --> B["Normalize free text<br/>synonyms and substrings"]
  B --> C["Score 38 diseases<br/>matched / listed symptoms, keep ≥ 0.15, max 10"]
  C -->|no candidates| N["Fixed no-match message"]
  C -->|candidates| D["Groq LLM: choose ONLY from candidates, JSON only"]
  D --> E["Parse JSON: retry once, repair trailing commas"]
  E --> F["Validate names · cap 5 · strip medicine text"]
  F -->|valid| OUT["Ranked conditions + first aid + summary"]
  F -->|none valid| N
  N --> G["Separate AI fallback box<br/>up to 3 items, labelled, no probabilities"]
  D -. failure .-> FB["Safe static response"]
```
 
**Guardrails:** closed candidate set, JSON parse with retry, a regex strips medicine/dose advice, and a no-match case never touches triage.
 
**Evaluation:** 24 hand-written cases on the **matcher only**: expected disease ranked first in **5/5** strong cases, empty result in **3/3** no-match cases. This is a **smoke test, not an accuracy measurement**; the full pipeline with the LLM has not been evaluated end to end. Details: [`docs/AI_PIPELINE.md`](docs/AI_PIPELINE.md)

## 9. Security and medical safety

### Medical safety
- **NEWS2** (RCP 2017, SpO₂ Scale 1 only, maximum 20). Missing inputs make the score *incomplete*. Not calculated under age 16 or when pregnancy is reported.
- **Warning signs** are precautionary, unvalidated rules and only ever *raise* a concern. A low or incomplete NEWS2 never overrides them.
- **Triage colours** (RED / YELLOW / GREEN) are off by default.The application includes an approval workflow, but no rules have undergone clinical review or approval in this prototype. BLACK is never assigned.
- **PHQ-9 / GAD-7** bands are screening results, **not diagnoses**; item wording is shortened, so they are not validated instruments as deployed.
- Deterioration trend and wellness score are experimental and not for triage.
- Evidence recorded in code: guideline-referenced **yes**, clinician-reviewed **no**, prospectively validated **no**.
- References: [`docs/REFERENCES.md`](docs/REFERENCES.md) · details: [`docs/CLINICAL_SAFETY.md`](docs/CLINICAL_SAFETY.md) · verified status: [`docs/VERIFICATION.md`](docs/VERIFICATION.md).

### Application security

- bcrypt password/PIN hashing, hashed OTP storage, generic OTP errors, per-account lockouts.
- Separate JWT secrets and token types for patients and admins; patients can only access their own record.
- Security headers on API responses, CORS allow-list, API docs disabled in production, start-up refuses weak JWT secrets.
- Admin audit trail and activity log.

For More: [`docs/SECURITY_AND_PRIVACY.md`](docs/SECURITY_AND_PRIVACY.md).

## 10. Testing results
```bash
cd backend && python3 -m pytest tests -q   # 127 passed
```
| Test file | Covers |
|---|---|
| `test_news2.py` | NEWS2 band edges, °F→°C boundaries, missing data, age gating, pregnancy, Scale 2 fallback |
| `test_triage_and_rules.py` | Triage precedence, disabled rule sets, approvals, hash-chained audit log |
| `test_trend_insights_alerts.py` | Deterioration trend, wellness indicator, alert generation |
| `test_migration.py` | Idempotent clinical-scoring migration |

Plus the 24-case matcher smoke test described in [AI pipeline and evaluation](#8-ai-pipeline-and-evaluation).

**Not covered by automated tests:** login / OTP / lockout flows, HTTP endpoints, the LLM pipeline and its validators, PHQ-9 / GAD-7 scoring, email / SOS, the frontend. Automated CI testing is not currently configured. Passing tests show the code implements the stated rules; they are **not clinical validation**. See [`docs/VERIFICATION.md`](docs/VERIFICATION.md).

## 11. Installation 

**Prerequisites:** Python 3.11+, Node.js 18+, npm, git. A Groq API key is optional; without it the AI parts return a safe static response.
```bash
cd backend && python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt && pip install pytest      # pytest only for tests
mkdir -p data                                              # default DB: sqlite:///./data/medialert.db
# PostgreSQL instead: export DATABASE_URL="postgresql://user:pass@host/dbname"
python3 migrate_admin_v1.py                       # creates tables + first Super Admin (interactive)
uvicorn app.main:app --reload --port 8000
# new terminal
cd frontend && npm install && npm run dev         # http://localhost:5173 (admin: /admin/login)
```
Copy `.env.example` to `.env` and set the secrets (never commit `.env`). Full environment variables and first-admin steps: [`docs/SETUP.md`](docs/SETUP.md).


**Project layout**
```text
├── backend/app/   routers/ · services/ (news2, triage_engine, clinical_rules, symptom_matching,
│                  prediction, mental_health, health_card, email_service, ...) · models/ · schemas/ · data/ · middleware/ · /db
├── backend/tests/ pytest suite (127 tests)
├── frontend/src/  pages/ (13 patient + 9 admin) · components/ · api/ · store/ · i18n/
└── docs/          AI_PIPELINE · CLINICAL_SAFETY · SECURITY_AND_PRIVACY · LIMITATIONS · VERIFICATION
                   · REFERENCES · API · SETUP · SCREENSHOTS
```

## 12. Limitations
This is an **educational prototype**.Not a clinically validated healthcare product. [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md):

**Clinical**
- No clinician has reviewed any rule, disease mapping or first-aid text.
- NEWS2 is designed for hospital charts; it is applied here to self-entered home vitals, which the RCP has not established.
- High-stakes conditions such as heart attack are not in the 38-disease list; urgency for them relies on the warning-sign rules.
- PHQ-9 / GAD-7 use shortened wording and an unvalidated Hindi version.

**AI**
- No trained model; the matcher is a simple recall score and ignores measured vitals.
- The match bar is an uncalibrated LLM number; LLM text can contradict the escalation banner, and nothing cross-checks them.
- The pipeline with the LLM has not been evaluated end to end; the 24-case test is a smoke test.

If you are unwell or in danger, call **112** (**102 / 108** for an ambulance) and see a qualified doctor.

## 13. Author and license
**Ayush Dwivedi** — B.Tech CSE , SRM Institute of Science and Technology, Delhi-NCR Campus.
GitHub: *https://github.com/Ayush-Dwivedi1408* · LinkedIn: *www.linkedin.com/in/ayush-dwivedi-ad211408*

MIT License, see [`LICENSE`](LICENSE). Third-party libraries, APIs and references keep their own licenses.
