"""
Clinical rule register for MediAlert triage and warning signs.

Every rule carries: source, population, units, threshold, validation status and
four SEPARATE evidence levels:
    guideline_referenced | software_tested | clinician_reviewed | prospectively_validated
No rule in this file is clinician-reviewed or prospectively validated.

Rule SETS that can assign a triage COLOUR are disabled by default. A set becomes
active only when an approval record exists (who, role, when, evidence reference)
in the approvals file. Every approval / revocation is written to an append-only,
hash-chained audit log. MediAlert cannot verify the credentials of the person
recorded; the record is an accountability trail, not proof of clinical approval.
"""
import hashlib
import json
import os
from datetime import datetime, timezone
from typing import Dict, List, Optional

LEGACY_SOURCE = "Legacy MediAlert rule (pre-redesign); no external source cited"

def _levels(guideline=False):
    return {"guideline_referenced": guideline, "software_tested": True,
            "clinician_reviewed": False, "prospectively_validated": False}

def _flag(concept, legacy_level, concern, note=""):
    return {
        "concept": concept, "legacy_level": legacy_level, "concern": concern,
        "source": LEGACY_SOURCE, "population": "unspecified (not restricted to adults)",
        "units": "n/a (self-reported symptom)", "threshold": "symptom present (selected or matched from free text)",
        "validation_status": "UNVALIDATED_PRECAUTIONARY - clinician review required",
        "evidence_levels": _levels(), "notes": note,
    }

# Symptom keys -> warning-sign entry. Used ONLY to raise a warning / clinical concern.
# They never assign a RED/YELLOW/GREEN category and never lower a concern.
RED_FLAG_REGISTER: Dict[str, dict] = {
    "chest_pain": _flag("chest_pain", "CRITICAL", "Chest pain can have serious causes and needs urgent assessment"),
    "breathlessness": _flag("breathlessness", "HIGH", "Difficulty breathing reported"),
    "blood_in_sputum": _flag("blood_in_sputum", "HIGH", "Blood in sputum reported"),
    "altered_sensorium": _flag("altered_consciousness", "CRITICAL", "Altered consciousness reported"),
    "altered_consciousness": _flag("altered_consciousness", "CRITICAL", "Altered consciousness reported",
                                   "Duplicate key of altered_sensorium; both map to one concept"),
    "coma": _flag("loss_of_consciousness", "CRITICAL", "Loss of consciousness reported"),
    "slurred_speech": _flag("slurred_speech", "CRITICAL", "Slurred speech can be a neurological warning sign"),
    "weakness_of_one_body_side": _flag("one_sided_weakness", "CRITICAL", "One-sided weakness can be a neurological warning sign"),
    "loss_of_balance": _flag("loss_of_balance", "HIGH", "Neurological symptom reported"),
    "stomach_bleeding": _flag("internal_bleeding", "CRITICAL", "Possible internal bleeding reported"),
    "acute_liver_failure": _flag("acute_liver_failure", "CRITICAL", "Possible organ failure reported",
                                 "Not selectable in the current UI symptom list"),
    "fast_heart_rate": _flag("fast_heart_rate", "HIGH", "Rapid heart rate reported (self-reported; compare with measured pulse)"),
    "swelling_of_stomach": _flag("abdominal_distension", "HIGH", "Abdominal distension reported",
                                 "Not selectable in the current UI symptom list"),
    "stiff_neck": _flag("stiff_neck", "HIGH", "Stiff neck reported"),
    "high_fever": _flag("high_fever", "HIGH", "High fever reported",
                        "Previous text 'especially in children' removed: no source and not population-specific"),
    "dehydration": _flag("dehydration", "MEDIUM", "Dehydration reported"),
    "yellowish_skin": _flag("jaundice", "HIGH", "Yellowing of skin or eyes reported"),
    "yellowing_of_eyes": _flag("jaundice", "HIGH", "Yellowing of skin or eyes reported",
                               "Duplicate concept of yellowish_skin"),
    "low_spo2": _flag("low_spo2_reported", "HIGH", "Low oxygen level reported",
                      "Not selectable in the current UI symptom list; measured SpO2 is scored by NEWS2"),
    "severe_headache": _flag("severe_headache", "HIGH", "Severe headache reported",
                             "Not selectable in the current UI symptom list"),
}

