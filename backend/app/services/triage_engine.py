"""
MediAlert triage engine - SEPARATE from NEWS2 and from AI disease prediction.

Terminology follows MoHFW emergency triage (RED / YELLOW / GREEN). BLACK (dead) is
never produced. A colour is assigned ONLY by an approved rule set (see
clinical_rules.py). In this release no rule set is approved by default, so
`triage_category` is None and `clinician_review_required` is True.

Safety precedence: a low NEWS2, a missing value or an unclassified result can never
lower the clinical concern raised by a warning sign or a high NEWS2.
"""
from typing import Dict, List, Optional

from app.services import clinical_rules as cr

SOURCE_REFERENCES = [
    "MoHFW Operational Guidelines on Improving Patient Care Services across Hospitals (Office Order dated 27-08-2024), Section 3 Emergency Department, pp.19-22: four-level colour system and reassessment intervals (no numeric criteria).",
    "MoHFW/DGHS Hospital Manual (April 2025), clause 1.14: emergency triage policy with RED, YELLOW, GREEN and BLACK zones.",
    "RCP NEWS2 (2017) Chart 2 and Chart 4; NICE CG50 recs 1.4, 1.8, 1.10, 1.11 - NEWS2 describes clinical-response level, not triage colour.",
]
LABELS = {"RED": "RED - Immediate", "YELLOW": "YELLOW - Urgent", "GREEN": "GREEN - Non-urgent"}
NOT_CLASSIFIED = "Not classified - clinician review required"

ACTIONS = {
    "HIGH": "Seek emergency medical care now. If someone is seriously unwell, call 102 / 108.",
    "ELEVATED": "Seek urgent in-person clinical assessment.",
    "NONE_IDENTIFIED": "No warning signs were flagged by the rules used here. This does not rule out illness - seek medical advice if you are worried or symptoms get worse.",
    "INSUFFICIENT_INFORMATION": "There is not enough information to assess. Add vital signs and symptoms, or seek medical advice if you are worried.",
}


def _num(v):
    try:
        if v is None or isinstance(v, bool):
            return None
        return float(v)
    except (TypeError, ValueError):
        return None


def evaluate_mohfw_adult_red(age, vitals: dict, consciousness: Optional[str]):
    """Returns (met_criteria, not_evaluable_ids, skipped_reason). Only called when the set is active."""
    a = _num(age)
    if a is None or a < 18:
        return [], [], "MoHFW adult criteria not applied: patient is under 18 or age unknown."
    pulse, sbp = _num(vitals.get("pulse")), _num(vitals.get("systolic_bp"))
    rr, spo2 = _num(vitals.get("respiratory_rate")), _num(vitals.get("spo2"))
    met = []
    def hit(cid, text, value, unit):
        met.append({"criterion_id": cid, "reason": text, "value": value, "unit": unit,
                    "source": cr.MOHFW_ADULT_RED_SET_ID})
    if pulse is not None and (pulse < 50 or pulse > 120): hit("pulse_low_high", "Pulse <50 or >120/min", pulse, "bpm")
    if sbp is not None and (sbp < 90 or sbp > 220): hit("sbp_low_high", "SBP <90 or >220 mmHg", sbp, "mmHg")
    if rr is not None and (rr < 10 or rr > 22): hit("rr_low_high", "RR <10 or >22/min", rr, "/min")
    if spo2 is not None and spo2 < 90: hit("spo2_low", "SpO2 <90%", spo2, "%")
    if pulse is not None and sbp not in (None, 0) and pulse / sbp > 1: hit("shock_index", "Shock index (pulse/SBP) >1", round(pulse / sbp, 2), "ratio")
    if consciousness and str(consciousness).upper() in ("P", "U"): hit("avpu_pain_or_worse", "Responds only to pain or unresponsive (AVPU P/U)", consciousness, "ACVPU")
    not_eval = [c["id"] for c in cr.RULE_SETS[cr.MOHFW_ADULT_RED_SET_ID]["criteria"] if not c["evaluable_from_medialert_inputs"]]
    return met, not_eval, None


