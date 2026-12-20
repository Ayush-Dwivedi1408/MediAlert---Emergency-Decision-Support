# Clinical scoring and safety

Active scoring version: `clinical_v2`. New visits store `risk_score=None` and `triage_level=None` (`routers/visits.py`). Legacy P1–P4 labels still exist in old rows and in some admin screens (see [LIMITATIONS](LIMITATIONS.md)).

## NEWS2 (`services/news2.py`)
- Parameters: respiratory rate, SpO₂ (**Scale 1 only**; Scale 2 disabled), supplemental oxygen (+2), systolic BP, pulse, consciousness (ACVPU; new confusion = 3), temperature (°F input, exact decimal conversion to °C rounded to 0.1). Maximum 20.
- Aggregate: ≥ 7 high, 5–6 medium, any single parameter = 3 low-medium, otherwise low.
- **Missing data is never scored as 0.** The result is `INCOMPLETE` and the total is a *minimum*; with no data it is `NO_DATA`.
- Applicability: age < 16 not calculated; 16–17 review flag; pregnancy asked only for female patients (`visits.py`): *yes* → not calculated, *unsure* → calculated with caution flag.
- **Deviations from the RCP chart:** a non-integer value falling between printed chart values takes the **higher** neighbouring score (conservative software rule); Scale 2 is disabled; use outside hospital settings is not established by the RCP; pregnancy is self-reported.
- NEWS2 is not a wellness score or a triage colour (`used_to_assign_colour = False`). A low NEWS2 never means "safe".
- Sample check (screenshot `04-results-news2`): RR 11→1, SpO₂ 89→3, oxygen→2, SBP 120→0, pulse 102→1, 40 °C→2, consciousness missing → total ≥ 9. This matches the RCP bands for that one case; it is not a systematic proof.

## Warning signs (`services/clinical_rules.py`, `RED_FLAG_REGISTER`)
- 20 symptom keys covering 18 distinct concepts (e.g. `altered_sensorium`/`altered_consciousness` and `yellowish_skin`/`yellowing_of_eyes` are duplicates). Four keys are marked in code as not selectable in the current UI symptom list (`acute_liver_failure`, `swelling_of_stomach`, `low_spo2`, `severe_headache`).
- All are tagged `UNVALIDATED_PRECAUTIONARY - clinician review required`. They only raise a concern; they never assign a colour and never lower one.
- `high_fever` and `fast_heart_rate` are triggered by **ticked symptoms**, not by measured temperature or pulse (measured values go to NEWS2).
- Concern = maximum of warning signs, NEWS2 category and any active rule set.

## Triage colour
Three rule sets exist (`MOHFW_ADULT_RED_SET_ID`, `MOHFW_FRAMEWORK_SET_ID`, `NEWS2_COLOUR_MAPPING_SET_ID`), all `enabled_by_default: False`. A colour is assigned only by an **approved** rule set (approver, role, date and evidence reference required), recorded in a SHA-256 hash-chained JSONL file. BLACK is never assigned. Default output: "Not classified – clinician review required".
- `verify_audit_chain` exists and is unit-tested, but the application does not call it, so tampering is detectable only if someone runs it. The file lives on the same host with no external anchor.
- The MoHFW 2023 adult-RED criteria were extracted from an automated web-fetch summary and are not verified against the original document; the MoHFW 2024 reference has an unverified URL and an unresolved p.20/p.22 inconsistency.

## PHQ-9 / GAD-7 (`services/mental_health.py`)
| Tool | Range | Bands |
|---|---|---|
| PHQ-9 | 0–27 | 0–4 minimal · 5–9 mild · 10–14 moderate · 15–19 moderately severe · 20–27 severe |
| GAD-7 | 0–21 | 0–4 minimal · 5–9 mild · 10–14 moderate · 15–21 severe |

Item wording is shortened compared with the originals, the Hindi text is unvalidated, and the PHQ-9 functional-difficulty question is not collected, so these are **not validated instruments as deployed**. PHQ-9 item 9 > 0 sets a crisis flag, which is a prompt for human follow-up, not a suicide-risk assessment. Results are screening bands, not diagnoses. Static recommendations for higher bands include "consider medication evaluation", pending clinician review.

## Other
- No-medicine policy: prompt rule plus regex filter (partial coverage, see [AI_PIPELINE](AI_PIPELINE.md)).
- Deterioration trend and the Insights wellness score are experimental and must not be used for triage.
- Evidence levels recorded in code: `guideline_referenced` yes, `software_tested` for NEWS2/triage only, `clinician_reviewed` no, `prospectively_validated` no.
- Further methodology notes: `clinical_scoring_methodology.md`, `clinical_limitations.md`, `clinical_reference_register.md`, `scoring_audit_report.md` in this folder.