CONCERN_RANK = {"MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}

# --------------------------------------------------------------------------------
# Rule sets that may assign a triage colour. ALL are disabled by default.
# --------------------------------------------------------------------------------
MOHFW_ADULT_RED_SET_ID = "mohfw_dh2023_adult_red_physiology"
MOHFW_FRAMEWORK_SET_ID = "mohfw_oiig2024_four_level_framework"
NEWS2_COLOUR_MAPPING_SET_ID = "news2_to_triage_colour_mapping"

def _crit(cid, parameter, op, value, unit, evaluable, text):
    return {"id": cid, "parameter": parameter, "operator": op, "value": value, "unit": unit,
            "evaluable_from_medialert_inputs": evaluable, "source_text": text}

RULE_SETS: Dict[str, dict] = {
    MOHFW_ADULT_RED_SET_ID: {
        "title": "MoHFW adult RED physiology criteria (any one present = RED)",
        "category_assigned": "RED",
        "enabled_by_default": False,
        "population": "Adults (MediAlert applies it only to age 18 and over)",
        "source": {
            "document": "Operational and Technical Guidelines on Emergency Care Services at District Hospital, MoHFW, Government of India (2023)",
            "location": "Annexure XV, adult triage form, 'RED physiology criteria', p.112 as reported by the extraction tool",
            "verification_status": "EXTRACTED_NOT_VERIFIED_AGAINST_ORIGINAL - criteria were read via an automated web-fetch summary; "
                                   "a human must compare them with the original PDF page before approval",
            "note": "This is NOT the 2024 'Operational Guidelines on Improving Patient Care Services across Hospitals', "
                    "which contains no numeric vital-sign criteria.",
        },
        "setting_note": "Designed for nurse-administered emergency-department triage, not for patient self-reported home data.",
        "evidence_levels": _levels(guideline=True),
        "criteria": [
            _crit("pulse_low_high", "pulse", "<50 or >120", None, "bpm", True, "Pulse<50 or >120/min"),
            _crit("sbp_low_high", "systolic_bp", "<90 or >220", None, "mmHg", True, "SBP <90 mm Hg or >220mm Hg"),
            _crit("rr_low_high", "respiratory_rate", "<10 or >22", None, "/min", True, "RR<10 or >22/min"),
            _crit("spo2_low", "spo2", "<90", None, "%", True, "SPO2 <90%"),
            _crit("shock_index", "pulse/systolic_bp", ">1", None, "ratio", True, "Shock index > 1"),
            _crit("avpu_pain_or_worse", "consciousness", "P or U", None, "ACVPU", True,
                  "Responding only to pain on AVPU-Scale of GCS < 12 (GCS is not collected; only the AVPU part is evaluated)"),
            _crit("radial_pulse", "radial_pulse", "absent", None, "n/a", False, "Radial Pulse - Present / Absent"),
            _crit("capillary_refill", "capillary_refill", ">2 s", None, "s", False, "Capillary refill >2 sec"),
            _crit("noisy_breathing", "airway", "noisy breathing / stridor", None, "n/a", False, "Noisy Breathing/Stridor"),
            _crit("incomplete_sentences", "speech", "talking in incomplete sentences", None, "n/a", False, "Talking incomplete sentence"),
            _crit("gcs", "gcs", "<12", None, "points", False, "GCS < 12"),
        ],
    },
    MOHFW_FRAMEWORK_SET_ID: {
        "title": "MoHFW four-level emergency triage framework (category definitions only)",
        "category_assigned": None,
        "enabled_by_default": False,
        "population": "Emergency departments in hospitals",
        "source": {
            "document": "Operational Guidelines on Improving Patient Care Services across Hospitals (MoHFW Office Order Z-28016/35/2024-PMSSY-IV dated 27-08-2024)",
            "location": "Section 3 'Emergency Department', pp.19-22 (verified from the supplied PDF)",
            "verification_status": "VERIFIED_AGAINST_ORIGINAL_PDF",
            "note": "Text on p.22 defines Red - Immediate, Yellow - Urgent, Green - Non-Urgent, Black - Dead; the p.20 flowchart "
                    "labels Category 2 'Urgent/Green' and Category 3 'Non-urgent/Yellow'. The document is internally inconsistent "
                    "on Yellow/Green and gives NO numeric vital-sign or symptom criteria. MediAlert follows the p.22 text and "
                    "flags the inconsistency for clinician review.",
        },
        "evidence_levels": _levels(guideline=True),
        "criteria": [],
    },
    NEWS2_COLOUR_MAPPING_SET_ID: {
        "title": "NEWS2 score to RED/YELLOW/GREEN mapping",
        "category_assigned": None,
        "enabled_by_default": False,
        "population": "not defined",
        "source": {"document": "None. Neither RCP NEWS2 nor NICE CG50 defines colour triage categories.",
                   "location": "n/a",
                   "verification_status": "NOT_DEFINED - must be authored and approved by a qualified clinician"},
        "evidence_levels": {"guideline_referenced": False, "software_tested": True,
                            "clinician_reviewed": False, "prospectively_validated": False},
        "criteria": [],
    },
}

# --------------------------------------------------------------------------------
# Approval store + hash-chained audit log
# --------------------------------------------------------------------------------
def _data_dir():
    return os.environ.get("MEDIALERT_DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "..", "data"))

def approvals_path(path: Optional[str] = None) -> str:
    return path or os.environ.get("MEDIALERT_RULE_APPROVALS_PATH") or os.path.join(_data_dir(), "clinical_rule_approvals.json")

def audit_path(path: Optional[str] = None) -> str:
    return path or os.environ.get("MEDIALERT_RULE_AUDIT_PATH") or os.path.join(_data_dir(), "clinical_rule_audit.jsonl")

def load_approvals(path: Optional[str] = None) -> dict:
    p = approvals_path(path)
    try:
        with open(p, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}

_REQUIRED = ("actor", "actor_role", "evidence_reference")

def is_rule_set_active(rule_set_id: str, approvals: Optional[dict] = None) -> bool:
    if rule_set_id not in RULE_SETS:
        return False
    approvals = load_approvals() if approvals is None else approvals
    rec = approvals.get(rule_set_id)
    if not isinstance(rec, dict) or rec.get("active") is not True:
        return False
    return all(str(rec.get(k, "")).strip() for k in ("approved_by", "approver_role", "approved_at", "evidence_reference"))

def _last_hash(ap: str) -> str:
    try:
        with open(ap, "r", encoding="utf-8") as f:
            last = None
            for line in f:
                if line.strip():
                    last = line
        return json.loads(last)["entry_hash"] if last else "GENESIS"
    except (FileNotFoundError, OSError, json.JSONDecodeError, KeyError):
        return "GENESIS"

def _append_audit(event: dict, ap: str) -> dict:
    os.makedirs(os.path.dirname(os.path.abspath(ap)), exist_ok=True)
    event = dict(event, prev_hash=_last_hash(ap))
    body = json.dumps(event, sort_keys=True, ensure_ascii=False)
    event["entry_hash"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    with open(ap, "a", encoding="utf-8") as f:
        f.write(json.dumps(event, sort_keys=True, ensure_ascii=False) + "\n")
    return event

def verify_audit_chain(path: Optional[str] = None) -> bool:
    ap = audit_path(path)
    prev = "GENESIS"
    try:
        with open(ap, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                e = json.loads(line)
                h = e.pop("entry_hash", None)
                if e.get("prev_hash") != prev:
                    return False
                if hashlib.sha256(json.dumps(e, sort_keys=True, ensure_ascii=False).encode()).hexdigest() != h:
                    return False
                prev = h
    except FileNotFoundError:
        return True
    except (OSError, json.JSONDecodeError):
        return False
    return True

def record_rule_set_decision(rule_set_id: str, action: str, *, actor: str, actor_role: str,
                             evidence_reference: str, notes: str = "",
                             approvals_file: Optional[str] = None, audit_file: Optional[str] = None) -> dict:
    """action: 'approve' (activates) or 'revoke' (deactivates). Always audited."""
    if rule_set_id not in RULE_SETS:
        raise ValueError(f"Unknown rule set: {rule_set_id}")
    if action not in ("approve", "revoke"):
        raise ValueError("action must be 'approve' or 'revoke'")
    vals = {"actor": actor, "actor_role": actor_role, "evidence_reference": evidence_reference}
    for k in _REQUIRED:
        if not str(vals[k] or "").strip():
            raise ValueError(f"'{k}' is required to record a rule-set decision")
    if action == "approve" and not RULE_SETS[rule_set_id].get("criteria"):
        raise ValueError(f"Rule set '{rule_set_id}' defines no criteria; there is nothing to approve.")
    now = datetime.now(timezone.utc).isoformat()
    ap = approvals_path(approvals_file)
    approvals = load_approvals(ap)
    if action == "approve":
        approvals[rule_set_id] = {"active": True, "approved_by": actor, "approver_role": actor_role,
                                  "approved_at": now, "evidence_reference": evidence_reference, "notes": notes}
    else:
        rec = approvals.get(rule_set_id, {})
        approvals[rule_set_id] = dict(rec, active=False, revoked_by=actor, revoked_at=now)
    os.makedirs(os.path.dirname(os.path.abspath(ap)), exist_ok=True)
    with open(ap, "w", encoding="utf-8") as f:
        json.dump(approvals, f, indent=2, ensure_ascii=False)
    return _append_audit({"timestamp": now, "rule_set": rule_set_id, "action": action, "actor": actor,
                          "actor_role": actor_role, "evidence_reference": evidence_reference, "notes": notes},
                         audit_path(audit_file))

def rule_set_status(rule_set_id: str, approvals: Optional[dict] = None) -> dict:
    rs = RULE_SETS[rule_set_id]
    return {"id": rule_set_id, "title": rs["title"], "active": is_rule_set_active(rule_set_id, approvals),
            "enabled_by_default": rs["enabled_by_default"], "source": rs["source"],
            "evidence_levels": rs["evidence_levels"]}
