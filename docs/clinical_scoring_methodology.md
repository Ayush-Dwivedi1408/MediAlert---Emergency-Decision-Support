# MediAlert Clinical Scoring Methodology (scoring version `clinical_v2`)

> MediAlert is a decision-support prototype. It does not diagnose. Nothing below has been clinician-reviewed or prospectively validated.

## 1. Evidence levels (kept strictly separate)
| Level | Meaning | Status |
|---|---|---|
| guideline_referenced | Rule is taken from a named published guideline, with page/section | NEWS2 scoring (RCP 2017); MoHFW adult RED criteria (rule set, **not** active) |
| software_tested | Automated tests pass for the implementation | Yes - see `backend/tests` (121 tests) |
| clinician_reviewed | A named qualified clinician reviewed and approved the rule | **None** |
| prospectively_validated | Evaluated prospectively on real patients | **None** |

Software tests show the code implements the stated rule. They are not clinical validation.

## 2. NEWS2 (`app/services/news2.py`)
* Reference: Royal College of Physicians, *National Early Warning Score (NEWS) 2*, December 2017; Chart 1 p.29 (scoring), Chart 2 p.30 (thresholds), Chart 4 p.40 (monitoring); RCP March 2020 guidance on incomplete NEWS2.
* Parameters: respiratory rate, SpO2 (Scale 1), supplemental oxygen (+2), systolic BP, pulse, consciousness (ACVPU / new confusion = 3), temperature. Maximum 20.
* Bands (Scale 1): RR <=8=3, 9-11=1, 12-20=0, 21-24=2, >=25=3. SpO2 <=91=3, 92-93=2, 94-95=1, >=96=0. SBP <=90=3, 91-100=2, 101-110=1, 111-219=0, >=220=3. Pulse <=40=3, 41-50=1, 51-90=0, 91-110=1, 111-130=2, >=131=3. Temperature (C) <=35.0=3, 35.1-36.0=1, 36.1-38.0=0, 38.1-39.0=1, >=39.1=2.
* Temperature is stored in Fahrenheit and converted exactly (Decimal) to Celsius, rounded half-up to 0.1 C. Boundary tests: 95.0F=35.0C, 96.8F=36.0C, 100.4F=38.0C, 102.2F=39.0C.
* Values that fall between two published bands (for example 94.5 for SpO2) take the **higher** neighbouring score. This is a conservative software rule, not an RCP rule.
* Aggregate category: >=7 HIGH; 5-6 MEDIUM; a single parameter scoring 3 = LOW_MEDIUM; otherwise LOW.
* **Missing data is never scored 0.** The result is `INCOMPLETE`, `missing_parameters` is listed, and the total is labelled a minimum. With no data at all the status is `NO_DATA`. Implausible values are rejected with a warning and treated as missing.
* **Scale 2 is disabled.** Per RCP Recs 25-28 it is for confirmed hypercapnic respiratory failure under a competent clinician only. There is no per-patient configuration; requests for Scale 2 fall back to Scale 1 with a warning.
* **Population:** adults >=16 only (RCP Recs 1-2). Age <16: NEWS2 is suppressed (`NOT_APPLICABLE`). Age 16-17: computed with a clinician-review warning. Age unknown: computed with a warning. Pregnancy is self-reported for female patients only (`yes` / `no` / `unsure`): `yes` suppresses NEWS2 (RCP Rec 2); `unsure` computes with a review flag; otherwise recorded as `not_collected`. Every result states that NEWS2 is not suitable for pregnancy assessment.
* NEWS2 is designed for the hospital setting; community use is not established by the RCP and this is stated in the output.

## 3. Triage (`app/services/triage_engine.py`)
* Categories RED / YELLOW / GREEN only. BLACK is never assigned.
* **No NEWS2-to-colour mapping exists** (no approved source); that rule set is `NOT_DEFINED`.
* A colour is assigned only by an **active, clinician-approved rule set**. By default none is active, so `triage_category = null` and the label is "Not classified - clinician review required".
* Rule sets (`clinical_rules.py`), all disabled by default:
  1. `mohfw_dh2023_adult_red_physiology` - adult RED physiology criteria (11 criteria; 6 can be evaluated from MediAlert data). Source marked *extracted, not verified against the original*.
  2. `mohfw_oiig2024_four_level_framework` - colour framework from the Office Order of 27-08-2024; no numeric criteria.
  3. `news2_to_triage_colour_mapping` - not defined.
* Activation needs an approval record with approver name, role, date and evidence reference. Every approve/revoke is written to an append-only SHA-256 hash-chained audit log (`clinical_rule_audit.jsonl`); tampering is detected by `verify_audit_chain`.
* `clinical_concern` (HIGH / ELEVATED / NONE_IDENTIFIED / INSUFFICIENT_INFORMATION) is separate from the colour. It is the highest of: legacy warning signs, NEWS2 category, active RED rule. **A low or incomplete NEWS2 never lowers it.**
* Legacy warning-sign rules (20 keys) are retained as precautionary, UNVALIDATED rules pending clinician review.

## 4. Removed: 0-100 `risk_score`
No replacement formula. Old rows keep their values, marked `scoring_version = legacy_v1`, and are shown as "Legacy (retired)". Old and new scores are never plotted together.

## 5. Experimental deterioration trend indicator (`deterioration.py`)
Compares only **complete** NEWS2 observations. Statuses: INSUFFICIENT_DATA, RISING, FALLING, UNCHANGED, FLUCTUATING. Zero-baseline safe; reports RCP threshold crossings and irregular intervals (heuristic: longest gap >3x shortest). No probabilities or forecasts; never the sole triage basis.

## 6. Insights wellness indicator
Kept, labelled "Experimental wellness indicator - not a clinical score". Formula: 100 - 5 x latest complete NEWS2, +/-8 for trend, up to +10 for symptom resolution, clamped 0-100. The weights are arbitrary and unvalidated. PHQ-9 / GAD-7 are screening tools only.

## 7. Follow-up
NEWS2 is computed on the server (client risk estimates are ignored). Follow-ups do not collect oxygen/ACVPU by default, so those NEWS2 values are often incomplete and are then not compared with the initial visit.

## 8. Data model
New nullable columns on `visits` (`news2_detail`, `triage_category`, `triage_result`, `clinician_review_required`, `scoring_version`) and `followups` (`news2_score`, `news2_detail`, `scoring_version`) via `migrate_clinical_scoring_v2.py` (idempotent, PRAGMA-checked, makes a backup, deletes nothing).
