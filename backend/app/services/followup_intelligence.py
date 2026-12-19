"""
Follow-Up Intelligence Engine
------------------------------
Turns raw FollowUp rows into the longitudinal-monitoring features:
  1. Change Summary          - what changed since the previous check-in
  2. Symptom Persistence     - how many consecutive check-ins a symptom has lasted
  3. New Symptom Escalation  - flags high-concern new symptoms
  4. Smart Re-Triage Trigger - decides if a full AI re-triage should fire
  5. Clinical Event Timeline - flat, chronological list of notable events
  6. Next Check-in Recommendation + Overdue status (for the UI banner)

No new DB columns are needed beyond the vitals columns added to FollowUp --
everything else is computed on the fly from existing rows.
"""
from datetime import datetime, timedelta
from app.services.news2 import compute_news2
from app.services.clinical_rules import RED_FLAG_REGISTER

# Previously this set held symptom names that do not exist in the app's symptom list
# (e.g. "confusion", "seizure", "blue_lips"), so those escalations could never fire.
# It now uses the warning-sign register (unvalidated, precautionary - see clinical_rules.py).
HIGH_CONCERN_SYMPTOMS = {k for k, v in RED_FLAG_REGISTER.items() if v["legacy_level"] in ("CRITICAL", "HIGH")}

def _fmt(s):
    return s.replace("_", " ").strip().capitalize()

def _parse_systolic(bp):
    if not bp:
        return None
    try:
        return float(str(bp).split("/")[0])
    except Exception:
        return None

def _try_compute_news2(vitals, age=None, supplemental_oxygen=None, consciousness=None, new_confusion=None, pregnancy_status=None):
    """Full NEWS2 result (or None if no vitals at all). Oxygen / consciousness are only known for the
    initial visit; follow-up check-ins do not collect them, so those NEWS2 values are INCOMPLETE."""
    if not any(vitals.get(k) is not None for k in ("pulse", "spo2", "temperature", "respiratory_rate", "blood_pressure")):
        return None
    try:
        return compute_news2(
            respiratory_rate=vitals.get("respiratory_rate"), spo2=vitals.get("spo2"),
            temperature=vitals.get("temperature"), pulse=vitals.get("pulse"),
            systolic_bp=_parse_systolic(vitals.get("blood_pressure")),
            supplemental_oxygen=supplemental_oxygen, consciousness=consciousness,
            new_confusion=new_confusion, age=age, pregnancy_status=pregnancy_status)
    except Exception:
        return None


def comparable_news2_delta(prev, curr):
    """Change in NEWS2 computed ONLY over parameters scored in both observations, so a missing
    parameter is never treated as 0. Returns None when nothing is comparable."""
    if not prev or not curr:
        return None
    a, b = prev.get("parameter_scores") or {}, curr.get("parameter_scores") or {}
    shared = [p for p in a if a.get(p) is not None and b.get(p) is not None]
    if not shared:
        return None
    return sum(b[p] - a[p] for p in shared)

def _vitals_delta(prev, curr):
    deltas = []
    checks = [
        ("spo2", "SpO2", "%", 1),
        ("pulse", "Pulse", " bpm", 5),
        ("temperature", "Temperature", "F", 0.5),
        ("respiratory_rate", "Resp. rate", "/min", 2),
    ]
    for key, label, unit, threshold in checks:
        pv, cv = prev.get(key), curr.get(key)
        if pv is None or cv is None:
            continue
        diff = cv - pv
        if abs(diff) < threshold:
            continue
        arrow = "up" if diff > 0 else "down"
        deltas.append(f"{label} {arrow} {pv}{unit} -> {cv}{unit}")
    return deltas

def _build_change_summary(prev_n2, curr_n2, resolved, persisting, new, vitals_delta):
    lines = []
    news2_change = None
    delta = comparable_news2_delta(prev_n2, curr_n2)
    if delta is not None:
        pt, ct = prev_n2.get("news2_score"), curr_n2.get("news2_score")
        news2_change = {"from": pt, "to": ct, "comparable_delta": delta, "unchanged": delta == 0,
                        "basis": "parameters recorded in both observations only",
                        "either_incomplete": not (prev_n2.get("is_complete") and curr_n2.get("is_complete"))}
        if delta == 0:
            lines.append(f"NEWS2 unchanged on comparable parameters (total {ct})")
        else:
            lines.append(f"NEWS2 {'higher' if delta > 0 else 'lower'} on comparable parameters ({pt} -> {ct})")

    for sym in resolved:
        lines.append(f"{_fmt(sym)} resolved")
    for sym in persisting:
        lines.append(f"{_fmt(sym)} persists")
    for sym in new:
        lines.append(f"New symptom: {_fmt(sym)}")
    lines.extend(vitals_delta)

    return {
        "news2_change": news2_change,
        "resolved": sorted(resolved),
        "persisting": sorted(persisting),
        "new": sorted(new),
        "vitals_delta": vitals_delta,
        "narrative": ". ".join(lines) + "." if lines else "No significant change since last check-in.",
    }

