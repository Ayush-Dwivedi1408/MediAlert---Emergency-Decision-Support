# AI pipeline

Verified against the code on 2026-12-20 (`backend/app/services/prediction.py`, `symptom_matching.py`, `data/disease_symptoms.py`, `routers/symptoms.py`).

**What the "AI" is:** a rule-first hybrid. A deterministic matcher proposes candidate conditions; a **pre-trained LLM used via API (not trained or fine-tuned here)** ranks and explains them. There is **no trained ML model** in this project. `scikit-learn`, `xgboost`, `pandas` and `joblib` are listed in `requirements.txt` but are not used by the pipeline.

```mermaid
flowchart TD
  A["Checkbox symptoms + optional free text"] --> B["normalize_freetext: synonyms, substrings, body-part + pain-word pass"]
  B --> C["score_diseases over 38 diseases<br/>score = matched / disease's listed symptoms<br/>keep >= 0.15, max 10"]
  C -->|no candidates| N["Deterministic no-match message (no LLM call for ranking)"]
  C -->|candidates| D["Groq: choose ONLY from candidates, JSON only"]
  D --> E["Parse JSON: up to 2 attempts, trailing-comma repair"]
  E --> F["Validate: name must equal a candidate, cap 5, strip medicine text in some fields"]
  F -->|at least 1 valid| OUT["Ranked suggestions + first aid + summary"]
  F -->|none valid| N
  N --> G["Separate AI fallback box: up to 3 name+reason items, blocked-word filter, disclaimer"]
  D -. API / key / parse failure .-> FB["Safe static response"]
```

## Numbers (from code)
| Item | Value |
|---|---|
| Diseases | 38 (`DISEASE_SYMPTOMS`), 4 to 9 symptoms each (median 6) |
| Selectable symptom vocabulary | 132 (`ALL_SYMPTOMS`); only 105 appear in any disease list |
| Match threshold / candidate cap | 0.15 / 10 |
| LLM | `openai/gpt-oss-120b` on Groq, temperature 0.3, `reasoning_effort: low`, `max_tokens` 2000 (ranking) |
| Conditions shown | at most 5 (`validated[:5]`) |
| AI fallback | at most 3 items, only `{name, reason}`, 500-character cut on free text |

## The matcher
`score = len(matched) / len(disease's symptom set)`. This is a **recall** over the disease's own list (not Jaccard, not a probability). Consequences:
- Diseases with short lists score high on a single symptom: Fungal Infection, Vertigo, Acne and Urinary Tract Infection each have 4 symptoms, so one match gives 0.25, above the 0.15 threshold.
- 27 of the 132 selectable symptoms belong to no disease list, so selecting only those gives no candidates.
- A single common symptom is weak evidence. In the evaluation script, "high fever" alone returns only Drug Reaction and Impetigo (0.2 each).
- **Measured vitals are not part of the score.** They are passed to the LLM only as a free-text `vitals_summary` string in the prompt.
- The threshold 0.15 and the scoring rule have not been tuned or evaluated against labelled data.

## The LLM step
The prompt gives the patient context (age, gender, vitals summary, symptoms, free text, current condition, medications, allergies, family history, lifestyle, exposure history) and the candidate list with overlap percentages, and asks for JSON containing diseases, first aid, `when_to_hospital` and a `health_literacy.simple_summary`. The prompt instructs the model to include **every plausibly related candidate** ("a BROAD list"), choose names only from the candidates, and give no medicine advice.

**What is validated:** the `name` of each disease must equal a candidate name; the list is cut to 5.
**What is not validated:** `probability`, `match_score`, `description`, `why_predicted`, `contributing_symptoms` (the prompt says they must come from the presented list, but nothing enforces it).

**Medicine filter** (`_strip_medicine_advice`, regex word list) is applied to first-aid `immediate_steps`/`steps`, `health_literacy.simple_summary` and `when_to_hospital`. It is **not** applied to `what_to_avoid`, `drug_interactions`, `allergy_warnings`, disease descriptions, `why_predicted` or `message`, and the word list is not exhaustive.

**What the LLM output becomes in the UI:** the High/Moderate/Low match label and bar come from the LLM `probability`. The first-aid steps, the "Educational Recommendation" box (`simple_summary`) and `when_to_hospital` are LLM text. None of it is checked against the NEWS2 score or the warning-sign banner.

Because the LLM ranks and runs at temperature 0.3, the **final order is not deterministic**. Only candidate generation is.

## No-match and fallback
If the matcher returns nothing, or validation removes every LLM disease, the response carries a fixed "does not match" message, and a **separate** `ai_suggestions` call may add up to 3 conditions that can be **outside** the 38-disease list. That prompt tells the model the patient's words are data only, and its output passes a schema check and a blocked-word regex (percentages, probability words, dosage, medicine and treatment words). It is displayed in its own labelled box with a disclaimer and never touches triage, first aid or `when_to_hospital`.

## Prompt-injection surface
In the main ranking prompt the patient's free text, medications, allergies and history are interpolated directly into the prompt without a "data only" instruction. The name validation limits the damage to condition names, but not to the free-text fields the LLM writes (first aid, summary, descriptions). The fallback prompt does have a "data only" instruction, which is a mitigation, not a guarantee. The AI health summary was not reviewed for this.

## AI health summary
`GET /patients/{id}/ai-summary` sends the last visits, follow-ups and (up to 5) mental-health screenings to the LLM. A regex check logs numbers in the summary that do not appear in the source data. It is non-blocking and does not prove medical accuracy.
