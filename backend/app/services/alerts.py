"""
Alert generation.

Alerts are derived from the NEWS2 result and the triage result instead of a separate
set of hard-coded vital thresholds (the previous rules used boundaries that disagreed
with NEWS2 and had no cited source). Alert severity mirrors the RCP response level
(HIGH / MEDIUM) - it is a notification label, not a triage category.
"""
from typing import List, Optional

PARAM_TITLES = {"respiratory_rate": "Breathing rate", "spo2": "Oxygen saturation", "systolic_bp": "Systolic blood pressure",
                "pulse": "Pulse", "consciousness": "Level of consciousness", "temperature": "Temperature"}


def build_alert_specs(news2: Optional[dict], triage: Optional[dict] = None) -> List[dict]:
    specs: List[dict] = []
    news2 = news2 or {}
    cat, score = news2.get("aggregate_category"), news2.get("news2_score")
    suffix = " (incomplete score - true value may be higher)" if news2.get("score_status") == "INCOMPLETE" else ""
    if cat == "HIGH":
        specs.append({"alert_type": "NEWS2_HIGH", "severity": "HIGH", "title": "NEWS2 in the high range",
                      "message": f"NEWS2 total is {score}{suffix}. RCP guidance treats a total of 7 or more as high clinical risk needing emergency assessment in hospital. Seek urgent medical care.",
                      "value": score, "threshold": 7})
    elif cat == "MEDIUM":
        specs.append({"alert_type": "NEWS2_MEDIUM", "severity": "MEDIUM", "title": "NEWS2 in the medium range",
                      "message": f"NEWS2 total is {score}{suffix}. RCP guidance treats a total of 5-6 as needing urgent clinician assessment.",
                      "value": score, "threshold": 5})
    if news2.get("single_parameter_escalation"):
        for p, s in (news2.get("parameter_scores") or {}).items():
            if s == 3 and p != "supplemental_oxygen":
                specs.append({"alert_type": f"NEWS2_SINGLE_{p.upper()}", "severity": "MEDIUM",
                              "title": f"{PARAM_TITLES.get(p, p)} scores 3 on NEWS2",
                              "message": f"{PARAM_TITLES.get(p, p)} scored 3 (a single-parameter trigger in RCP NEWS2). Urgent clinician review is advised.",
                              "value": (news2.get("parameter_values") or {}).get(p) if not isinstance((news2.get("parameter_values") or {}).get(p), bool) else None,
                              "threshold": 3})
    for w in (triage or {}).get("contributing_symptoms", []):
        if w.get("legacy_level") == "CRITICAL":
            specs.append({"alert_type": "WARNING_SIGN_" + w["symptom"].upper(), "severity": "HIGH",
                          "title": "Warning sign reported: " + w["symptom"].replace("_", " "),
                          "message": w["concern"] + ". This is a precautionary, unvalidated warning sign - seek urgent medical assessment.",
                          "value": None, "threshold": None})
    return specs


def generate_alerts(db, patient_id: str, visit_id: int, news2: Optional[dict] = None, triage: Optional[dict] = None):
    from app.models.alert import Alert  # imported lazily so the pure functions stay importable without a DB
    created = []
    for s in build_alert_specs(news2, triage):
        a = Alert(patient_id=patient_id, visit_id=visit_id, alert_type=s["alert_type"], severity=s["severity"],
                  title=s["title"], message=s["message"], value=s["value"], threshold=s["threshold"])
        db.add(a)
        created.append(a)
    if created:
        db.commit()
        for a in created:
            db.refresh(a)
    return created


def get_unread_count(db, patient_id: str) -> int:
    from app.models.alert import Alert
    return db.query(Alert).filter(Alert.patient_id == patient_id, Alert.is_read == False).count()  # noqa: E712


def mark_all_read(db, patient_id: str):
    from app.models.alert import Alert
    db.query(Alert).filter(Alert.patient_id == patient_id, Alert.is_read == False).update({"is_read": True})  # noqa: E712
    db.commit()


def get_patient_alerts(db, patient_id: str, unread_only: bool = False):
    from app.models.alert import Alert
    q = db.query(Alert).filter(Alert.patient_id == patient_id)
    if unread_only:
        q = q.filter(Alert.is_read == False)  # noqa: E712
    return q.order_by(Alert.created_at.desc()).all()
