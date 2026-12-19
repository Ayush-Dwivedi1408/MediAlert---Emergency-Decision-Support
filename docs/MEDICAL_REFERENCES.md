# MediAlert — Medical References & Verification Register

> **Scope of this document.** MediAlert is an educational, AI-assisted clinical decision-support *prototype*. It is **not** a medical device, has **not** been clinically validated, and **no clinician has reviewed or approved** its rules. **This documentation does not constitute clinical validation or clinician approval of any feature, rule, score, content item or reference.** It records *which documents are connected to which feature, how strong that connection is, and what kind of evidence exists for each claim*.

---

## 1. Document-level verification summary

| Question | Honest answer |
|---|---|
| Has any qualified clinician reviewed MediAlert? | **No.** `clinician_reviewed = false`. Clinical review is still required for every clinical rule, score band, warning sign, first-aid instruction and recommendation text. |
| Is any reference fully verified (document read in full **and** content cross-checked)? | **No.** No reference in this register reaches that standard. |
| Which references are directly implemented in code? | **As recorded by the previous code-reading audit (not re-inspected in this revision):** NEWS2 (A1, A2), PHQ-9 scoring (B1), GAD-7 scoring (B2). Even these carry documented simplifications (see each entry). |
| Was the application code independently re-inspected for this register revision? | **No.** The project directory was not available to the editor of either this or the preceding revision. Every file path, function name, flag, test and rule-set state in this document is **carried from the previous register** and is **not confirmed by current code inspection**. |
| Which references are design guidance only? | A3, A5, B3. A4 supplies terminology / design guidance; a rule set derived from it exists in code (per the previous audit) but is disabled. |
| Which are implemented but switched off? | A6 (MoHFW adult RED physiology rule set) and the A4 colour framework rule set. |
| Which verification claims are *user-reported* rather than independently documented? | Chart-only review of A1; partial verification of A2–A7; partial cross-checking of A8 and A12; owner-confirmed scoring checks for B1 and B2; guideline/chart-only review of C1 and selected-sections review of C2; first-aid topic checks (§5.2); emergency numbers and helplines (D1–D4). See §2 for how these are labelled. |
| Are verification dates recorded? | **No.** No "last checked" date is recorded for any link, number or source. Dates must be added by the maintainer (see D5). |
| Are official source URLs recorded for the emergency numbers and helplines (D1–D4)? | **Not in this register.** Publication URLs/DOIs exist for A1–A3, A5, B1–B3, C1–C2 only. The owner reports URLs are recorded elsewhere; they were not available to this revision. See the URL-availability table under D5. |
| Is anything stated here that could not be verified? | Yes — see the "Claims that could not be verified" list in §9. |

### 1.1 How this revision was produced (limits of this audit)

- The **MediAlert project directory was not available** to the editor of this revision. Only the previous `MEDICAL_REFERENCES.md` and the project owner's written verification answers were available.
- Statements about **what the code does** (e.g. "`news2.py` implements …", "rule set is disabled by default") are **carried over from the previous version of this register**, which was produced by reading the code. They were **not re-inspected** in this revision. Re-confirm against the repository before external use.
- **Links** marked "checked" were checked in the *previous* audit. They were **not re-opened** in this revision and **no check date was recorded**. A page that loads does not mean its content was verified.
- **Owner-reported** verification is recorded as reported. It is **not** counted as independent evidence.
- **Meaning of "IMPLEMENTED" in this document:** "recorded as implemented by the previous code-reading audit". It is **not** a statement that the code was inspected in this revision. The same applies to "LINK CHECKED (previous audit)" and to the previous reviewer's NEWS2 band cross-check: those claims could not be seen or re-performed here and are reproduced as recorded.
- **Re-inspection required:** before any external use, re-confirm each code-level statement (paths, functions, flags, rule-set states, tests, the DOI/source strings in `emergencyKnowledgeData.js`, hard-coded numbers) against the repository.

---

## 2. Evidence categories and how they are used

| # | Category | Meaning |
|---|---|---|
| 1 | **SOURCE IDENTIFIED** | The source name is known. |
| 2 | **LINK CHECKED** | A URL/DOI was opened or checked (page loading ≠ content verified). |
| 3 | **DOCUMENT REVIEWED** | The document was actually read (state how much). |
| 4 | **CONTENT CROSS-CHECKED** | Specific instructions, bands or mappings were compared against the source. |
| 5 | **IMPLEMENTED** | The information is used in application code (in this register: as recorded by the previous audit; not re-inspected in this revision). |
| 6 | **CLINICALLY REVIEWED** | Qualified clinical review is documented. **Not met by any item in this register.** |
| 7 | **PENDING** | Evidence or documentation is incomplete. |

These categories are **not equivalent**: e.g. IMPLEMENTED does not imply CONTENT CROSS-CHECKED, and LINK CHECKED does not imply DOCUMENT REVIEWED.

**Source-of-evidence labels**

| Label | Meaning |
|---|---|
| **INDEPENDENTLY DOCUMENTED** | The evidence is recorded in this repository or was checked by the auditor and can be re-checked. |
| **USER-REPORTED VERIFICATION** | The project owner reports having checked it, but exact source details, pages or dates are not documented here. Not independent verification. |
| **USER-REPORTED OFFICIAL-SOURCE VERIFICATION** | As above, for numbers/helplines the owner says were checked against an official website. Source URL/date not recorded in this register. |
| **DOCUMENTATION PENDING** | The check may have happened, but the paper trail does not exist yet. |

**Connection levels (from the previous register, retained)**

| Level | Meaning | May be called a "project reference"? |
|---|---|---|
| **1 – Implemented** | Code reproduces scoring bands, rules or content from this source (as recorded by reading code in the previous audit; not re-inspected in this revision). | Yes |
| **2 – Consulted / cited in code** | Named in code comments, UI text or metadata, but rules are not reproduced or the section cannot be traced. | Yes, as "cited" (not "implemented") |
| **3 – Discussed, not verified as used** | Named in project documents; no code path depends on it. | **No** |
| **4 – Recommended, not incorporated** | Suggested for future work. | **No** |

