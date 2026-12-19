"""
EXPERIMENTAL deterioration trend indicator.

NOT a clinical early-warning system, NOT validated, NOT a probability or a prediction,
and NEVER the sole basis for triage. It describes how successive NEWS2 totals changed.
The only guideline-referenced element is whether the latest score crossed an RCP
NEWS2 threshold (aggregate >=5, >=7, or a single parameter of 3).

Evidence levels: guideline_referenced = threshold crossing only; software_tested = yes;
clinician_reviewed = NO; prospectively_validated = NO.
"""
from datetime import datetime
from typing import List, Optional

INDICATOR_NAME = "Experimental deterioration trend indicator"
CAVEATS = [
    "Experimental indicator: not clinically validated and not a prediction or probability.",
    "It must not be used on its own to decide triage or treatment.",
    "Only complete NEWS2 observations are compared.",
]
LEGACY_NOTE = "Rows scored by the earlier 0-100 risk score are legacy data and are not compared with NEWS2."


def _ts(v):
    if isinstance(v, datetime):
        return v
    if isinstance(v, str):
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _crossed(prev: dict, cur: dict) -> List[str]:
    out = []
    ps, cs = prev["news2_score"], cur["news2_score"]
    if cs >= 7 > ps: out.append("aggregate score reached 7 or more (RCP high threshold)")
    elif cs >= 5 > ps: out.append("aggregate score reached 5 or more (RCP medium threshold)")
    if cur.get("single_parameter_escalation") and not prev.get("single_parameter_escalation"):
        out.append("a single parameter now scores 3 (RCP single-parameter threshold)")
    return out


def analyze_news2_trend(observations: List[dict]) -> dict:
    """
    observations: oldest first; each {news2_score:int|None, is_complete:bool,
                  single_parameter_escalation:bool, timestamp:iso|datetime|None}
    """
    base = {"indicator_name": INDICATOR_NAME, "experimental": True, "is_probability": False,
            "sole_triage_determinant": False, "caveats": list(CAVEATS)}
    obs = observations or []
    usable = [o for o in obs if o.get("news2_score") is not None and o.get("is_complete")]
    excluded = len(obs) - len(usable)
    base["observations_total"] = len(obs)
    base["observations_used"] = len(usable)
    base["incomplete_observations_excluded"] = excluded

    if len(usable) < 2:
        why = ("No observations available." if not obs else
               "At least two complete NEWS2 observations are needed to describe a trend." +
               (f" {excluded} incomplete or missing observation(s) were excluded." if excluded else ""))
        return dict(base, status="INSUFFICIENT_DATA", message=why,
                    current_news2=usable[-1]["news2_score"] if usable else None)

    cur, prev = usable[-1], usable[-2]
    delta = cur["news2_score"] - prev["news2_score"]          # absolute change: safe when previous is 0
    deltas = [b["news2_score"] - a["news2_score"] for a, b in zip(usable, usable[1:])]
    signs = [(d > 0) - (d < 0) for d in deltas if d != 0]
    flips = sum(1 for a, b in zip(signs, signs[1:]) if a != b)

    if len(deltas) >= 3 and flips >= 2:
        status, msg = "FLUCTUATING", "NEWS2 totals have gone up and down across recent observations."
    elif delta > 0:
        status, msg = "RISING", f"NEWS2 total is higher than at the previous observation ({prev['news2_score']} to {cur['news2_score']})."
    elif delta < 0:
        status, msg = "FALLING", f"NEWS2 total is lower than at the previous observation ({prev['news2_score']} to {cur['news2_score']})."
    else:
        status, msg = "UNCHANGED", f"NEWS2 total is unchanged from the previous observation ({cur['news2_score']})."

    times = [_ts(o.get("timestamp")) for o in usable]
    gaps = [(b - a).total_seconds() / 3600 for a, b in zip(times, times[1:]) if a and b]
    irregular = bool(len(gaps) >= 2 and min(gaps) > 0 and max(gaps) > 3 * min(gaps))
    crossed = _crossed(prev, cur)
    return dict(base, status=status, message=msg, current_news2=cur["news2_score"],
                previous_news2=prev["news2_score"], change=delta,
                rcp_threshold_crossed=crossed,
                hours_since_previous=round(gaps[-1], 1) if gaps else None,
                irregular_intervals=irregular,
                interval_note=("Intervals between observations vary widely; the trend is not adjusted for elapsed time."
                               if irregular else None),
                news2_history=[o["news2_score"] for o in usable], legacy_note=LEGACY_NOTE)


def compute_recovery_status(original_news2: Optional[int], current_news2: Optional[int],
                            original_symptoms: List[str], current_symptoms: List[str]) -> dict:
    """Follow-up summary from NEWS2 change and symptom lists. Descriptive; not a diagnosis."""
    orig, cur = set(original_symptoms or []), set(current_symptoms or [])
    resolved = sorted(orig - cur)
    new = sorted(cur - orig)
    delta = (current_news2 - original_news2) if (current_news2 is not None and original_news2 is not None) else None
    if (delta is not None and delta >= 1) or len(new) > 2:
        status, msg = "WORSENING", f"{len(new)} new symptom(s)" + (f"; NEWS2 up {delta}" if delta else "") + "."
    elif (delta is not None and delta <= -1 and len(resolved) > len(new)) or \
         (delta is None and len(resolved) > len(new) and not new):
        status, msg = "IMPROVING", f"{len(resolved)} symptom(s) no longer reported" + (f"; NEWS2 down {abs(delta)}" if delta else "") + "."
    else:
        status, msg = "STABLE", "No clear change from the original assessment."
    return {"status": status, "message": msg, "symptoms_resolved": resolved, "symptoms_new": new,
            "news2_change": delta}


def analyze_deterioration(risk_scores):
    """
    COMPATIBILITY SHIM. The 0-100 risk-score trend and its 'predicted next risk' were retired:
    the score had no clinical basis and the forecast implied a probability. Callers that still
    pass legacy risk scores receive an explicit, non-analytical answer instead of a trend.
    Use analyze_news2_trend() for the experimental NEWS2 trend indicator.
    """
    return {"status": "INSUFFICIENT_DATA", "indicator_name": INDICATOR_NAME, "experimental": True,
            "legacy_retired": True, "is_probability": False, "sole_triage_determinant": False,
            "message": "The earlier risk-score trend has been retired. Use the NEWS2-based experimental trend indicator.",
            "caveats": list(CAVEATS)}