def _detect_escalation(new_symptoms):
    flags = []
    for sym in new_symptoms:
        if sym in HIGH_CONCERN_SYMPTOMS:
            flags.append({"symptom": sym, "message": f"{_fmt(sym)} was not reported in the initial visit."})
    return flags

def _should_retrigger(prev_n2, curr_n2, escalation, persisting_count):
    """Re-review prompts. Guideline-referenced: RCP NEWS2 thresholds. Software heuristics (NOT validated):
    NEWS2 higher than before, new warning-sign symptom, 3+ symptoms persisting."""
    reasons = []
    delta = comparable_news2_delta(prev_n2, curr_n2)
    if curr_n2 and curr_n2.get("aggregate_category") == "HIGH":
        reasons.append(f"NEWS2 total {curr_n2['news2_score']} is in the RCP high range (7 or more)")
    elif curr_n2 and curr_n2.get("aggregate_category") == "MEDIUM":
        reasons.append(f"NEWS2 total {curr_n2['news2_score']} is in the RCP medium range (5-6)")
    elif curr_n2 and curr_n2.get("single_parameter_escalation"):
        reasons.append("A single NEWS2 parameter scores 3 (RCP single-parameter threshold)")
    if delta is not None and delta > 0:
        reasons.append(f"NEWS2 higher on comparable parameters (+{delta})")
    for flag in escalation:
        reasons.append(f"New warning-sign symptom: {_fmt(flag['symptom'])}")
    if persisting_count >= 3:
        reasons.append(f"{persisting_count} symptoms remain unresolved")
    return {"triggered": len(reasons) > 0, "reasons": reasons,
            "note": "Prompt for clinician review; not a diagnosis. Heuristic parts are not clinically validated."}

def _recommend_next_checkin(recovery_status, persisting_count, retriage_triggered):
    if retriage_triggered:
        return {"days": 0, "message": "Immediate reassessment recommended", "urgent": True}
    if recovery_status == "WORSENING":
        return {"days": 1, "message": "Condition worsening -- check in again tomorrow", "urgent": True}
    if recovery_status == "IMPROVING" and persisting_count == 0:
        return {"days": 7, "message": "Recovering well -- next check-in in a week", "urgent": False}
    if recovery_status == "IMPROVING":
        return {"days": 5, "message": "Improving, but some symptoms persist -- check in again soon", "urgent": False}
    if recovery_status == "STABLE" and persisting_count > 0:
        return {"days": 3, "message": "Symptoms persist without improvement -- recheck in 3 days", "urgent": False}
    return {"days": 3, "message": "Routine check-in recommended", "urgent": False}

def _compute_overdue(last_date, recommended_days, now=None):
    now = now or datetime.utcnow()
    if not last_date:
        return {"overdue": False, "due_date": None, "overdue_by_days": 0}
    if isinstance(last_date, str):
        try:
            last_date = datetime.fromisoformat(last_date)
        except Exception:
            return {"overdue": False, "due_date": None, "overdue_by_days": 0}
    due_date = last_date + timedelta(days=recommended_days)
    overdue_by = (now - due_date).days
    return {
        "overdue": overdue_by > 0,
        "due_date": due_date.isoformat(),
        "overdue_by_days": max(0, overdue_by),
    }

def _symptom_persistence(symptom_sets):
    if not symptom_sets:
        return {}
    latest = symptom_sets[-1]
    counts = {}
    for sym in latest:
        count = 0
        for s in reversed(symptom_sets):
            if sym in s:
                count += 1
            else:
                break
        counts[sym] = count
    return counts

