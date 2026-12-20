# References

**No reference is fully verified (read in full and cross-checked), and no feature has had clinical validation or clinician approval.** Further notes: `clinical_reference_register.md` and `scoring_audit_report.md` in this folder.

## Used for implementation
- Royal College of Physicians. *National Early Warning Score (NEWS) 2.* Dec 2017 — [PDF](https://www.rcp.ac.uk/media/a4ibkkbf/news2-final-report_0_0.pdf). Charts reviewed by the owner; full report not checked line by line.
- RCP. *NEWS2: Additional implementation guidance.* Mar 2020 — [PDF](https://www.rcp.ac.uk/media/umzn4ntq/news2_additional-guidance-002-_0.pdf). Partially verified (owner-reported); page mapping not recorded.
- Kroenke K, Spitzer RL, Williams JBW. *The PHQ-9: Validity of a Brief Depression Severity Measure.* J Gen Intern Med 2001;16(9):606–613 — [PubMed 11556941](https://pubmed.ncbi.nlm.nih.gov/11556941/) · [DOI](https://doi.org/10.1046/j.1525-1497.2001.016009606.x).
- Spitzer RL, Kroenke K, Williams JBW, Löwe B. *A Brief Measure for Assessing Generalized Anxiety Disorder: The GAD-7.* Arch Intern Med 2006;166(10):1092–1097 — [PubMed 16717171](https://pubmed.ncbi.nlm.nih.gov/16717171/) · [JAMA Network](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/410326) · [DOI](https://doi.org/10.1001/archinte.166.10.1092).
- American Psychological Association. *Depression Assessment Instruments* — [link](https://www.apa.org/depression-guideline/assessment/). Describes the PHQ-9 and lists it as public domain; supports the instrument description only, not the score bands or the app's shortened wording. (The PubMed, JAMA and WHO links were supplied by the owner and not opened for this revision; the APA page was.)

## Consulted / design guidance only
- NICE CG50, *Acutely ill adults in hospital* (2007) — [link](https://www.nice.org.uk/guidance/cg50). No NICE rule is implemented.
- MoHFW, *Operational Guidelines on Improving Patient Care Services across Hospitals* (2024). Original PDF not archived; URL unverified; p.20/p.22 inconsistency unresolved; its rule set is disabled.
- DGHS, MoHFW, *Hospital Manual* (Apr 2025). Policy-level citation only.
- MoHFW 2023 district-hospital emergency-care guidelines (exact title unconfirmed). Adult RED criteria implemented but inactive; extracted from a web-fetch summary, not verified against the original.
- WHO, *mhGAP guideline*, 3rd ed. (2023) — [publication](https://who.int/publications/i/item/9789240084278) · [evidence centre](https://www.who.int/teams/mental-health-and-substance-use/treatment-care/mental-health-gap-action-programme/evidence-centre). Design guidance only.
- AHA, *Part 7: Adult Basic Life Support: 2025 Guidelines.* Circulation 2025;152(16_suppl_2):S448–S478 — [DOI](https://doi.org/10.1161/CIR.0000000000001369). Adult BLS only; DOI/step mapping not reconfirmed.
- WHO/ICRC, *Basic Emergency Care* (2018) — [link](https://www.who.int/publications/i/item/9789241513081). Selected sections only.
- Disease-mapping background families (WHO, ICMR STWs, NICE, GINA, India NTEP/NVBDCP): background only; no URLs recorded. See `backend/docs/disease_evidence_mapping.md`.
- Emergency numbers and helplines (112; 102/108; mental-health lines): owner-reported; official URLs and dates not recorded.

## Incomplete — do not cite as verified
ICMR AI-ethics reference; the "Disease Prediction Using Machine Learning" dataset (origin/licence unconfirmed); paediatric BLS (not covered); AHA/Red Cross 2024 First Aid guidelines; original MoHFW 2023/2024 PDFs (not archived).

## Technical
FastAPI, SQLAlchemy, Pydantic, React, Vite, [Groq API](https://console.groq.com/docs), [Resend](https://resend.com/docs), Meta WhatsApp Business Cloud API.
