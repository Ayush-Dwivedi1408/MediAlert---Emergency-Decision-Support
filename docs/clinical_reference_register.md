# Clinical Reference Register

Status keys: **VERIFIED** = read in the original document by the developer/assistant; **EXTRACTED** = obtained through a summary and not checked against the original.

| # | Source | Used for | Status | Notes |
|---|---|---|---|---|
| 1 | Royal College of Physicians. *National Early Warning Score (NEWS) 2: Standardising the assessment of acute-illness severity in the NHS.* London: RCP, December 2017 | NEWS2 bands (Chart 1 p.29), thresholds (Chart 2 p.30), monitoring (Chart 4 p.40); Recs 1-4, 25-28 | VERIFIED | Scale 2 disabled; not for <16 or pregnancy. Reproduced values only; RCP copyright acknowledged |
| 2 | RCP. *Implementation guidance on incomplete NEWS2*, March 2020 | Incomplete score handling (document as incomplete; score is a minimum) | VERIFIED | |
| 3 | NICE CG50 *Acutely ill adults in hospital: recognising and responding to deterioration* (2007) | Aggregate scoring principles (1.4), graded response (1.10) | VERIFIED | NICE defines no colour triage |
| 4 | MoHFW. *Operational Guidelines on Improving Patient Care Services across Hospitals* (committee chaired by Dr Pratima Murthy, NIMHANS). Office Order Z-28016/35/2024-PMSSY-IV-Part (1) (8288538), 27-08-2024 | Four-level colour framework, Section 3 Emergency Department, printed pp.19-22 | VERIFIED (user-supplied PDF) | **Inconsistency:** p.22 says Red=Immediate, Yellow=Urgent, Green=Non-Urgent; p.20 flowchart says Category 2 "Urgent/Green", Category 3 "Non-urgent/Yellow". Contains **no numeric vital-sign or symptom criteria** |
| 5 | MoHFW District Hospital emergency care guidelines, 2023, Annexure XV p.112 (NHSRC copy; exact title to be confirmed from the original) | Adult RED physiology criteria (pulse <50 / >120, SBP <90 / >220, RR <10 / >22, SpO2 <90, shock index >1, AVPU P/U) | **EXTRACTED - not verified against the original** | Implemented only as a disabled, unapproved rule set. Obtain the original page before any clinician approval |
| 6 | MoHFW Hospital Manual, April 2025, clause 1.14 | RED/YELLOW/GREEN/BLACK policy statement | VERIFIED (policy level only) | No numeric criteria |
| 7 | Legacy MediAlert RED_FLAG_SYMPTOMS / VITAL_THRESHOLDS | Warning-sign list (precautionary) | **No source** | Marked UNVALIDATED_PRECAUTIONARY; clinician review required. Legacy numeric vital thresholds were removed (replaced by NEWS2 bands) |
| 8 | PHQ-9 (Kroenke 2001), GAD-7 (Spitzer 2006) | Screening questionnaires | Not re-verified in this work | Screening only; not diagnostic |

Not found / not claimed: any validation of MediAlert's triage rules, any approved NEWS2-to-colour mapping, any clinician sign-off.
