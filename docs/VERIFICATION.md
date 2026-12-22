# Verification status

Revision: 2026-12-20. Two copies of the code were read: the local project folder and the GitHub/Render version (`MediAlert---Emergency-Decision-Support`). They differ only in the deployment changes noted in [LIMITATIONS](LIMITATIONS.md) and [SECURITY_AND_PRIVACY](SECURITY_AND_PRIVACY.md): API-key gate removed, PostgreSQL-compatible dashboard queries, `psycopg2-binary` and the missing packages added, default DB path made relative. The test files are identical. Secret files (`.env*`, databases, logs, outbox) were not opened. PostgreSQL support is evidenced by `db/session.py` and the removal of SQLite-only SQL; the live deployment was confirmed to load.

## Tests
`cd backend && python3 -m pytest tests -q` → **127 passed**.

| File | Covers |
|---|---|
| `test_news2.py` | NEWS2 band edges, °F→°C boundaries, missing data, age gating, pregnancy, Scale 2 fallback |
| `test_triage_and_rules.py` | Triage precedence, disabled rule sets, approvals and hash-chained audit log |
| `test_trend_insights_alerts.py` | Deterioration trend, wellness indicator, alert generation |
| `test_migration.py` | Idempotent `migrate_clinical_scoring_v2` |

**Not covered:** login/OTP/lockout flows, HTTP endpoints, the Groq pipeline and its validators, PHQ-9/GAD-7 scoring, email/SOS, the frontend. No CI. Passing tests show the code implements the stated rules; they are not clinical validation.

## Matcher evaluation
`backend/evaluate_structured_matching.py` runs 24 cases against the deterministic matcher only: 5 strong, 3 overlapping, 3 weak, 3 no-match, plus natural-language-variation groups.
- Strong cases: expected disease ranked first in 5 of 5 (Dengue, Pneumonia, UTI, Osteoarthritis, Paralysis (Brain Hemorrhage)).
- No-match cases: empty result in 3 of 3.
- Phrasing-variation groups: free text normalises consistently across rewordings.
- Weak/overlapping cases return 4–10 candidates and have no expected answer.

The cases were written by the same person who wrote the disease mappings, so this is a **smoke test, not an accuracy measurement**. The pipeline with the LLM has not been evaluated and no clinician-labelled data exists.
