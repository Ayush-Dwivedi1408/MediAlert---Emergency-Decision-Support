# Known limitations

Each item was checked against the code on 2026-12-20 (file references in brackets) unless marked *observed in UI*. These are **open** issues in the current app, not planned work.

## Safety-relevant
1. **Health card shows "None" for unrecorded data.** Allergies, conditions and medications default to `"None"` when empty (`HealthCardPage.jsx` `|| "None"`, `health_card.py` `.get(..., "None")`), shown green. This contradicts the "missing ≠ normal" rule used for NEWS2 and can give a first responder a false all-clear. The same default is baked into the QR payload.
2. **Health card drops the incomplete-score marker.** Results shows "≥ 9, incomplete"; the card shows "9/20" (*observed in UI*).
3. **The on-screen health card shows a screening band as if it were a diagnosis** ("Mild Depression" for PHQ-9 = 9; `health_card.py` `mental_health_status`). The QR payload excludes it.
4. **LLM text can contradict the escalation banner.** The "Educational Recommendation" box is the LLM's `health_literacy.simple_summary` (`ResultsPage.jsx`), and `when_to_hospital` and first-aid steps are LLM text too. Nothing compares them with NEWS2 or the warning banner. Example (*observed in UI*): "Seek emergency medical care now" next to "Watch your symptoms closely…", and "stay hydrated" first aid for SpO₂ 89 % on oxygen.
5. **The match label is an LLM number.** The High/Moderate/Low label and bar come from the LLM `probability`, which is not calibrated or validated (`prediction.py`: only `name` is validated).
6. **The matcher favours short disease lists and ignores vitals.** Recall-style score; four 4-symptom diseases reach 0.25 on one symptom; 27 of 132 selectable symptoms map to no disease; measured vitals reach the LLM only as a text string (see [AI_PIPELINE](AI_PIPELINE.md)). The admin disease chart is dominated by Pneumonia; the cause has **not** been investigated.
7. **Medicine filter is partial.** It covers first-aid steps, `simple_summary` and `when_to_hospital`, not `what_to_avoid`, `drug_interactions`, `allergy_warnings`, descriptions or `why_predicted`.

## Misleading wording or stale UI
8. **Admin KPIs are legacy-only.** "Critical patients", "Total emergency cases" and "Risk distribution" count `Visit.triage_level == "P1"` etc. (`admin_dashboard.py`, `predict.py`), but new visits always store `triage_level=None` (`visits.py`). These numbers cannot change for new assessments.
9. **Admin patient list says "Latest Diagnosis"** and uses P1–P3 colours (`AdminPatientsPage.jsx`); the content is the matcher's *possible conditions* (`admin_patients.py`), not diagnoses.
10. **"validated clinical screening tools"** (`MentalHealthPage.jsx`) is inaccurate: item wording is shortened and Hindi is unvalidated.
11. **Footer "PHQ-9 © Pfizer Inc. GAD-7 © Pfizer Inc."** (`MentalHealthPage.jsx`): the APA instrument page lists the PHQ-9 as public domain, so check the attribution wording against official terms.
12. **Health-card text claims the QR gives "full history".** The QR is a fixed JSON payload (`generate_qr_payload`): id, name, age, gender, blood group, allergies, conditions, medications, mobile, date of birth, emergency contact.
13. **SOS has never delivered a message.** Every logged attempt is `Failed`/`DEV` (no provider configured) while the card says it "sends" alerts.
14. **Dead MFA button.** The admin banner offers "Enable Now", the frontend calls `/admin/mfa/setup|enable|disable` (`client.js`), but only `/admin/mfa/verify-login` exists (`admin_auth.py`).
15. The Results screen mentions 102 / 108 only; this project's docs lead with 112.

## Engineering and security
16. **No SOS cooldown/de-duplication** in `send_sos_alert` (`patients.py`): three presses within 9 seconds produced three WhatsApp + SMS attempts each (`admin emergency logs`). With a real provider this repeatedly messages the emergency contact.
17. **`lookup-id` is unthrottled** and accepts prefix/suffix mobile matches (`patients.py`).
18. **`requirements.txt` lists unused packages** (`scikit-learn`, `xgboost`, `pandas`, `joblib`), which slow installs and builds, and pins `python-jose==3.3.0`, which has published advisories fixed in 3.4.0 (check and upgrade).
19. **Docker does not work as shipped:** `docker-compose.yml` builds `./frontend` but there is no frontend Dockerfile; it passes `ANTHROPIC_API_KEY` although the code reads `GROQ_API_KEY`; its health check uses `curl`, absent from `python:3.11-slim`.
20. **Dead code:** `auth.py` still defines `verify_api_key` and a `dev-secret` default although no router uses it any more.
21. **API-key prefix is logged** at start-up (`prediction.py`, first 12 characters of `GROQ_API_KEY`).
22. **TOTP secrets and tokens are stored unprotected:** `admins.mfa_secret` is plain text; the patient token is in `sessionStorage` and the admin token in `localStorage` (`client.js`).
23. **Audit chain is never verified at runtime**: `verify_audit_chain` is tested but not called by the app.
24. **The published repo's `docs/screenshots/13-admin-patients.png` shows email addresses unblurred** (including a verified personal one). Replace it with the blurred version in this bundle; the old image stays in git history. The local project folder also contained secret files, database backups and OTP logs (see [SECURITY_AND_PRIVACY](SECURITY_AND_PRIVACY.md)); the GitHub repo itself has a `LICENSE` and `.gitignore`.
25. **Privacy:** health data has no application-level encryption (SQLite locally, PostgreSQL in the deployed build); patient data goes to a third-party LLM; free text is placed raw in the main ranking prompt; no parental-consent flow for minors; no DPDP review.

## Clinical scope
- NEWS2 is designed for hospital observation charts. It is used here on self-entered home vitals, which the RCP has not established.
- No rule, mapping or first-aid text has been reviewed by a clinician; only some disease mappings were cross-checked against sources, and TB, dengue, malaria, typhoid and "Paralysis (Brain Hemorrhage)" are still pending.
- High-stakes conditions such as heart attack are not in the 38-disease list; urgency for them relies on warning-sign rules.
