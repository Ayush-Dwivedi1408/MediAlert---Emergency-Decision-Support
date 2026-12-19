# Scoring Audit Report (Phase 1-3 findings and how each was addressed)

| # | Finding in the original code | Risk | Resolution |
|---|---|---|---|
| 1 | `news2.py` did not set `red_score` for temperature <=35 C or SBP >=220; missing parameters were skipped silently (looked like 0) | Under-triage | Rewritten against RCP Chart 1; missing -> INCOMPLETE, never 0; tested at every band edge |
| 2 | Pulse and RR band loops had no `break` | Wrong scores | Replaced by explicit band functions (Decimal) |
| 3 | Four disagreeing rule sets (`severity.py`, `alerts.py`, SymptomsPage, pdfReport) | Inconsistent safety messaging | One register (`clinical_rules.py`); alerts and PDF derive from NEWS2/triage output; `severity.py` retired |
| 4 | Custom 0-100 `risk_score` with no source, fed to the AI summary prompt and charts | Unsupported clinical claim | Removed from pipeline, prompt, charts; legacy rows labelled |
| 5 | `triage_level` P1-P4 derived from the risk score | Unvalidated triage | Replaced by RED/YELLOW/GREEN only from approved rules; default "not classified" |
| 6 | `risk_engine = "claude-ai"` hard-coded | Misleading provenance | Now `news2-rcp-2017+triage-rules-v2` |
| 7 | Deterioration: 0 -> 60 read STABLE (percentage of zero); CRITICAL branch unreachable; implied "predicted next risk" | Missed deterioration; implied prediction | Rewritten on NEWS2, absolute change, no forecast, labelled experimental |
| 8 | Insights read `det["trend"]` but the key is `status` (trend always neutral); symptom "Resolved" even if it reappeared | Wrong user information | Fixed and tested |
| 9 | Follow-up trusted a client-computed risk (`calculateRisk` in HistoryPage) | Tamperable, unsupported | Server computes NEWS2; client value ignored |
| 10 | `HIGH_CONCERN_SYMPTOMS` contained keys that do not exist | Silent non-detection | Built from the register (19 keys verified) |
| 11 | HistoryPage hard-coded paracetamol 500 mg, ibuprofen 400 mg, aspirin 325 mg | Unsafe medication advice | Removed; replaced by general safety actions and "ask a doctor or pharmacist" |
| 12 | ResultsPage labelled NEWS2 "Validated" | False claim | Replaced by evidence-level statement |
| 13 | NEWS2 applied to all ages; pregnancy not mentioned | Misapplication | Age gating, limitations shown on every result |
| 14 | Vital "abnormal" flags used separate hard-coded thresholds (pulse <50/>120, SpO2 <90, etc.) in several pages | Unsourced thresholds | Flags now show only parameters scoring 3 on NEWS2 |
| 15 | Legacy red-flag text "especially in children" | Unsupported claim | Removed |

## Not changed / open
* Source documents disagree on Yellow/Green naming (MoHFW p.20 vs p.22).
* MoHFW adult RED criteria are not verified against the original document.
* Files not supplied cannot be changed: see `clinical_limitations.md` item 12.
* The App.jsx disclaimer wording differs from the wording in the original specification; it was left exactly as it is, as instructed.

## Verification
`cd backend && python -m pytest tests -q` -> 121 passed (NEWS2 boundaries, missing data, age gating, pregnancy limitation, Scale 2, triage precedence, approval and audit chain, deterioration, insights, alerts, migration).
Frontend files were parse-checked with esbuild; they have **not** been run in a browser or against the live API in this environment.
