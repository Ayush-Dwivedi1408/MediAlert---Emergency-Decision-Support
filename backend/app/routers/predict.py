from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.db.session import get_db
from app.models.visit import Visit
from app.models.patient import Patient
from app.models.alert import Alert
from app.models.followup import FollowUp
from app.models.mental_health import MentalHealthScreening
from app.models.admin import Admin
from app.auth_admin import get_current_admin
from app.services.patient_auth import get_current_patient, require_same_patient
from app.services.deterioration import analyze_news2_trend, compute_recovery_status
from app.services.prediction import summarize_health_record
from app.services.followup_intelligence import build_followup_intelligence, _try_compute_news2, _parse_systolic
from app.services.insights import (
    compute_health_score, health_score_label, build_personal_trends,
    build_symptom_progress, build_mental_wellness, build_recommended_actions,
)
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta

router = APIRouter()


# ─── ANALYTICS ────────────────────────────────────────────────────────────────
# These match client.js:  /data/analytics/overview  (router mounted at /data)

@router.get("/analytics/overview")
def get_analytics_overview(db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    total_patients = db.query(Patient).count()
    total_visits   = db.query(Visit).count()
    critical_cases = db.query(Visit).filter(Visit.triage_level == "P1").count()
    high_risk      = db.query(Visit).filter(Visit.triage_level == "P2").count()
    total_alerts   = db.query(Alert).count()

    triage_dist = {}
    for level in ["P1", "P2", "P3", "P4"]:
        triage_dist[level] = db.query(Visit).filter(Visit.triage_level == level).count()

    # LEGACY values (retired 0-100 risk score / P1-P4) cover only rows saved before the redesign.
    avg_risk = db.query(func.avg(Visit.risk_score)).scalar() or 0
    news2_dist = {}
    for cat in ["LOW", "LOW_MEDIUM", "MEDIUM", "HIGH"]:
        news2_dist[cat] = db.query(Visit).filter(Visit.scoring_version == "clinical_v2", Visit.news2_risk == cat).count()
    v2_total = db.query(Visit).filter(Visit.scoring_version == "clinical_v2").count()
    v2_incomplete = sum(1 for v in db.query(Visit).filter(Visit.scoring_version == "clinical_v2").all()
                        if not (v.news2_detail or {}).get("is_complete"))

    monthly = []
    for i in range(5, -1, -1):
        start = datetime.utcnow() - timedelta(days=30 * (i + 1))
        end   = datetime.utcnow() - timedelta(days=30 * i)
        count = db.query(Visit).filter(Visit.visit_date >= start, Visit.visit_date < end).count()
        monthly.append({"month": start.strftime("%b %Y"), "visits": count})

    all_visits = db.query(Visit).filter(Visit.predicted_diseases.isnot(None)).all()
    disease_counts = {}
    for v in all_visits:
        for d in (v.predicted_diseases or []):
            name = d.get("name", "") if isinstance(d, dict) else ""
            if name:
                disease_counts[name] = disease_counts.get(name, 0) + 1
    top_diseases = sorted(disease_counts.items(), key=lambda x: x[1], reverse=True)[:10]

    return {
        "summary": {
            "total_patients":  total_patients,
            "total_visits":    total_visits,
            "critical_cases":  critical_cases,
            "high_risk_cases": high_risk,
            "total_alerts":    total_alerts,
            "avg_risk_score":  round(avg_risk, 1),            # LEGACY - retired score, legacy rows only
            "clinical_v2_visits": v2_total,
            "clinical_v2_incomplete_news2": v2_incomplete,
        },
        "legacy_notice": "critical_cases, high_risk_cases, triage_distribution and avg_risk_score describe LEGACY (pre-redesign) rows only.",
        "news2_category_distribution": news2_dist,
        "triage_distribution": triage_dist,                  # LEGACY P1-P4 counts
        "monthly_visits":      monthly,
        "top_diseases": [{"name": d[0], "count": d[1]} for d in top_diseases],
    }


@router.get("/analytics/risk-distribution")
def get_risk_distribution(db: Session = Depends(get_db), admin: Admin = Depends(get_current_admin)):
    visits  = db.query(Visit).filter(Visit.risk_score.isnot(None)).all()
    buckets = {"0-25": 0, "26-50": 0, "51-75": 0, "76-100": 0}
    for v in visits:
        if   v.risk_score <= 25:  buckets["0-25"]   += 1
        elif v.risk_score <= 50:  buckets["26-50"]  += 1
        elif v.risk_score <= 75:  buckets["51-75"]  += 1
        else:                     buckets["76-100"] += 1
    return {"distribution": buckets, "legacy": True,
            "note": "Legacy 0-100 risk score (retired). Counts cover rows saved before the clinical scoring redesign only."}


# ─── FOLLOW-UP ────────────────────────────────────────────────────────────────
# These match client.js:  /data/followup  and  /data/followup/visit/{id}

class FollowUpCreate(BaseModel):
    patient_id: str
    original_visit_id: int
    day_number: int
    current_symptoms: List[str]
    current_risk_score: Optional[float] = None   # DEPRECATED and ignored: the client-side risk estimate was retired
    notes: Optional[str] = ""
    pulse: Optional[float] = None
    spo2: Optional[float] = None
    temperature: Optional[float] = None
    blood_pressure: Optional[str] = None
    respiratory_rate: Optional[float] = None
    supplemental_oxygen: Optional[bool] = None
    consciousness: Optional[str] = None
    new_confusion: Optional[bool] = None


@router.post("/followup")
def create_followup(data: FollowUpCreate, db: Session = Depends(get_db), current: Patient = Depends(get_current_patient)):
    require_same_patient((data.patient_id or "").strip().upper(), current)
    original          = db.query(Visit).filter(Visit.id == data.original_visit_id).first()
    if original and original.patient_id != current.id:
        raise HTTPException(status_code=404, detail="Visit not found")
    original_symptoms = original.symptoms if original else []

    # NEWS2 is computed on the SERVER from the submitted vitals (never trusted from the client).
    patient_row = db.query(Patient).filter(Patient.id == data.patient_id).first()
    orig_detail = (original.news2_detail or {}) if original else {}
    n2 = _try_compute_news2(
        {"pulse": data.pulse, "spo2": data.spo2, "temperature": data.temperature,
         "respiratory_rate": data.respiratory_rate, "blood_pressure": data.blood_pressure},
        age=patient_row.age if patient_row else None, supplemental_oxygen=data.supplemental_oxygen,
        consciousness=data.consciousness, new_confusion=data.new_confusion,
        pregnancy_status=orig_detail.get("pregnancy_status"))
    # Only compare totals when BOTH are complete; otherwise the symptom lists alone describe change.
    both_complete = bool(n2 and n2.get("is_complete") and orig_detail.get("is_complete"))
    recovery = compute_recovery_status(
        original_news2=original.news2_score if (original and both_complete) else None,
        current_news2=n2["news2_score"] if both_complete else None,
        original_symptoms=original_symptoms,
        current_symptoms=data.current_symptoms,
    )

    followup = FollowUp(
        patient_id=data.patient_id,
        original_visit_id=data.original_visit_id,
        day_number=data.day_number,
        symptoms_improved=recovery["symptoms_resolved"],
        symptoms_worsened=recovery["symptoms_new"],
        symptoms_new=recovery["symptoms_new"],
        current_risk_score=None,                 # retired; never written
        news2_score=n2["news2_score"] if n2 else None,
        news2_detail=n2,
        scoring_version="clinical_v2",
        notes=data.notes or "",
        recovery_status=recovery["status"],
        pulse=data.pulse,
        spo2=data.spo2,
        temperature=data.temperature,
        blood_pressure=data.blood_pressure,
        respiratory_rate=data.respiratory_rate,
    )
    db.add(followup)
    db.commit()
    db.refresh(followup)

    # Immediate intelligence preview so the UI doesn't need a second round trip
    all_followups = (
        db.query(FollowUp)
        .filter(FollowUp.original_visit_id == data.original_visit_id)
        .order_by(FollowUp.day_number)
        .all()
    )
    intelligence = build_followup_intelligence(original, all_followups, age=patient_row.age if patient_row else None) if original else None
    latest_analysis = intelligence["followups"][-1] if intelligence and intelligence["followups"] else None

    return {
        "followup_id":       followup.id,
        "recovery_status":   recovery["status"],
        "recovery_message":  recovery["message"],
        "symptoms_resolved": recovery["symptoms_resolved"],
        "symptoms_new":      recovery["symptoms_new"],
        "news2":             n2,
        "day_number":        data.day_number,
        "original_visit_id": data.original_visit_id,
        "change_summary":    latest_analysis["change_summary"] if latest_analysis else None,
        "escalation":        latest_analysis["escalation"] if latest_analysis else [],
        "retriage":          latest_analysis["retriage"] if latest_analysis else {"triggered": False, "reasons": []},
        "next_checkin":      intelligence["next_checkin"] if intelligence else None,
    }


@router.get("/followup/visit/{visit_id}")
def get_followups_for_visit(visit_id: int, db: Session = Depends(get_db), current: Patient = Depends(get_current_patient)):
    visit = db.query(Visit).filter(Visit.id == visit_id).first()
    if not visit or visit.patient_id != current.id:
        raise HTTPException(status_code=404, detail="Visit not found")
    followups = (
        db.query(FollowUp)
        .filter(FollowUp.original_visit_id == visit_id)
        .order_by(FollowUp.day_number)
        .all()
    )
    return {"followups": [
        {
            "id":                 f.id,
            "day_number":         f.day_number,
            "recovery_status":    f.recovery_status,
            "symptoms_improved":  f.symptoms_improved or [],
            "symptoms_worsened":  f.symptoms_worsened or [],
            "symptoms_new":       f.symptoms_new or [],
            "current_risk_score": f.current_risk_score,    # LEGACY (retired) - null for new check-ins
            "news2_score":        f.news2_score,
            "news2_detail":       f.news2_detail,
            "scoring_version":    f.scoring_version or ("legacy_v1" if f.current_risk_score is not None else None),
            "notes":              f.notes or "",
            "followup_date":      f.followup_date.isoformat() if f.followup_date else None,
            "pulse":              f.pulse,
            "spo2":               f.spo2,
            "temperature":        f.temperature,
            "blood_pressure":     f.blood_pressure,
            "respiratory_rate":   f.respiratory_rate,
        }
        for f in followups
    ]}


@router.get("/followup/visit/{visit_id}/intelligence")
def get_followup_intelligence(visit_id: int, db: Session = Depends(get_db), current: Patient = Depends(get_current_patient)):
    visit = db.query(Visit).filter(Visit.id == visit_id).first()
    if not visit or visit.patient_id != current.id:
        raise HTTPException(status_code=404, detail="Visit not found")
    followups = (
        db.query(FollowUp)
        .filter(FollowUp.original_visit_id == visit_id)
        .order_by(FollowUp.day_number)
        .all()
    )
    owner = db.query(Patient).filter(Patient.id == visit.patient_id).first()
    return build_followup_intelligence(visit, followups, age=owner.age if owner else None)


@router.get("/deterioration/{patient_id}")
def get_deterioration(patient_id: str, db: Session = Depends(get_db), current: Patient = Depends(get_current_patient)):
    require_same_patient((patient_id or "").strip().upper(), current)
    visits = (
        db.query(Visit)
        .filter(Visit.patient_id == patient_id, Visit.scoring_version == "clinical_v2")
        .order_by(Visit.visit_date)
        .all()
    )
    obs = [{"news2_score": v.news2_score, "is_complete": bool((v.news2_detail or {}).get("is_complete")),
            "single_parameter_escalation": bool((v.news2_detail or {}).get("single_parameter_escalation")),
            "timestamp": v.visit_date.isoformat() if v.visit_date else None} for v in visits]
    return analyze_news2_trend(obs)


# ─── INSIGHTS ─────────────────────────────────────────────────────────────────
# Aggregates everything the new patient-facing Insights page needs into one
# call: AI Clinical Summary, Health Score, Recovery Timeline (moved from
# History), Personal Health Trends, Symptom Progress, Mental Wellness proxy,
# Visit Statistics, and Follow-up Tracker with recomputed recommended actions.

@router.get("/insights/{patient_id}")
async def get_insights(patient_id: str, db: Session = Depends(get_db), current: Patient = Depends(get_current_patient)):
    require_same_patient((patient_id or "").strip().upper(), current)
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    visits = db.query(Visit).filter(Visit.patient_id == patient_id).order_by(Visit.visit_date.asc()).all()
    if not visits:
        return {"has_data": False}

    # Follow-ups per visit, ORM objects kept for date math, dicts for computation
    followups_orm = {}
    followups_by_visit = {}
    for v in visits:
        fups = db.query(FollowUp).filter(FollowUp.original_visit_id == v.id).order_by(FollowUp.day_number).all()
        followups_orm[v.id] = fups
        followups_by_visit[v.id] = [
            {
                "day_number": f.day_number,
                "recovery_status": f.recovery_status,
                "current_risk_score": f.current_risk_score,
                "news2_score": f.news2_score,
                "news2_complete": bool((f.news2_detail or {}).get("is_complete")),
                "scoring_version": f.scoring_version,
                "symptoms_improved": f.symptoms_improved or [],
                "symptoms_worsened": f.symptoms_worsened or [],
                "followup_date": f.followup_date.isoformat() if f.followup_date else None,
                "pulse": f.pulse, "spo2": f.spo2, "temperature": f.temperature,
            }
            for f in fups
        ]

    # ── Recovery Timeline (moved here from History) ──────────────────────────
    timeline_points = []
    for i, v in enumerate(visits):
        v2 = v.scoring_version == "clinical_v2"
        # NEW and LEGACY scores are never put in the same series: legacy visits carry no NEWS2 point.
        timeline_points.append({
            "label": f"V{i+1}",
            "legacy_risk": None if v2 else v.risk_score,
            "news2": v.news2_score if (v2 and (v.news2_detail or {}).get("is_complete")) else None,   # incomplete scores are never plotted or trended
            "news2_complete": bool((v.news2_detail or {}).get("is_complete")) if v2 else None,
            "scoring_version": v.scoring_version or ("legacy_v1" if v.risk_score is not None else None),
            "spo2": v.spo2, "pulse": v.pulse, "temperature": v.temperature,
            "symptom_count": len(v.symptoms or []),
            "date": v.visit_date.isoformat() if v.visit_date else None,
        })
        for fu in followups_by_visit.get(v.id, []):
            timeline_points.append({
                "label": f"V{i+1} Day {fu['day_number']}",
                "legacy_risk": fu["current_risk_score"] if fu.get("scoring_version") != "clinical_v2" else None,
                "news2": fu["news2_score"] if (fu.get("scoring_version") == "clinical_v2" and fu.get("news2_complete")) else None,
                "news2_complete": fu.get("news2_complete") if fu.get("scoring_version") == "clinical_v2" else None,
                "scoring_version": fu.get("scoring_version"),
                "spo2": fu["spo2"], "pulse": fu["pulse"], "temperature": fu["temperature"],
                "symptom_count": None,
                "date": fu["followup_date"],
            })
    timeline_points = [p for p in timeline_points if p["date"]]
    timeline_points.sort(key=lambda p: p["date"])

    # ── Health Score ───────────────────────────────────────────────────────
    v2_visits    = [v for v in visits if v.scoring_version == "clinical_v2"]
    legacy_risks = [v.risk_score for v in visits if v.scoring_version != "clinical_v2" and v.risk_score is not None]
    news2_hist   = [v.news2_score for v in v2_visits]
    news2_ok     = [bool((v.news2_detail or {}).get("is_complete")) for v in v2_visits]
    latest_visit = visits[-1]
    latest_fus   = followups_by_visit.get(latest_visit.id, [])

    resolution_ratio = None
    if latest_fus:
        last_fu = latest_fus[-1]
        total_orig = len(latest_visit.symptoms or []) or 1
        resolution_ratio = len(last_fu["symptoms_improved"]) / total_orig

    health_score = compute_health_score(news2_hist, resolution_ratio, news2_ok)
    prev_score   = compute_health_score(news2_hist[:-1], None, news2_ok[:-1]) if len(news2_hist) >= 2 else None
    delta        = (health_score - prev_score) if (health_score is not None and prev_score is not None) else None

    # ── Personal Trends ────────────────────────────────────────────────────
    trends = build_personal_trends(timeline_points)

    # ── Symptom Progress (based on latest visit + its follow-ups) ────────────
    intelligence = build_followup_intelligence(latest_visit, followups_orm.get(latest_visit.id, []), age=patient.age)
    persistence  = (intelligence or {}).get("symptom_persistence", {})
    symptom_progress = build_symptom_progress(latest_visit.symptoms or [], latest_fus, persistence)

    # ── Mental Wellness (proxy from PHQ-9/GAD-7 + latest lifestyle.sleep_quality) ─
    latest_phq9 = (
        db.query(MentalHealthScreening)
        .filter(MentalHealthScreening.patient_id == patient_id, MentalHealthScreening.screening_type == "PHQ9")
        .order_by(MentalHealthScreening.screened_at.desc()).first()
    )
    latest_gad7 = (
        db.query(MentalHealthScreening)
        .filter(MentalHealthScreening.patient_id == patient_id, MentalHealthScreening.screening_type == "GAD7")
        .order_by(MentalHealthScreening.screened_at.desc()).first()
    )
    def _mh(row):
        return {"screening_type": row.screening_type, "total_score": row.total_score, "severity": row.severity} if row else None

    mental_wellness = build_mental_wellness(_mh(latest_phq9), _mh(latest_gad7), getattr(latest_visit, "lifestyle", None))

    # ── Visit Statistics ───────────────────────────────────────────────────
    complete_news2 = [s for s, ok in zip(news2_hist, news2_ok) if ok and s is not None]
    visit_stats = {
        "total_assessments": len(visits),
        "clinical_v2_assessments": len(v2_visits),
        "legacy_assessments": len(visits) - len(v2_visits),
        "latest_news2": news2_hist[-1] if news2_hist else None,
        "latest_news2_complete": bool(news2_ok[-1]) if news2_ok else None,
        "highest_complete_news2": max(complete_news2) if complete_news2 else None,
        # LEGACY (retired risk score) - shown separately and labelled in the UI
        "legacy_avg_risk_score": round(sum(legacy_risks) / len(legacy_risks), 1) if legacy_risks else None,
        "legacy_highest_risk": round(max(legacy_risks), 1) if legacy_risks else None,
    }

    # ── Follow-up Tracker ──────────────────────────────────────────────────
    completed_followups = sum(len(v) for v in followups_by_visit.values())
    next_checkin = (intelligence or {}).get("next_checkin")

    next_visit_date = None
    if next_checkin and isinstance(next_checkin, dict) and "days" in next_checkin:
        last_event_date = followups_orm[latest_visit.id][-1].followup_date if followups_orm.get(latest_visit.id) else latest_visit.visit_date
        if last_event_date:
            next_visit_date = (last_event_date + timedelta(days=next_checkin["days"])).isoformat()

    recommended_actions = build_recommended_actions({
        "triage_result": latest_visit.triage_result if latest_visit.scoring_version == "clinical_v2" else None,
    })

    # ── AI Clinical Summary ────────────────────────────────────────────────
    visit_dicts = [
        {
            "visit_date": str(v.visit_date),
            "scoring_version": v.scoring_version or ("legacy_v1" if v.risk_score is not None else None),
            "triage_category": v.triage_category,
            "clinical_concern": (v.triage_result or {}).get("clinical_concern"),
            "news2_complete": bool((v.news2_detail or {}).get("is_complete")),
            "symptoms": v.symptoms or [],
            "predicted_diseases": v.predicted_diseases or [],
            "spo2": v.spo2, "pulse": v.pulse, "temperature": v.temperature,
            "blood_pressure": v.blood_pressure, "respiratory_rate": v.respiratory_rate,
            "news2_score": v.news2_score,
        }
        for v in visits
    ]
    patient_data = {
        "blood_group": patient.blood_group or "", "allergies": patient.allergies or "None",
        "known_conditions": patient.known_conditions or "None", "current_medications": patient.current_medications or "None",
    }
    mh_screenings = [
        {"screening_type": mh.screening_type, "total_score": mh.total_score, "severity": mh.severity,
         "screened_at": mh.screened_at.isoformat() if mh.screened_at else None, "crisis_flag": bool(mh.crisis_flag)}
        for mh in db.query(MentalHealthScreening).filter(MentalHealthScreening.patient_id == patient_id)
            .order_by(MentalHealthScreening.screened_at.desc()).all()
    ]
    ai_summary = await summarize_health_record(
        visits=visit_dicts, patient_name=patient.name, patient_data=patient_data,
        followups_by_visit={v.id: followups_by_visit[v.id] for v in visits},
        mental_health_screenings=mh_screenings,
    )

    return {
        "has_data": True,
        "ai_clinical_summary": ai_summary,
        "health_score": {"score": health_score, "label": health_score_label(health_score), "delta": delta,
                         "disclaimer": "Experimental wellness indicator - not a clinical score and not used for triage."},
        "recovery_timeline": timeline_points,
        "personal_trends": trends,
        "symptom_progress": symptom_progress,
        "mental_wellness": mental_wellness,
        "visit_stats": visit_stats,
        "followup_tracker": {
            "completed": completed_followups,
            "pending": 1 if next_checkin else 0,
            "next_visit_date": next_visit_date,
            "recommended_actions": recommended_actions,
        },
    }