def build_followup_intelligence(visit, followups, age=None):
    """Main orchestrator -- call this from the router."""
    vitals0 = {
        "pulse": visit.pulse, "spo2": visit.spo2, "temperature": visit.temperature,
        "blood_pressure": visit.blood_pressure, "respiratory_rate": visit.respiratory_rate,
    }
    symptom_sets = [set(visit.symptoms or [])]
    detail = getattr(visit, "news2_detail", None) or {}
    pv = detail.get("parameter_values") or {}
    # The initial visit's stored NEWS2 (with oxygen / consciousness / pregnancy as entered) is the baseline.
    n2_0 = detail if detail.get("score_status") else _try_compute_news2(vitals0, age=age)
    states = [{
        "day": 0, "date": visit.visit_date, "n2": n2_0,
        "news2": (n2_0 or {}).get("news2_score"), "vitals": vitals0, "symptoms": symptom_sets[0],
    }]

    per_followup = []
    timeline = [{
        "day": 0, "date": visit.visit_date.isoformat() if visit.visit_date else None,
        "label": "Initial assessment",
        "detail": ("NEWS2 " + str((n2_0 or {}).get("news2_score")) + (" (incomplete)" if n2_0 and not n2_0.get("is_complete") else "")) if n2_0 and n2_0.get("news2_score") is not None else "NEWS2 not available",
    }]

    running_symptoms = set(symptom_sets[0])

    for f in followups:
        prev_state = states[-1]
        resolved = set(f.symptoms_improved or [])
        new = set(f.symptoms_new or [])
        persisting = running_symptoms - resolved
        running_symptoms = persisting | new
        symptom_sets.append(set(running_symptoms))

        curr_vitals = {
            "pulse": f.pulse, "spo2": f.spo2, "temperature": f.temperature,
            "blood_pressure": f.blood_pressure, "respiratory_rate": f.respiratory_rate,
        }
        n2_now = _try_compute_news2(curr_vitals, age=age, pregnancy_status=detail.get("pregnancy_status"))
        news2_now = (n2_now or {}).get("news2_score")
        vitals_delta = _vitals_delta(prev_state["vitals"], curr_vitals)

        change_summary = _build_change_summary(prev_state["n2"], n2_now, resolved, persisting, new, vitals_delta)
        escalation = _detect_escalation(new)
        retriage = _should_retrigger(prev_state["n2"], n2_now, escalation, len(persisting))

        followup_date = f.followup_date.isoformat() if f.followup_date else None
        per_followup.append({
            "followup_id": f.id,
            "day_number": f.day_number,
            "followup_date": followup_date,
            "recovery_status": f.recovery_status,
            "news2": news2_now,
            "news2_complete": bool(n2_now and n2_now.get("is_complete")),
            "legacy_risk_score": f.current_risk_score,
            "vitals": curr_vitals,
            "change_summary": change_summary,
            "escalation": escalation,
            "retriage": retriage,
        })

        for sym in resolved:
            timeline.append({"day": f.day_number, "date": followup_date, "label": f"{_fmt(sym)} resolved", "detail": None})
        nc = change_summary["news2_change"]
        if nc and nc["comparable_delta"]:
            timeline.append({"day": f.day_number, "date": followup_date, "label": f"NEWS2 {'higher' if nc['comparable_delta'] > 0 else 'lower'} {nc['from']} -> {nc['to']}", "detail": "comparable parameters only"})
        for sym in new:
            timeline.append({"day": f.day_number, "date": followup_date, "label": f"New symptom: {_fmt(sym)}", "detail": None})
        if retriage["triggered"]:
            timeline.append({"day": f.day_number, "date": followup_date, "label": "Re-review prompt triggered", "detail": "; ".join(retriage["reasons"])})

        states.append({
            "day": f.day_number, "date": f.followup_date, "n2": n2_now,
            "news2": news2_now, "vitals": curr_vitals, "symptoms": running_symptoms,
        })

    persistence = _symptom_persistence(symptom_sets)

    last_followup = followups[-1] if followups else None
    last_state = states[-1]
    next_checkin = _recommend_next_checkin(
        recovery_status=last_followup.recovery_status if last_followup else "STABLE",
        persisting_count=len(last_state["symptoms"]),
        retriage_triggered=per_followup[-1]["retriage"]["triggered"] if per_followup else False,
    )
    overdue = _compute_overdue(last_state["date"], next_checkin["days"])
    if overdue["overdue"]:
        timeline.append({
            "day": (last_followup.day_number if last_followup else 0) + overdue["overdue_by_days"],
            "date": None, "label": "Follow-up overdue",
            "detail": f"{overdue['overdue_by_days']} day(s) past recommended check-in",
        })

    timeline.sort(key=lambda e: e["day"])

    return {
        "visit_id": visit.id,
        "timeline": timeline,
        "symptom_persistence": {_fmt(k): v for k, v in persistence.items()},
        "followups": per_followup,
        "next_checkin": next_checkin,
        "overdue": overdue,
    }