def assess_triage(*, age=None, news2: Optional[dict] = None, vitals: Optional[dict] = None,
                  consciousness: Optional[str] = None, symptoms: Optional[List[str]] = None,
                  associated_symptoms: Optional[List[str]] = None,
                  approvals: Optional[dict] = None) -> dict:
    vitals = vitals or {}
    news2 = news2 or {}
    approvals = cr.load_approvals() if approvals is None else approvals
    missing_info: List[str] = []

    # ---- warning signs (unvalidated, precautionary; never lowered by NEWS2) ----------
    seen: Dict[str, dict] = {}
    for src, group in (("primary", symptoms or []), ("associated", associated_symptoms or [])):
        for key in group:
            rule = cr.RED_FLAG_REGISTER.get(key)
            if not rule:
                continue
            c = rule["concept"]
            entry = seen.setdefault(c, {"symptom": c, "matched_keys": [], "concern": rule["concern"],
                                        "legacy_level": rule["legacy_level"], "reported_as": src,
                                        "validation_status": rule["validation_status"],
                                        "source": rule["source"], "evidence_levels": rule["evidence_levels"]})
            if key not in entry["matched_keys"]:
                entry["matched_keys"].append(key)
            if src == "primary":
                entry["reported_as"] = "primary"
    warning_signs = sorted(seen.values(), key=lambda e: -cr.CONCERN_RANK[e["legacy_level"]])

    # ---- NEWS2 contribution (descriptive only) --------------------------------------
    n2_cat = news2.get("aggregate_category")
    n2_score = news2.get("news2_score")
    contributing_vitals = []
    for p, s in (news2.get("parameter_scores") or {}).items():
        if s:
            contributing_vitals.append({"parameter": p, "news2_points": s,
                                        "value": (news2.get("parameter_values") or {}).get(p),
                                        "source": "RCP NEWS2 Chart 1"})
    news2_contribution = {
        "news2_score": n2_score, "aggregate_category": n2_cat,
        "score_status": news2.get("score_status"),
        "single_parameter_escalation": bool(news2.get("single_parameter_escalation")),
        "used_to_assign_colour": False,
        "note": "NEWS2 gives the clinical-response level (RCP Chart 2/4). It is NOT mapped to a triage colour: "
                "no approved mapping exists. A low or incomplete NEWS2 never lowers concern from warning signs.",
    }
    if news2.get("score_status") in ("INCOMPLETE", "NO_DATA"):
        missing_info.append("NEWS2 incomplete: missing " + ", ".join(news2.get("missing_parameters") or ["all parameters"]))
    if news2.get("score_status") == "NOT_APPLICABLE":
        missing_info.append("NEWS2 not calculated: " + str(news2.get("applicability_note") or "not applicable for this patient."))
    _preg = news2.get("pregnancy_status", "not_collected")
    if _preg == "not_collected":
        missing_info.append("Pregnancy status was not collected; NEWS2 is not suitable for pregnant women.")
    elif _preg == "unsure":
        missing_info.append("Pregnancy status reported as unsure; NEWS2 is not suitable for pregnant women - clinician review advised.")
    elif _preg == "yes":
        missing_info.append("Pregnancy reported: NEWS2 is not used. Pregnancy needs assessment by a clinician with obstetric competence.")

    # ---- approved rule sets (the only route to a colour) -----------------------------
    category = None
    rule_sets_applied = []
    met_criteria: List[dict] = []
    if cr.is_rule_set_active(cr.MOHFW_ADULT_RED_SET_ID, approvals):
        met, not_eval, skipped = evaluate_mohfw_adult_red(age, vitals, consciousness)
        rule_sets_applied.append(cr.MOHFW_ADULT_RED_SET_ID)
        if skipped:
            missing_info.append(skipped)
        else:
            met_criteria = met
            if met:
                category = "RED"
            if not_eval:
                missing_info.append("MoHFW criteria not collected by MediAlert (cannot be evaluated): " + ", ".join(not_eval))
            for m in met:
                contributing_vitals.append({"parameter": m["criterion_id"], "value": m["value"], "unit": m["unit"],
                                            "reason": m["reason"], "source": m["source"]})
    # BLACK is never assigned. YELLOW/GREEN need a rule set with criteria; none is defined.

    # ---- clinical concern (max over sources; never lowered) ---------------------------
    levels = []
    if any(w["legacy_level"] == "CRITICAL" for w in warning_signs): levels.append("HIGH")
    if any(w["legacy_level"] in ("HIGH", "MEDIUM") for w in warning_signs): levels.append("ELEVATED")
    if n2_cat == "HIGH": levels.append("HIGH")
    if n2_cat in ("MEDIUM", "LOW_MEDIUM"): levels.append("ELEVATED")
    if category == "RED": levels.append("HIGH")
    if "HIGH" in levels: concern = "HIGH"
    elif "ELEVATED" in levels: concern = "ELEVATED"
    else:
        have_data = bool(symptoms or associated_symptoms) or n2_score is not None
        concern = "NONE_IDENTIFIED" if have_data else "INSUFFICIENT_INFORMATION"

    # ---- reason text ------------------------------------------------------------------
    parts = []
    if category == "RED":
        parts.append("An approved rule set (MoHFW adult RED physiology criteria) was met.")
    if warning_signs:
        parts.append("Warning signs reported: " + ", ".join(w["symptom"].replace("_", " ") for w in warning_signs) + ".")
    if n2_cat in ("HIGH", "MEDIUM", "LOW_MEDIUM"):
        parts.append(f"NEWS2 {n2_score} ({n2_cat.replace('_', '-').lower()} clinical-response level).")
    if not parts:
        parts.append("No warning signs or raised NEWS2 level were found in the information provided.")
    if category is None:
        parts.append("No colour category was assigned because no clinician-approved triage rule set is active.")

    return {
        "triage_category": category,
        "triage_label": LABELS.get(category, NOT_CLASSIFIED),
        "triage_reason": " ".join(parts),
        "contributing_symptoms": warning_signs,
        "contributing_vitals": contributing_vitals,
        "news2_contribution": news2_contribution,
        "clinical_concern": concern,
        "missing_information": missing_info,
        "clinician_review_required": category is None or concern in ("HIGH", "ELEVATED") or bool(news2.get("clinician_review_required")),
        "recommended_next_action": ACTIONS[concern],
        "source_reference": SOURCE_REFERENCES,
        "rule_sets_applied": rule_sets_applied,
        "rule_sets": [cr.rule_set_status(i, approvals) for i in cr.RULE_SETS],
        "black_never_assigned": True,
        "evidence_levels": {"guideline_referenced": bool(rule_sets_applied), "software_tested": True,
                            "clinician_reviewed": False, "prospectively_validated": False},
        "disclaimer": "MediAlert is an AI-powered clinical decision-support prototype for informational purposes only. It is not a substitute for professional medical advice, diagnosis, treatment, or emergency medical care.",
    }