---

## 3. A — Physical health & clinical assessment (A1–A12)

*Code-level statements in this section (paths, functions, flags, tests, rule-set states) are as recorded by the previous audit and were **not re-inspected** in this revision.*

### 3.1 A1–A2 — NEWS2 (Level 1 — Implemented, per previous audit)

| Field | A1 | A2 |
|---|---|---|
| **Reference ID** | A1 | A2 |
| **Source** | *National Early Warning Score (NEWS) 2: Standardising the assessment of acute-illness severity in the NHS* (updated report of a working party) — Royal College of Physicians (RCP), London, December 2017, ISBN 978-1-86016-682-2 | *NEWS2: Additional implementation guidance* — RCP, March 2020 |
| **Purpose** | Early-warning score for acute-illness severity in adults; response bands. | Handling of incomplete NEWS2 observations. |
| **Application usage** | `backend/app/services/news2.py` → `POST /visits/`; feeds alerts, triage context, deterioration trend, wellness indicator, PDF report. Six scored parameters + supplemental O₂, SpO₂ Scale 1, ACVPU/new confusion; aggregate bands 0–4 / single-3 / 5–6 / ≥7. Band edges covered by unit tests (`tests/test_news2.py`). *(code facts carried from previous audit)* | `news2.py` — `INCOMPLETE` / `score_is_minimum` handling ("an incomplete score is documented as incomplete and is a minimum"); Scale 2 kept disabled. *(carried from previous audit)* |
| **Evidence categories** | SOURCE IDENTIFIED · LINK CHECKED (previous audit) · **DOCUMENT REVIEWED — charts only (user-reported)** · IMPLEMENTED (per previous audit) · PENDING (full-document check) | SOURCE IDENTIFIED · LINK CHECKED (previous audit) · IMPLEMENTED (per previous audit) · **USER-REPORTED: PARTIALLY VERIFIED** · PENDING |
| **Verification status** | **CHART-ONLY REVIEW (USER-REPORTED) — not a full-document verification.** Only the NEWS2 **charts** were reviewed by the project owner. The complete report was **not** checked line by line. (This is a different, weaker status than the "partially verified" status given to A2–A7.) A reviewer in the previous audit also compared band values in `news2.py` with Chart 1 "as generally reproduced"; that cross-check could not be seen or re-performed here, is not documented page-by-page, and is **not counted as verification**. | **PARTIALLY VERIFIED (USER-REPORTED).** Not upgraded. Not the same as, and not stronger than, A1's chart-only review. |
| **Limitations** | **Complete RCP compliance is NOT claimed.** Page numbers as recorded in code/previous register (Chart 1 p.29, Chart 2 p.30, Chart 4 p.40, Recs 1–4, 25–28) are **unverified** — not re-checked against the PDF and not confirmed by the owner's chart review. Documented departures from RCP NEWS2: SpO₂ **Scale 2 disabled** (always Scale 1); pregnancy self-reported only; values falling *between* two printed chart values use the **higher** score (a conservative software rule, not part of the RCP chart); community/self-entered use is outside what the RCP validated. Not clinically reviewed. | Section/page for the incomplete-score guidance is **not recorded**. Not clinically reviewed. |
| **URL** | [Full report (PDF)](https://www.rcp.ac.uk/media/a4ibkkbf/news2-final-report_0_0.pdf) · [RCP NEWS2 page](https://www.rcp.ac.uk/resources/national-early-warning-score-news-2/) | [PDF](https://www.rcp.ac.uk/media/umzn4ntq/news2_additional-guidance-002-_0.pdf) · [RCP page](https://rcp.ac.uk/resources/news2-additional-implementation-guidance) |
| **Last checked** | Not recorded | Not recorded |

**Implementation note (A1).** NEWS2 gives a *response level*, not a triage colour; the code sets `news2_contribution.used_to_assign_colour = False`. The old 0–100 `risk_score` and P1–P4 labels are retired for new visits. *(carried from previous audit; re-confirm in code.)* An independent check of the band tables against the PDF is still recommended before any external claim of "exact" conformity.

### 3.2 A3–A7 — Consulted / cited (Level 2)

The project owner marked **A2 to A7** as **PARTIALLY VERIFIED**. That status is preserved below and **not upgraded**. (A1 is distinct: chart-only review, §3.1.) It is **USER-REPORTED**; no verification record (pages, dates, what was compared) is stored in this repository.

| Field | A3 | A4 |
|---|---|---|
| **Source** | *Acutely ill adults in hospital: recognising and responding to deterioration* (NICE guideline **CG50**) — NICE, published 25 July 2007 | *Operational Guidelines on Improving Patient Care Services across Hospitals* (Office Order Z-28016/35/2024-PMSSY-IV, dated 27-08-2024) — MoHFW, Government of India, 2024 |
| **Purpose** | Design guidance: "NEWS2 supports, not replaces, clinical judgement"; "NEWS2 gives a response level, not a triage colour". | Design guidance / terminology: RED / YELLOW / GREEN / BLACK naming. |
| **Application usage** | Cited in `news2.py` docstring and `triage_engine.py` `SOURCE_REFERENCES` (Recs 1.4, 1.8, 1.10, 1.11). **No NICE rule is coded.** | `triage_engine.py` (colour labels); `clinical_rules.py` rule set `mohfw_oiig2024_four_level_framework`, **disabled by default**, so it **never assigns a colour** *(per previous audit; not re-inspected)*. |
| **Evidence categories** | SOURCE IDENTIFIED · LINK CHECKED (previous audit) · **USER-REPORTED: PARTIALLY VERIFIED** · PENDING | SOURCE IDENTIFIED · **USER-REPORTED: PARTIALLY VERIFIED** · PENDING (official URL; original-PDF verification) |
| **Verification status** | PARTIALLY VERIFIED (USER-REPORTED) | PARTIALLY VERIFIED (USER-REPORTED) |
| **Limitations** | Citation of guideline sections not independently re-checked. Design-level use only. | Section 3 *Emergency Department*, pp.19–22 is recorded in `docs/clinical_reference_register.md` as "verified against a user-supplied PDF", which has **not been seen** by this audit. The document contains **no numeric criteria**. An **unresolved internal inconsistency** (p.20 flowchart vs p.22 text on Yellow/Green) is recorded and **remains unresolved** — nothing in this revision resolves it. The owner's "partially verified" status does not upgrade A4 to verified. **Official URL not verified.** The original PDF is **not archived** in the repository (see A11). |
| **URL** | [nice.org.uk/guidance/cg50](https://www.nice.org.uk/guidance/cg50) (checked in previous audit) | ⚠️ Not verified — do not publish a link |
| **Last checked** | Not recorded | Not recorded |

| Field | A5 | A6 |
|---|---|---|
| **Source** | *Hospital Manual* — Directorate General of Health Services (DGHS), MoHFW, April 2025 | *Operational and Technical Guidelines on Emergency Care Services at District Hospital* (**exact title unconfirmed**) — MoHFW, Government of India, 2023 |
| **Purpose** | Policy-level citation only. | Adult "RED physiology" criteria (Annexure XV, p.112). |
| **Application usage** | Cited as Clause 1.14 in `triage_engine.py` `SOURCE_REFERENCES`. **No numeric criteria taken from it.** | `clinical_rules.py` rule set `mohfw_dh2023_adult_red_physiology`; `triage_engine.evaluate_mohfw_adult_red`. **Implemented but switched off**: needs a recorded clinician approval + audit entry before it can assign RED. |
| **Evidence categories** | SOURCE IDENTIFIED · LINK CHECKED (document exists; previous audit) · **USER-REPORTED: PARTIALLY VERIFIED** · PENDING (clause wording) | SOURCE IDENTIFIED (title unconfirmed) · IMPLEMENTED (inactive; per previous audit, not re-inspected) · **USER-REPORTED: PARTIALLY VERIFIED** · PENDING (original-document check) |
| **Verification status** | PARTIALLY VERIFIED (USER-REPORTED) | PARTIALLY VERIFIED (USER-REPORTED) — **but** the code and register state the criteria were "extracted via automated web-fetch summary, **not verified against the original**". The two statements are kept side by side; neither is upgraded. The owner's partial status does **not** resolve the original-document limitation. |
| **Limitations** | Wording of Clause 1.14 was not seen by the previous audit. | Criteria (pulse <50/>120, SBP <90/>220, RR <10/>22, SpO₂ <90, shock index >1, AVPU P/U) are **unverified against the original** (recorded as extracted by an automated web-fetch summary). The source (title, Annexure XV, p.112) and the criteria are **not** verified. Exact title and URL not verified. **Must not be described as an active MediAlert feature or as verified.** |
| **URL** | [PDF (mirror on mohfw.gov.in)](https://vmmc-sjh.mohfw.gov.in/sites/default/files/Hospital%20Manual%2C%20April%202025%2C%20DGHS%2C%20MoHFW%20-%2001.04.2025.pdf) (document exists per previous audit) | ⚠️ Not verified — do not publish a link |
| **Last checked** | Not recorded | Not recorded |

| Field | A7 |
|---|---|
| **Reference ID / Item** | A7 — the 20 warning-sign keys in `RED_FLAG_REGISTER` (`clinical_rules.py`): the 17 legacy rules (`chest_pain`, `slurred_speech`, `stiff_neck`, `high_fever`, …) plus `altered_consciousness`, `low_spo2`, `severe_headache` |
| **Source** | **No single source identified.** Marked `UNVALIDATED_PRECAUTIONARY – clinician review required` in code. |
| **Purpose** | Raise a *warning / clinical concern* only. |
| **Application usage** | Never assigns a triage colour and never lowers a concern. No triage category or clinical severity is assigned from this list. |
| **Verification status** | PARTIALLY VERIFIED (USER-REPORTED). This status **does not mean every entry has an independently verified source** — the register records the list as unsourced. Not upgraded. |
| **Limitations** | **Qualified clinical review is required** for the whole list. Do not cite any publication for individual entries unless a source is documented per entry. |
| **URL** | None |
| **Last checked** | Not recorded |

### 3.3 A8–A10 — Discussed / dataset / ethics reference (Level 3)

| Field | A8 — Disease–symptom mappings | A9 — ICMR AI-ethics reference | A10 — Disease-prediction dataset |
|---|---|---|---|
| **Source** | WHO, ICMR Standard Treatment Workflows, NICE, GINA, India NTEP / NVBDCP, etc. — named as the general "source" families for the 38 disease–symptom associations | "ICMR AI-ethics guidance (*Trustworthiness*)" — mentioned in a comment above `_check_numeric_consistency()` in `prediction.py` | "Disease Prediction Using Machine Learning" symptom–disease dataset (as named in `backend/docs/disease_evidence_mapping.md`) |
| **Purpose** | Background for the 38 hard-coded disease–symptom associations. | Design rationale for a numeric-consistency check. | Provenance of the symptom vocabulary. |
| **Application usage** | **Not read by any code.** Disease candidates come from a deterministic symptom-overlap matcher over 38 hard-coded diseases; the LLM only re-ranks/explains them. *(carried from previous audit)* | A code comment only. | Vocabulary provenance only. |
| **Evidence categories** | SOURCE IDENTIFIED (families only) · **CONTENT CROSS-CHECKED — partially, against general medical sources (USER-REPORTED)** · PENDING | **PENDING — incomplete reference.** The owner read *a* document; title and year not yet confirmed. | SOURCE IDENTIFIED (dataset name only) · PENDING |
| **Verification status** | **PARTIAL cross-checking only.** Some mappings checked, some pending. General medical sources were used — **not the original guidelines for every mapping.** | **INCOMPLETE REFERENCE.** | **Origin/owner and licence NOT confirmed.** |
| **Limitations** | **It is NOT claimed that all 38 mappings were verified, nor that original guidelines were checked for each.** Partial cross-checking against general sources ≠ complete source-level validation. `backend/docs/disease_evidence_mapping.md` / `MediAlert_Evaluation_Report.md` state "NOT VERIFIED this session" per row and that no links/page numbers were stored; `data/disease_symptoms.py` calls the lists "standard textbook symptom–disease association, NOT independently verified". *Which* mappings were checked is **not recorded**. | **Title and publication year have not been confirmed and are deliberately not stated here.** Identify the exact document before citing. | Do **not** claim a verified dataset origin or licence. Record owner, URL and licence before any claim. |
| **URL** | None recorded | None recorded | None recorded |
| **Last checked** | Not recorded | Not recorded | Not recorded |

### 3.4 A11–A12 — Gaps / recommendations (Level 4 unless stated)

| Field | A11 — Original MoHFW documents | A12 — Priority disease mappings |
|---|---|---|
| **Source** | Original MoHFW 2023 District Hospital emergency-care PDF (Annexure XV) and 2024 Operational Guidelines PDF | Five priority mappings flagged by the project: TB, dengue, malaria, typhoid, stroke-overlap "Paralysis (Brain Hemorrhage)" |
| **Purpose** | Required before any clinician could approve the adult RED rule set (A6). | Project's own recommended next step. |
| **Application usage** | None. | None directly (see A8). |
| **Verification status** | **NOT DONE.** Only **online links/references** were used. **The original MoHFW PDFs are not archived in the project repository** and must not be described as included. | **PENDING.** General medical sources were used for cross-checking; the five mappings have **not all** been checked against original guidelines. No original-guideline validation is claimed. |
| **Limitations** | Page-level traceability for A4/A6 depends on this. | Which of the five were cross-checked, and against what, is **not recorded**. |
| **URL** | n/a | n/a |
| **Last checked** | Not recorded | Not recorded |

---

## 4. B — Mental-health assessment (B1–B3)

*Code-level statements in this section are as recorded by the previous audit and were **not re-inspected** in this revision.*

### 4.1 B1 and B2 — PHQ-9 and GAD-7 (Level 1 — Implemented per previous audit; scoring structure only)

| Field | B1 — PHQ-9 | B2 — GAD-7 |
|---|---|---|
| **Source** | *The PHQ-9: Validity of a Brief Depression Severity Measure*. J Gen Intern Med 2001;16(9):606–613. Kroenke K, Spitzer RL, Williams JBW | *A Brief Measure for Assessing Generalized Anxiety Disorder: The GAD-7*. Arch Intern Med 2006;166(10):1092–1097. Spitzer RL, Kroenke K, Williams JBW, Löwe B |
| **Purpose** | Depression **severity screening** (frequency over two weeks of nine DSM-IV symptom criteria; items scored 0–3; total 0–27). | **Screening** for probable generalized anxiety disorder and symptom severity (seven items, 0–3; total 0–21). Does not diagnose other anxiety disorders. |
| **Application usage** | `services/mental_health.py` `score_phq9()`; `POST /symptoms/mental-health/screen`; `MentalHealthPage.jsx`. | `services/mental_health.py` `score_gad7()`. |
| **Evidence categories** | SOURCE IDENTIFIED · LINK CHECKED (previous audit) · IMPLEMENTED (per previous audit) · **scoring verified (USER-REPORTED)** · PENDING (wording, translation) | SOURCE IDENTIFIED · LINK CHECKED (previous audit) · IMPLEMENTED (per previous audit) · **scoring verified (USER-REPORTED)** · PENDING (wording, translation) |
| **URL** | DOI [10.1046/j.1525-1497.2001.016009606.x](https://doi.org/10.1046/j.1525-1497.2001.016009606.x) · [PMC1495268](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC1495268/) · PMID 11556941 | DOI [10.1001/archinte.166.10.1092](https://doi.org/10.1001/archinte.166.10.1092) · PMID 16717171 |
| **Last checked** | Not recorded | Not recorded |

**Verification dimensions — kept separate (they are not equivalent).**

| Dimension | B1 — PHQ-9 | B2 — GAD-7 |
|---|---|---|
| **Scoring** (item values, totals, bands) | Verified — **USER-REPORTED** by the project owner; implementation read in the previous audit. | Verified — **USER-REPORTED** by the project owner; implementation read in the previous audit. |
| **Original wording conformity** | **Not conformant.** Question wording differs from the original questionnaire (previous audit: items 6, 8, 9 in particular shortened/paraphrased). | **⚠️ DISCREPANCY — see below.** The owner confirms the question wording **differs** from the original. Exact conformity is **not claimed**; which items differ, and how, is **not documented** and requires an actual item-by-item comparison against the original questionnaire. |
| **Translation validation** | **None.** Hindi item text is MediAlert's own translation, not validated. | **None.** Same. |
| **Clinical validation** | **None.** | **None.** |
| **Functional-difficulty question** | **Not collected.** | **Not collected.** |

> **⚠️ Discrepancy flagged (B2).** The previous version of this register stated that "the seven GAD-7 items and the four response options match the published English wording." The project owner's latest confirmation is that the GAD-7 question wording **is different** from the original questionnaire. **The stronger earlier claim is withdrawn.** GAD-7 wording conformity is now **PENDING** an actual comparison against the original questionnaire. Until then, MediAlert must not claim an exact or validated reproduction of GAD-7. Response-option conformity has also not been re-confirmed.

**Scoring implemented in MediAlert (`mental_health.py`; carried from previous audit).**

| Instrument | Total | Label in code |
|---|---|---|
| PHQ-9 | 0–4 / 5–9 / 10–14 / 15–19 / 20–27 | None-Minimal / Mild / Moderate / Moderately Severe / Severe |
| GAD-7 | 0–4 / 5–9 / 10–14 / 15–21 | Minimal / Mild / Moderate / Severe |

Additional behaviour: PHQ-9 item 9 > 0 sets `crisis_flag`; `sos_recommended` is true for a crisis flag or PHQ-9 ≥ 15, or GAD-7 ≥ 15. Results are stored in `mental_health_screenings`, included in the AI health summary, and a *status only* (never raw answers) is shown on the health card (and excluded from the QR payload).

**Limitations (must accompany any description of this feature).**
- Scores are **screening results, not diagnoses**. A diagnosis needs a clinical interview by a qualified professional; a high score means "worth discussing with a professional", a low score does not exclude illness.
- **PHQ-9 and GAD-7 wording is not the original questionnaire wording.** MediAlert implements the *scoring structure* of the published tools, not a verbatim, formally validated reproduction. Paraphrased or shortened questions must not be presented as exact validated PHQ-9/GAD-7 wording.
- A positive PHQ-9 item 9 is a *prompt for human follow-up*, **not a suicide-risk assessment**.
- The functional-difficulty question (PHQ-9 "item 10" / GAD-7 follow-up) is **not collected**.
- Both tools are self-report and were validated in specific (primarily US primary-care) populations; performance elsewhere is not established by MediAlert.
- Some severity-band recommendation strings mention "medication evaluation / consider medication". These are generic referral prompts, not prescriptions, but sit awkwardly beside the physical-health "no medicines" policy and **need clinician review**.
- The UI copyright notice ("PHQ-9 © Pfizer Inc. / GAD-7 © Pfizer Inc.") is repeated from the app; confirm current permission wording on the instruments' official distribution page before redistribution.
- Helpline numbers shown in the UI: see **D4** (user-reported verification only).

### 4.2 B3 — WHO mhGAP (DESIGN GUIDANCE ONLY)

| Field | Description |
|---|---|
| **Reference ID** | B3 |
| **Source** | *Mental Health Gap Action Programme (mhGAP) guideline for mental, neurological and substance use disorders*, third edition (184 pp; ISBN 9789240084278) — World Health Organization, 20 Nov 2023 |
| **Purpose** | Clinical anchor for the depression, anxiety and self-harm/suicide pathways (contains modules on anxiety and on self-harm and suicide). |
| **Application usage** | **DESIGN GUIDANCE ONLY.** Not implemented as specific recommendations in application code or UI; the previous audit found nothing in code/UI that cites it. **It is not a directly implemented clinical protocol.** |
| **Evidence categories** | SOURCE IDENTIFIED · LINK CHECKED (previous audit) · PENDING (no recommendation-level mapping) |
| **Verification status** | Design guidance (owner-stated). No mhGAP recommendation has been mapped to a MediAlert behaviour. |
| **Limitations** | Section/recommendation numbers **not identified**. Do not say MediAlert "follows" or "implements" mhGAP. |
| **URL** | [who.int/publications/i/item/9789240084278](https://who.int/publications/i/item/9789240084278) |
| **Last checked** | Not recorded |

---

## 5. C — Emergency aid & first aid (C1–C5)

The first-aid content is a **static, hard-coded educational knowledge base** (`frontend/src/data/emergencyKnowledgeData.js`, 14 topics: CPR, heart attack, stroke, snake bite, burns, fractures, electric shock, poisoning, choking, drowning, heat stroke, bleeding control, seizure first aid, dressing method), rendered by `EmergencyGuidePage.jsx` / `EmergencyGuideDetailPage.jsx`. It is **not** a clinical protocol engine. Separately, the AI disease-prediction step returns short per-condition "first aid" text filtered by a regex "no-medicine" safety net in `prediction.py` (AI output; **no reference**, informational only). The SOS button sends a server-side WhatsApp-Business/SMS alert (currently dev-mode, see README). *(carried from previous audit)*

*Code-level statements in this section (including what the `source` strings and DOI in `emergencyKnowledgeData.js` contain) are as recorded by the previous audit and were **not re-inspected** in this revision.*

### 5.1 C1 and C2 — Cited primary sources

| Field | C1 — AHA 2025 Adult BLS | C2 — WHO/ICRC Basic Emergency Care |
|---|---|---|
| **Source** | *Part 7: Adult Basic Life Support: 2025 American Heart Association Guidelines for Cardiopulmonary Resuscitation and Emergency Cardiovascular Care*. Circulation 2025;152(16_suppl_2):S448–S478. AHA, Oct 2025 | *Basic Emergency Care: Approach to the acutely ill and injured* (participant workbook; ISBN 9789241513081; CC BY-NC-SA 3.0 IGO). WHO & ICRC, 17 Dec 2018 |
| **Purpose** | CPR topic content. **Adult BLS only — paediatric BLS is not covered.** | Cited in the `source` strings of the **CPR** and **Choking** topics. |
| **Application usage** | Per the previous register, the CPR topic's `source` field in `emergencyKnowledgeData.js` cites this publication, and the CPR steps are (call 112, hand placement, 100–120/min, 5–6 cm depth, 30:2 or compression-only for untrained rescuers). **Not confirmed by current code inspection.** | `source` strings of CPR and Choking topics ("WHO Basic Emergency Care course / choking-response protocol"). |
| **Evidence categories** | SOURCE IDENTIFIED · LINK CHECKED (DOI recorded as resolving to *Part 7: Adult BLS* in the previous register; not re-checked) · **DOCUMENT REVIEWED — guideline/chart only (USER-REPORTED)** · IMPLEMENTED (static content; per previous audit, not re-inspected) · PENDING (full verification) | SOURCE IDENTIFIED · LINK CHECKED (previous audit) · **DOCUMENT REVIEWED — selected sections only (USER-REPORTED)** · PENDING (module/page mapping) |
| **Verification status** | **PARTIALLY VERIFIED (USER-REPORTED).** The owner reports a guideline/chart-only review. The previous register recorded that the DOI cited in the code is correct and that the steps are *consistent with standard adult-BLS teaching*; **neither the presence of the DOI in the code nor the step content was confirmed by inspection in this revision**, and **no complete line-by-line verification** against the 2025 text was performed. | **PARTIALLY VERIFIED (USER-REPORTED).** The document exists (per previous register) and covers ABCDE, airway/breathing, shock, altered mental status. Owner reports only selected sections were reviewed. |
| **Limitations** | Full guideline verification **not** claimed. Adult only; do not extend to children. | The **exact module/page behind each MediAlert step is not identified** → "cited", not "implemented". |
| **URL** | DOI [10.1161/CIR.0000000000001369](https://doi.org/10.1161/CIR.0000000000001369) · [PubMed 41122888](https://pubmed.ncbi.nlm.nih.gov/41122888/) | [who.int/publications/i/item/9789241513081](https://www.who.int/publications/i/item/9789241513081) |
| **Last checked** | Not recorded | Not recorded |

### 5.2 Other first-aid topics (12 topics)

**Status: USER-REPORTED VERIFICATION — DOCUMENTATION PENDING.**

The project owner confirms that the exact sources and instructions for the other first-aid topics were checked. However, **separate detailed source documentation has not been maintained**, and exact titles, editions, URLs and page-level mappings are missing from this register. This is **not independent verification**, and **no bibliographic details have been invented to fill the gap**. The free-text `source:` strings are reproduced below exactly as recorded in the previous register (not re-compared with the current code); none contains a title, edition, URL or page.

| Topic | Source text (as recorded in previous register) | Status |
|---|---|---|
| Heart attack | "WHO and ICMR emergency-response principles for suspected acute coronary events." | USER-REPORTED VERIFICATION — DOCUMENTATION PENDING |
| Stroke | "WHO stroke recognition guidance and the FAST public-awareness protocol." | same |
| Snake bite | "NCDC, Government of India — Standard Treatment Guidelines for Management of Snake Bite." | same (document/edition/URL not recorded) |
| Burns | "WHO first-aid recommendations for the management of burns." | same |
| Fractures / trauma | "WHO and ICMR trauma first-aid principles." | same |
| Electric shock | "WHO emergency-care guidance and NDMA electrical-safety protocols." | same |
| Poisoning | "NPIC, AIIMS New Delhi — 24×7 toll-free helpline 1800-116-117." | same (number: see D3) |
| Drowning | "WHO drowning-prevention and emergency first-aid guidance." | same |
| Heat stroke | "WHO heat-health guidance and NCDC heat-wave illness management guidelines for India." | same |
| Bleeding control | "WHO trauma and emergency care guidance, and ICMR standard treatment guidelines for hemorrhage control." | same |
| Seizure | "WHO epilepsy and seizure first-aid guidance, and NMC emergency-medicine curriculum protocols." | same |
| Dressing / wounds | "WHO wound care guidance and ICMR standard treatment guidelines for wound management." | same |
| File header | "Indian Resuscitation Council guidance", "NMC curriculum", "ICMR/NCDC Standard Treatment Guidelines" | same |

**Action for the maintainer:** for each row, either (a) replace the string with the exact document title, edition/year, URL, page and a verification date, after reading it, or (b) reword to "general first-aid information; not sourced to a single guideline". Until then, describe these topics as *general public first-aid information*.

### 5.3 C3–C5 — Incomplete / pending

| Field | C3 — Paediatric BLS & special circumstances | C4 — 2024 AHA/Red Cross First Aid Guidelines | C5 — Topic-wise source documentation |
|---|---|---|---|
| **Source** | Candidates named previously: AHA 2025 *Part 6: Pediatric Basic Life Support*, *Part 10: Special Circumstances*, 2025 ILCOR *Consensus on Science with Treatment Recommendations* | *2024 American Heart Association and American Red Cross Guidelines for First Aid* | None yet — this is a documentation task |
| **Purpose** | Needed if child / special-circumstance first aid is added. | Relevant to burns, bleeding, choking, seizures. | Close the gaps in §5.2. |
| **Application usage** | **None.** Paediatric BLS is not covered by the app. | **None.** | n/a |
| **Verification status** | **INCOMPLETE.** The owner reports that *some* references have been added; **which ones, and where, is not documented in this register.** Not a comprehensive paediatric reference set. | **GENERAL REFERENCE ONLY.** Exact DOI / official URL and detailed mapping to topics are **not confirmed**. | **PENDING.** No topic-wise source documentation exists. |
| **Limitations** | Exact DOIs **not recorded**. Do not claim comprehensive paediatric coverage. | Do not cite it as the source of any specific instruction. | — |
| **Recommended record per topic** | — | — | Source title · edition/year · official URL · relevant section/page · topic covered · verification date (and who verified). |
| **URL** | Not recorded | Not recorded | n/a |
| **Last checked** | Not recorded | Not recorded | n/a |

---

## 6. D — Emergency numbers and helplines (D1–D5)

All existing numbers are **preserved unchanged**. No source-based correction was justified. Every verification below is **USER-REPORTED**: the owner states the numbers were checked through official sources, but this register holds **no official source URL or date** for them, and they were **not independently verified** in this revision. The code locations in the table are as recorded by the previous audit and were not re-inspected.

| ID | Item | Number(s) / where in code | Verification status | Limitations |
|---|---|---|---|---|
| **D1** | Single national emergency number | **112** — `emergencyKnowledgeData.js`, `triage_engine.py`, `SEVERITY_ACTIONS` *(locations per previous register)* | **USER-REPORTED OFFICIAL-SOURCE VERIFICATION** (an official website, per the owner) | **No official source URL is recorded in this register**; date not recorded. |
| **D2** | Ambulance numbers | **102** and **108** — same locations | **USER-REPORTED OFFICIAL-SOURCE VERIFICATION** (both numbers, official sources, per the owner) | **No official source URL is recorded in this register**; date not recorded. |
| **D3** | Poison helpline | **1800-116-117** (NPIC, AIIMS New Delhi, as documented in the project) | **USER-REPORTED OFFICIAL-SOURCE VERIFICATION** | **No official source URL is recorded in this register**; date not recorded. The number is preserved as currently documented. |
| **D4** | Mental-health helplines | iCall, Vandrevala Foundation, NIMHANS — hard-coded in the UI (numbers as shown in the app) | **USER-REPORTED OFFICIAL-SOURCE VERIFICATION** — the owner reports **all listed numbers** were verified | **No per-number official source URLs are recorded in this register**; dates not recorded; not independently verified. |
| **D5** | Verification dates and URL availability | Publication URLs/DOIs are recorded for some references (table below). **No official URL supporting D1–D4 is recorded in this register.** | **PENDING** | **Last-checked dates are missing for every number and link and must be added.** No dates have been invented. |

**D5 — URL availability (what is and is not available).** *Inconsistency corrected:* an earlier revision said "URLs are recorded" in D5 while D1–D4 said source URLs were not recorded. Both referred to different things. The position is:

| URL category | Status |
|---|---|
| **Publication links/DOIs present in this register** (carried from the previous register; not re-opened in this revision; no check dates) | A1 (PDF + RCP page), A2 (PDF + RCP page), A3 (NICE page), A5 (PDF on a `vmmc-sjh.mohfw.gov.in` mirror, not the main MoHFW site), B1 (DOI, PMC, PMID), B2 (DOI, PMID), B3 (WHO page), C1 (DOI, PubMed), C2 (WHO page) |
| **Publication links explicitly missing / unverified** | A4 (not verified), A6 (not verified), A7, A8, A9, A10 (none), C3, C4 (not recorded), §5.2 first-aid topics (none) |
| **Official URLs supporting D1–D4 (112; 102/108; poison helpline; mental-health helplines)** | **None recorded in this register.** The owner reports that URLs are recorded, but not where; no such URL was available to this revision, and code/docs were not inspected. If they exist in the repository or elsewhere, copy each into the table above/D-rows with its check date. |
| **Verification dates (all items)** | **Not recorded.** |

**D5 action:** add, for each of D1–D4 and each URL in this register, the official page checked and the date it was checked (e.g. a "Last checked: YYYY-MM-DD" column). Until then every "Last checked" field reads *Not recorded*.

**Escalation logic (carried from previous audit).** "Seek emergency care now" is triggered by a reported warning sign (list unsourced — A7), NEWS2 aggregate ≥ 7 (A1), or the MoHFW RED rule (inactive — A6). The emergency-guidance disclaimer ("general public information, not a substitute for professional medical care") is implemented wording, not a reference.

---

## 7. Implementation accuracy — what the previous audit recorded as used by the application

***Not independently re-inspected.** (Code facts carried from the previous code-reading audit. This revision did not have the project directory, so none of the items below is confirmed by current code inspection. Verify against the repository before external use.)*

| Category | Items |
|---|---|
| **Directly implemented medical calculations** | NEWS2 scoring (A1, A2; Scale 1 only, documented simplifications). PHQ-9 and GAD-7 **scoring** (B1, B2) with non-original item wording. |
| **Implemented but inactive (no effect by default)** | MoHFW adult RED physiology rule set (A6, source unverified); MoHFW four-level colour framework (A4). Both need recorded clinician approval + audit entry. |
| **Medical guidance used for design only** | NICE CG50 (A3), MoHFW 2024 terminology (A4; its derived rule set is inactive, see above), DGHS Hospital Manual (A5), WHO mhGAP (B3). |
| **References used for content cross-checking** | General medical sources for part of the disease–symptom mappings (A8, A12); first-aid topic checks (§5.2) — owner-reported. |
| **General references** | C2, C4 (general/cited, no section mapping). |
| **Unverified or partially verified mappings** | 38 disease–symptom associations (A8); warning-sign register (A7, unsourced); AI-generated first-aid/summary text (no reference). |
| **Recommendations not incorporated** | A11, A12 (verification tasks), C3, C5. |

Also (all per the previous audit, not re-inspected): the first-aid content is a **static educational knowledge base**. The AI layer is **not a trained prediction model** — a deterministic matcher proposes candidates; an LLM re-ranks/explains. Not every reference in this register is used programmatically. `services/severity.py` is dead code (no importer). The Insights "wellness indicator" is explicitly non-clinical and unvalidated. A colour (RED/YELLOW/GREEN) is **not assigned by default**: with no active approved rule set, `triage_category = null` ("Not classified – clinician review required"). Evidence flags in code: `guideline_referenced` (NEWS2 only), `software_tested`, `clinician_reviewed = false`, `prospectively_validated = false`.

---

## 8. Reference audit table

*Code-related cells reflect the previous audit and were not re-inspected in this revision.*

| Project feature | Supporting document(s) | Relationship | Evidence status |
|---|---|---|---|
| NEWS2 scoring | A1 RCP 2017; A2 RCP 2020 | **Implemented**, with documented simplifications | **Chart-only review (USER-REPORTED)**; code read in previous audit (not re-inspected); **full document not checked**; page numbers unverified |
| "NEWS2 is not a triage colour" design | A1, A3 | Design guidance | Code-confirmed in previous audit |
| Triage colour framework | A4 | Terminology only; rule set disabled (per previous audit) | Partially verified (USER-REPORTED); original PDF not archived; p.20/p.22 inconsistency unresolved |
| Adult RED physiology criteria | A6 | Implemented but **inactive** (per previous audit) | Partially verified (USER-REPORTED); source and criteria **not verified** against the original |
| Warning-sign list | — | **No source** | Clinical review required |
| Deterioration trend; wellness indicator | A1 (threshold crossings only) | Experimental, not validated | — |
| 38-disease symptom matching | A8 | **Hard-coded disease–symptom mappings are used by the deterministic matcher; source documents are not directly read by the code.** Mappings were partially cross-checked against general medical sources. | Not all mappings verified |
| PHQ-9 scoring | B1 | **Implemented** (scoring); wording differs | Scoring verified (owner-reported) |
| GAD-7 scoring | B2 | **Implemented** (scoring); wording differs | Scoring verified (owner-reported); **wording discrepancy open** |
| Mental-health pathway guidance | B3 | **Design guidance only** | Not mapped to recommendations |
| CPR first-aid steps | C1, C2 | Cited; adult only | Guideline/chart-only review (USER-REPORTED); no line-by-line check; DOI/steps in code per previous audit, not re-inspected |
| Other 12 first-aid topics | §5.2 strings | Cited, untraceable | **USER-REPORTED — DOCUMENTATION PENDING** |
| Emergency numbers / helplines | D1–D4 | Hard-coded numbers | **USER-REPORTED**; official URLs and dates not recorded |
| AI-generated first-aid / summaries | — | No reference; informational | — |

---

## 9. Wording rules for MediAlert's medical claims (interview-safe)

- Say **"According to the previous code-reading audit, NEWS2 was implemented using the RCP 2017 charts, with documented simplifications; the project owner reports reviewing the charts, not the full report line by line. The implementation has not been re-inspected in this revision."** — not "validated", "clinically accurate" or "fully RCP-compliant".
- Say **"According to the previous code-reading audit, MediAlert implements PHQ-9 / GAD-7 scoring with paraphrased item wording; the code has not been re-inspected in this revision"** — never "diagnosis", and never "validated questionnaire".
- Say **"WHO mhGAP was used as design guidance"** — not "implements mhGAP".
- Say **"disease–symptom associations were partly cross-checked against general medical sources"** — not "all 38 verified".
- Say **"first-aid information for awareness; not a substitute for emergency services"** and name 112 / 102 / 108 as calls to make first. Describe the first-aid topics as a static educational knowledge base; say the owner reports having checked the topic content (user-reported) and that source documentation is still to be compiled.
- Say **"AI-generated, informational suggestions from a constrained list"** — never "AI diagnosis" or "ML model".
- Say numbers and helplines were **"checked by the project owner against official sources (user-reported); official URLs and dates are not yet recorded in the register"**.
- If asked whether the code matches this register, say the code details were recorded in an earlier code review and **have not been re-checked in this revision** — do not say "confirmed against the current code".
- Do **not** present A4–A6 (as verified), A7, A8–A10, A11, A12, B3 (as implemented), §5.2 sources, C3–C5 as "verified references used".
- Do **not** quote any accuracy figure for the AI pipeline (the only measured number — structured-matcher Top-1 5/5 on a 5-case synthetic set — is illustrative, not evidence of accuracy).

### Claims that could not be verified (as of this revision)
- **Every code-level statement** in this document (file paths, functions, flags, tests, rule-set states, DOI/source strings, hard-coded numbers) — carried from the previous audit, not re-inspected.
- The previous audit's link checks and its reviewer cross-check of NEWS2 bands (could not be seen or re-performed).
- Page numbers recorded for A1 and A4; clause wording for A5; criteria, title and source of A6 (Annexure XV p.112).
- The unresolved A4 inconsistency (p.20 flowchart vs p.22 text on Yellow/Green).
- Whether the 20 warning signs (A7) match any published source.
- The title, year and URL of the ICMR AI-ethics document (A9); the origin and licence of the dataset (A10).
- Which of the 38 mappings / 5 priority mappings were cross-checked, and against what (A8, A12).
- Line-by-line conformity of the CPR content to AHA 2025 (C1) and of any step to WHO/ICRC (C2); whether the DOI is actually present in the current code.
- Which GAD-7 and PHQ-9 items differ from the original wording, and how.
- Official source URLs and dates for D1–D4 (owner reports URLs are recorded, but none were available to this revision).
- Whether links still resolve today (no check dates recorded).

---

## 10. Change log for this revision

- Added document-level verification summary, evidence categories and a user-reported vs independent distinction.
- A1: narrowed from "bands cross-checked" to **charts-only review**; complete compliance explicitly not claimed.
- A2–A7: statuses set to **PARTIALLY VERIFIED (USER-REPORTED)**; A4/A6 limitations and A7 unsourced status preserved.
- A8, A12: partial cross-checking disclosed; A9, A10: incomplete references preserved without invented details; A11: stated that original PDFs are **not archived**.
- **B2 discrepancy resolved by withdrawal:** earlier claim that GAD-7 wording matches the published English text removed; wording conformity now PENDING.
- B1/B2: scoring, wording, translation and clinical validation separated. B3 relabelled **design guidance only**.
- C: owner's "other topics" checks recorded as **USER-REPORTED VERIFICATION — DOCUMENTATION PENDING**; C3–C5 marked incomplete/general/pending.
- **D1–D5 created** (previously §C.3 "Escalation, warning signs and numbers"); numbers unchanged; last-checked dates flagged missing.
- No bibliographic detail, date, page or URL was added that was not in the previous version.

### Revision 2 — consistency and accuracy correction

- **D5 / D1–D4 URL inconsistency corrected:** D5 no longer says "URLs are recorded in code"; added a URL-availability table separating publication URLs that exist in this register from official URLs for D1–D4, which are not recorded here. No URL was added.
- **Code-verification limitation made explicit throughout:** the project directory was again unavailable; "IMPLEMENTED", "code-confirmed" and code-location statements are now labelled as per the previous audit, not re-inspected. Added a §1 row and §1.1 bullet.
- **A1 vs A2–A7 distinguished:** A1 is "chart-only review (user-reported)"; A2–A7 remain "partially verified (user-reported)". Previous reviewer cross-check explicitly not counted as verification; page numbers labelled unverified.
- **C1:** removed "The DOI in code is correct" as a current-fact claim; now attributed to the previous register and marked not confirmed by inspection.
- **A4/A6:** added that the owner's partial status does not resolve the unresolved p.20/p.22 inconsistency or the A6 original-document limitation.
- **§1 summary vs entries:** A4 no longer listed as "design guidance only" while also listed as having a disabled rule set; first-aid reference corrected ("C.3" → §5.2).
- **§9:** fixed "C.5.2" typo; added wording guidance against claiming current code verification; user-reported labels added to numbers and first-aid statements; claims-not-verified list expanded.
- **B2:** reworded to say conformity is not claimed and the nature of differences is undocumented.
