# Clinical Limitations and Safe-Use Statement

Disclaimer wording (unchanged): "MediAlert is an AI-powered clinical decision support tool for informational purposes only. It is not a substitute for professional medical advice, diagnosis, treatment, or emergency medical care."

1. **Not validated.** The software is guideline-referenced and software-tested. It is not clinician-reviewed and not prospectively validated.
2. **NEWS2 population.** Intended for adults 16+. Suppressed under 16; 16-17 flagged for review. **Not suitable for pregnancy.** Female patients are asked (self-reported, unverified): Yes -> NEWS2 is not calculated and clinician review is required; Not sure -> calculated with a caution flag; No -> calculated, stated as self-reported. Patients who are not asked or who prefer not to say are recorded as 'not collected'. Do not present NEWS2 as universally applicable.
3. **NEWS2 setting.** Designed for hospital observation charts. Community or self-entered use is not established by the RCP. Self-measured vitals may be inaccurate.
4. **SpO2 Scale 2 disabled.** Patients with confirmed hypercapnic respiratory failure and a prescribed target saturation need clinician-directed Scale 2; MediAlert will score them on Scale 1, which can be wrong for them. Spinal cord injury (RCP Rec 3) is also not handled.
5. **Triage.** No triage colour is produced unless a clinician approves a rule set. The MoHFW adult RED set is extracted-not-verified and disabled. No YELLOW/GREEN criteria exist. BLACK is never assigned. Source documents disagree on Yellow/Green naming (p.20 vs p.22).
6. **Warning signs.** Carried over from earlier versions without a source. Absence of a warning sign does not exclude serious illness.
7. **Incomplete data.** Missing vitals make NEWS2 incomplete (a minimum). Oxygen status and consciousness are often not recorded, especially at follow-up.
8. **Deterioration indicator.** Experimental; not a prediction or probability; small samples and irregular intervals make it unreliable.
9. **Wellness indicator.** Arbitrary weights; non-clinical.
10. **AI text.** Condition suggestions and summaries from the language model (Groq) can be wrong and are not clinical advice. MediAlert gives no medication doses.
11. **Legacy data.** Records before `clinical_v2` carry a retired risk score and P1-P4 labels; they are not comparable with NEWS2.
12. **Not covered by this work** (files not supplied): `patients.py`, `admin_dashboard.py`, `admin_patients.py`, `AdminPatientsPage.jsx`, `AdminDashboardPage.jsx`, `EditPatientModal.jsx`. They may still show legacy fields. Mental-health page contains an unsourced exercise claim and hard-coded helpline numbers that were not verified.
