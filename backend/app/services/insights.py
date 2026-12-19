"""
Insights computation service.

IMPORTANT: `health_score` is a NON-CLINICAL, EXPERIMENTAL wellness indicator for the
Insights dashboard. It is NOT NEWS2, NOT a validated clinical score and must never be
used for triage. Its constants are arbitrary software choices, not clinical thresholds.
Formula: 100 - 5 x latest complete NEWS2 (so 0..20 maps to 100..0), +/-8 for the NEWS2
trend direction, + up to 10 for the share of original symptoms no longer reported,
clamped to 0-100. Visits scored only by the retired 0-100 risk score (legacy) are not used.
PHQ-9 and GAD-7 results are screening scores, not diagnoses.
"""
from typing import List, Optional

from app.services.deterioration import analyze_news2_trend

HEALTH_SCORE_LABEL = "Experimental wellness indicator - not a clinical score"
MENTAL_SCORE_MAX = {"PHQ9": 27, "GAD7": 21}


def compute_health_score(news2_history: List[Optional[int]], symptom_resolution_ratio: Optional[float] = None,
                         complete_flags: Optional[List[bool]] = None) -> Optional[int]:
    """news2_history: oldest first. complete_flags aligns with it; None entries / incomplete are skipped."""
    pts = []
    for i, s in enumerate(news2_history or []):
        ok = True if complete_flags is None else bool(complete_flags[i])
        if s is not None and ok:
            pts.append({"news2_score": s, "is_complete": True})
    if not pts:
        return None
    score = 100 - 5 * pts[-1]["news2_score"]
    if len(pts) >= 2:
        status = analyze_news2_trend(pts).get("status")
        if status == "FALLING": score += 8
        elif status == "RISING": score -= 8
    if symptom_resolution_ratio is not None:
        score += round(max(0.0, min(1.0, symptom_resolution_ratio)) * 10)
    return max(0, min(100, round(score)))


def health_score_label(score: Optional[int]) -> str:
    if score is None: return "No data"
    if score >= 85: return "Excellent"
    if score >= 70: return "Good"
    if score >= 50: return "Fair"
    return "Needs attention"


def build_personal_trends(timeline_points: List[dict]) -> List[dict]:
    """Compare the latest value with the previous one per metric. Only NEWS2, SpO2 and symptom count carry a
    'good/bad' direction; pulse and temperature are reported neutrally (higher/lower is not always worse)."""
    if len(timeline_points) < 2:
        return []
    latest, prev = timeline_points[-1], timeline_points[-2]

    def trend(key, better):  # better: "lower" | "higher" | None (neutral)
        a, b = prev.get(key), latest.get(key)
        if a is None or b is None:
            return None
        diff = b - a
        if abs(diff) < 0.01:
            return {"direction": "flat", "arrow": "→", "label": "Stable"}
        arrow = "↓" if diff < 0 else "↑"
        if better is None:
            return {"direction": "down" if diff < 0 else "up", "arrow": arrow, "label": "Lower" if diff < 0 else "Higher"}
        improved = (diff < 0) if better == "lower" else (diff > 0)
        return {"direction": "down" if diff < 0 else "up", "arrow": arrow, "label": "Improving" if improved else "Worsening"}

    metrics = [("NEWS2", "news2", "lower"), ("SpO2", "spo2", "higher"), ("Temperature", "temperature", None),
               ("Pulse", "pulse", None), ("Symptom Count", "symptom_count", "lower")]
    return [{"metric": m, **t} for m, k, b in metrics if (t := trend(k, b))]


def build_symptom_progress(latest_visit_symptoms: List[str], latest_followups: List[dict], persistence: dict) -> List[dict]:
    """Status per symptom. A symptom is 'Resolved' only if it is NOT currently present (it may have reappeared)."""
    if not latest_visit_symptoms:
        return []
    if not latest_followups:
        return [{"symptom": s.replace("_", " "), "status": "Reported", "icon": "🆕"} for s in latest_visit_symptoms]
    resolved_ever = set()
    for fu in latest_followups:
        resolved_ever.update(fu.get("symptoms_improved", []) or [])
    pers = {str(k).lower().replace(" ", "_"): v for k, v in (persistence or {}).items()}
    out = []
    for sym in latest_visit_symptoms:
        label, count = sym.replace("_", " "), pers.get(sym, 0)
        if count >= 3:   out.append({"symptom": label, "status": "Same", "icon": "➡"})
        elif count >= 1: out.append({"symptom": label, "status": "Mild", "icon": "⬇"})
        elif sym in resolved_ever: out.append({"symptom": label, "status": "Resolved", "icon": "✔"})
        else: out.append({"symptom": label, "status": "Improved", "icon": "⬇"})
    return out


def build_mental_wellness(latest_phq9: Optional[dict], latest_gad7: Optional[dict], latest_visit_lifestyle: Optional[dict]) -> dict:
    """Screening-based proxy only (PHQ-9 / GAD-7 screening scores are not diagnoses)."""
    if not latest_phq9 and not latest_gad7:
        return {"has_data": False}

    def pct(mh):
        if not mh: return None
        return round(100 - (mh["total_score"] / MENTAL_SCORE_MAX.get(mh["screening_type"], 27)) * 100)

    vals = [p for p in (pct(latest_phq9), pct(latest_gad7)) if p is not None]
    return {"has_data": True, "score": round(sum(vals) / len(vals)) if vals else None,
            "mood": (latest_phq9 or {}).get("severity"), "stress": (latest_gad7 or {}).get("severity"),
            "sleep": (latest_visit_lifestyle or {}).get("sleep_quality"),
            "label": "Screening-based indicator; PHQ-9 and GAD-7 are screening tools, not diagnoses."}


def build_recommended_actions(latest_visit: dict) -> List[str]:
    """Uses the triage result STORED at assessment time (which included free-text symptoms); never re-derives it."""
    if not latest_visit:
        return []
    t = latest_visit.get("triage_result") or {}
    actions = []
    if t.get("recommended_next_action"):
        actions.append(t["recommended_next_action"])
    else:
        actions.append("Seek medical advice if you are worried or your symptoms get worse.")
    actions.append("Continue monitoring vitals and symptoms")
    if t.get("clinician_review_required"):
        actions.append("Discuss this result with a clinician - it has not been clinician-reviewed")
    return actions
