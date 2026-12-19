"""
NEWS2 - National Early Warning Score 2 (Royal College of Physicians, December 2017).

Scoring follows RCP NEWS2 Chart 1 (report p.29), aggregate thresholds follow
Chart 2 (p.30) and monitoring frequencies follow Chart 4 (p.40).
Implementation guidance: RCP "NEWS2 additional implementation guidance", March 2020.

EVIDENCE LEVEL OF THIS MODULE
  * guideline-referenced : scoring bands, aggregate categories (RCP Charts 1, 2, 4)
  * software-tested      : tests/test_news2.py
  * clinician-reviewed   : NO  (no clinician has reviewed this implementation)
  * prospectively validated: NO

Design rules (patient safety):
  * A parameter that is missing or invalid is NEVER scored as 0. It is listed in
    `missing_parameters` and the score is flagged INCOMPLETE (a minimum).
  * SpO2 Scale 2 is DISABLED in this release. Scale 1 is always used. Scale 2 is
    only for confirmed hypercapnic respiratory failure with a clinician-prescribed
    target saturation (RCP Rec 25-28; RCP 2020 guidance). It is never auto-selected.
  * NEWS2 is not for people under 16 (RCP Rec 1-2) or pregnant women (RCP Rec 2).
    Pregnancy status is NOT collected by MediAlert, so this limitation is always shown.
  * NEWS2 is an aid to, not a substitute for, clinical judgement (RCP Rec 4;
    NICE CG50 rec 1.8, 1.11).
  * Charts must not be modified (RCP p.34): bands below are the RCP bands unchanged.

Copyright of the NEWS2 charts is held by the Royal College of Physicians; the RCP
must be acknowledged when NEWS2 is used.
"""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP
from typing import Callable, Dict, List, Optional, Tuple

REFERENCE_NAME = "National Early Warning Score 2 (NEWS2), Royal College of Physicians"
REFERENCE_VERSION = "RCP December 2017; additional implementation guidance March 2020"
SOURCE_PAGES = "Chart 1 p.29 (scoring); Chart 2 p.30 (thresholds); Chart 4 p.40 (monitoring)"

SCALED_PARAMETERS = ("respiratory_rate", "spo2", "supplemental_oxygen",
                     "systolic_bp", "pulse", "consciousness", "temperature")
MAX_SCORE = 20  # 6 parameters x 3 + 2 for supplemental oxygen

POPULATION_LIMITATIONS = [
    "NEWS2 is intended for adults aged 16 and over; it is not intended for children under 16 (RCP NEWS2 Rec 1-2).",
    "NEWS2 is not suitable for assessing pregnant women (RCP NEWS2 Rec 2). MediAlert does not collect pregnancy status, so this limitation cannot be checked automatically.",
    "NEWS2 may be unreliable in spinal cord injury (tetraplegia / high paraplegia) (RCP NEWS2 Rec 3).",
    "NEWS2 supports, and never replaces, clinical judgement; any clinical concern warrants urgent clinician review regardless of the score (RCP Rec 4; NICE CG50 1.8).",
    "RCP response thresholds were developed for hospital settings; thresholds for community settings are not established (RCP 2020 guidance).",
    "SpO2 Scale 2 is disabled in this release; Scale 1 is used for everyone.",
]

# valid measurement ranges (inputs outside are rejected, never scored)
_VALID = {
    "respiratory_rate": (Decimal(0), Decimal(80)),
    "spo2": (Decimal(0), Decimal(100)),
    "systolic_bp": (Decimal(0), Decimal(350)),
    "pulse": (Decimal(0), Decimal(300)),
    "temperature": (Decimal(25), Decimal(45)),   # degrees C
}

# ---- RCP Chart 1 bands (scores) -------------------------------------------------
def _rr(v: Decimal) -> int:
    if v <= 8: return 3
    if v <= 11: return 1
    if v <= 20: return 0
    if v <= 24: return 2
    return 3

def _spo2_scale1(v: Decimal) -> int:
    if v <= 91: return 3
    if v <= 93: return 2
    if v <= 95: return 1
    return 0

def _sbp(v: Decimal) -> int:
    if v <= 90: return 3
    if v <= 100: return 2
    if v <= 110: return 1
    if v <= 219: return 0
    return 3

def _pulse(v: Decimal) -> int:
    if v <= 40: return 3
    if v <= 50: return 1
    if v <= 90: return 0
    if v <= 110: return 1
    if v <= 130: return 2
    return 3

def _temp_c(v: Decimal) -> int:
    if v <= Decimal("35.0"): return 3
    if v <= Decimal("36.0"): return 1
    if v <= Decimal("38.0"): return 0
    if v <= Decimal("39.0"): return 1
    return 2

_BAND_LABEL = {
    "respiratory_rate": ["<=8", "9-11", "12-20", "21-24", ">=25"],
}

_BANDS: Dict[str, Tuple[Callable[[Decimal], int], Decimal, str]] = {
    "respiratory_rate": (_rr, Decimal(1), "/min"),
    "spo2": (_spo2_scale1, Decimal(1), "%"),
    "systolic_bp": (_sbp, Decimal(1), "mmHg"),
    "pulse": (_pulse, Decimal(1), "bpm"),
    "temperature": (_temp_c, Decimal("0.1"), "C"),
}


def fahrenheit_to_celsius(f) -> Decimal:
    """Exact decimal conversion, rounded half-up to 0.1 C (the resolution of the RCP chart)."""
    c = (Decimal(str(f)) - Decimal(32)) * Decimal(5) / Decimal(9)
    return c.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def _to_decimal(value) -> Optional[Decimal]:
    if value is None or isinstance(value, bool):
        return None
    try:
        d = Decimal(str(value).strip())
    except Exception:
        return None
    if not d.is_finite():
        return None
    return d


def _score_value(name: str, d: Decimal) -> Tuple[int, Optional[str]]:
    """
    Score a number against the RCP band. The RCP charts are written in whole
    numbers (0.1 for temperature). If a value falls between two grid points
    (e.g. SpO2 91.5) it lies in a gap of the printed chart; MediAlert then uses
    the HIGHER of the two neighbouring scores (conservative) and says so.
    """
    fn, step, _unit = _BANDS[name]
    lo = (d / step).to_integral_value(rounding=ROUND_FLOOR) * step
    hi = (d / step).to_integral_value(rounding=ROUND_CEILING) * step
    if lo == hi:
        return fn(d), None
    s = max(fn(lo), fn(hi))
    return s, (f"{name} value {d} lies between chart values {lo} and {hi}; the higher "
               f"score was used (conservative software rule, not part of the RCP chart).")


def _consciousness_score(consciousness, new_confusion) -> Tuple[Optional[int], Optional[str], List[str]]:
    warnings: List[str] = []
    c = None
    if consciousness is not None:
        c = str(consciousness).strip().upper()
        if c not in ("A", "C", "V", "P", "U"):
            warnings.append(f"consciousness '{consciousness}' is not one of A, C, V, P, U; ignored (treated as missing).")
            c = None
    if new_confusion is True:
        return 3, "C" if c in (None, "A") else c, warnings
    if c is None:
        return None, None, warnings
    return (0 if c == "A" else 3), c, warnings


def _category(total: int, single_three: bool) -> str:
    # RCP Chart 2: 0-4 low; single 3 = low-medium; 5-6 medium; >=7 high
    if total >= 7: return "HIGH"
    if total >= 5: return "MEDIUM"
    if single_three: return "LOW_MEDIUM"
    return "LOW"


# Responses paraphrase RCP Chart 4 (p.40); they describe a HOSPITAL setting.
_RESPONSE = {
    "HIGH": "RCP Chart 4: aggregate 7 or more - continuous monitoring of vital signs and emergency assessment by a team with critical-care competencies (hospital setting).",
    "MEDIUM": "RCP Chart 4: aggregate 5-6 - urgent assessment by a clinician; minimum hourly observations (hospital setting).",
    "LOW_MEDIUM": "RCP Chart 4: a score of 3 in a single parameter - urgent review by a clinician; minimum hourly observations (hospital setting).",
    "LOW": "RCP Chart 4: aggregate 1-4 - minimum 4-6 hourly observations; aggregate 0 - minimum 12-hourly (hospital setting).",
}
_ALWAYS = (" This is a decision-support aid, not a diagnosis. Any clinical concern warrants "
           "urgent in-person assessment regardless of the score.")


def _not_applicable(reason: str, warnings: List[str]) -> dict:
    return _build(None, {p: None for p in SCALED_PARAMETERS}, {}, [], warnings, "NOT_APPLICABLE",
                  applicable=False, reason=reason, review=True,
                  recommendation=("NEWS2 is not calculated: " + reason +
                                  " Seek assessment by a clinician with appropriate competence if there is concern."))


def _build(total, scores, values, missing, warnings, status, applicable, reason, review, recommendation,
           category=None, single=False, supp_oxygen=None, consciousness=None, minimum=False) -> dict:
    flags = []
    for p, s in scores.items():
        if s is not None:
            flags.append(f"{p}: +{s}" + (" (single parameter score of 3)" if s == 3 and p != "supplemental_oxygen" else ""))
    return {
        "news2_score": total,
        "parameter_scores": scores,
        "parameter_values": values,
        "spo2_scale": 1,
        "spo2_scale_note": "Scale 1 used. Scale 2 is disabled in this release (clinician-directed use only).",
        "supplemental_oxygen": supp_oxygen,
        "consciousness_status": consciousness,
        "single_parameter_escalation": single,
        "aggregate_category": category,
        "escalation_recommendation": recommendation,
        "missing_parameters": missing,
        "validation_warnings": warnings,
        "reference_name": REFERENCE_NAME,
        "reference_version": REFERENCE_VERSION,
        "source_pages": SOURCE_PAGES,
        "score_status": status,          # COMPLETE | INCOMPLETE | NOT_APPLICABLE | NO_DATA
        "is_complete": status == "COMPLETE",
        "score_is_minimum": minimum,
        "news2_applicable": applicable,
        "applicability_note": reason,
        "population_limitations": list(POPULATION_LIMITATIONS),
        "pregnancy_status": "not_collected",
        "clinician_review_required": review,
        "max_possible_score": MAX_SCORE,
        "evidence_levels": {"guideline_referenced": True, "software_tested": True,
                            "clinician_reviewed": False, "prospectively_validated": False},
        # ---- legacy keys kept so older callers do not break ----
        "score": total,
        "risk": category or "UNKNOWN",
        "flags": flags,
        "red_score": single,
    }


def _compute_news2(
    respiratory_rate=None, spo2=None, temperature=None, pulse=None, systolic_bp=None,
    *, supplemental_oxygen: Optional[bool] = None, consciousness: Optional[str] = None,
    new_confusion: Optional[bool] = None, age=None, temperature_unit: str = "F",
    spo2_scale: int = 1,
) -> dict:
    """Compute NEWS2. `temperature` is Fahrenheit by default (MediAlert storage unit)."""
    warnings: List[str] = []

    if spo2_scale != 1:
        warnings.append("SpO2 Scale 2 is disabled in this release; Scale 1 was used.")

    # ---- population gate ------------------------------------------------------
    review = False
    age_d = _to_decimal(age)
    if age is not None and age_d is None:
        warnings.append("Age could not be read; applicability of NEWS2 could not be checked.")
        review = True
    elif age_d is not None:
        if age_d < 0 or age_d > 130:
            warnings.append(f"Age {age} is outside a plausible range; applicability of NEWS2 could not be checked.")
            review = True
        elif age_d < 16:
            return _not_applicable("NEWS2 is not intended for children under 16 (RCP NEWS2 Rec 2).", warnings)
        elif age_d < 18:
            warnings.append("Patient is 16-17: NEWS2 is applicable from age 16 but clinician review is advised for this age group.")
            review = True
    else:
        warnings.append("Age not recorded: applicability of NEWS2 (age 16 and over) could not be checked.")
        review = True

    # ---- gather & validate ----------------------------------------------------
    raw = {"respiratory_rate": respiratory_rate, "spo2": spo2, "systolic_bp": systolic_bp,
           "pulse": pulse, "temperature": temperature}
    scores: Dict[str, Optional[int]] = {p: None for p in SCALED_PARAMETERS}
    values: Dict[str, object] = {}
    missing: List[str] = []

    for name in ("respiratory_rate", "spo2", "systolic_bp", "pulse", "temperature"):
        v = raw[name]
        if v is None or (isinstance(v, str) and not v.strip()):
            missing.append(name)
            continue
        d = _to_decimal(v)
        if d is None:
            warnings.append(f"{name}: value '{v}' is not a number; not scored.")
            missing.append(name)
            continue
        if name == "temperature":
            unit = (temperature_unit or "F").upper()
            if unit == "F":
                c = fahrenheit_to_celsius(d)
                values["temperature_input_f"] = float(d)
                d = c
            elif unit != "C":
                warnings.append("temperature_unit must be 'F' or 'C'; temperature not scored.")
                missing.append(name)
                continue
            values["temperature_c"] = float(d)
        lo, hi = _VALID[name]
        if d < lo or d > hi:
            warnings.append(f"{name}: value {v} is outside the accepted range ({lo}-{hi}); not scored. Please re-measure.")
            missing.append(name)
            values.pop("temperature_c", None) if name == "temperature" else None
            continue
        s, w = _score_value(name, d)
        if w: warnings.append(w)
        scores[name] = s
        if name != "temperature":
            values[name] = float(d)

    # supplemental oxygen
    if supplemental_oxygen is None:
        missing.append("supplemental_oxygen")
        so = None
    else:
        so = bool(supplemental_oxygen)
        scores["supplemental_oxygen"] = 2 if so else 0
        values["supplemental_oxygen"] = so

    # consciousness (ACVPU) / new confusion
    cs, cstat, cw = _consciousness_score(consciousness, new_confusion)
    warnings.extend(cw)
    if cs is None:
        missing.append("consciousness")
    else:
        scores["consciousness"] = cs
        values["consciousness"] = cstat
        if new_confusion is True:
            values["new_confusion"] = True

    scored = {p: s for p, s in scores.items() if s is not None}
    if not scored:
        return _build(None, scores, values, missing, warnings, "NO_DATA", True,
                      "No vital signs were provided.", True,
                      "No NEWS2 can be calculated because no observations were provided. "
                      "Do not interpret this as a low score." + _ALWAYS,
                      supp_oxygen=so, consciousness=cstat)

    total = sum(scored.values())
    single = any(s == 3 for p, s in scored.items() if p != "supplemental_oxygen")
    cat = _category(total, single)
    complete = not missing
    status = "COMPLETE" if complete else "INCOMPLETE"
    rec = _RESPONSE[cat]
    if not complete:
        rec = ("INCOMPLETE NEWS2 (missing: " + ", ".join(missing) + "). The score is a minimum - the true score "
               "may be higher. RCP 2020 guidance: an incomplete NEWS2 is documented as incomplete and clinical "
               "judgement applies. " + rec)
        review = True
    return _build(total, scores, values, missing, warnings, status, True, "", review, rec + _ALWAYS,
                  category=cat, single=single, supp_oxygen=so, consciousness=cstat, minimum=not complete)


_PREGNANCY_VALUES = ("yes", "no", "unsure")


def compute_news2(respiratory_rate=None, spo2=None, temperature=None, pulse=None, systolic_bp=None,
                  *, pregnancy_status: Optional[str] = None, **kwargs) -> dict:
    """Public entry point. `pregnancy_status` is self-reported ('yes' | 'no' | 'unsure' | None = not asked).

    RCP NEWS2 Rec 2: NEWS2 is not suitable for pregnant women.
      yes    -> NEWS2 is NOT calculated (NOT_APPLICABLE), clinician review required.
      unsure -> calculated, but flagged: clinician review required, interpret with caution.
      no     -> calculated; limitation text says this is self-reported and unverified.
      None   -> not collected (e.g. male patient or question not answered); limitation text unchanged.
    """
    ps = pregnancy_status.strip().lower() if isinstance(pregnancy_status, str) else None
    ps = ps if ps in _PREGNANCY_VALUES else None
    result = _compute_news2(respiratory_rate, spo2, temperature, pulse, systolic_bp, **kwargs)

    if ps == "yes" and result.get("score_status") != "NOT_APPLICABLE":
        result = _not_applicable("Pregnancy was reported: NEWS2 is not suitable for assessing pregnant women (RCP NEWS2 Rec 2).",
                                 list(result.get("validation_warnings") or []))
    elif ps == "unsure":
        result["clinician_review_required"] = True
        result["validation_warnings"] = list(result.get("validation_warnings") or []) + [
            "Pregnancy status reported as unsure: NEWS2 is not suitable for pregnant women, so interpret this score with caution and seek clinician review."]

    result["pregnancy_status"] = ps or "not_collected"
    limits = list(result.get("population_limitations") or [])
    if ps is not None:
        limits = [l for l in limits if "pregnan" not in l.lower()]
        limits.append({
            "yes": "Pregnancy was reported (self-reported): NEWS2 is not suitable for assessing pregnant women and was not calculated.",
            "unsure": "Pregnancy status was reported as unsure (self-reported): NEWS2 is not suitable for pregnant women; interpret with caution.",
            "no": "Pregnancy was reported as 'no' (self-reported, not verified). NEWS2 is not suitable for assessing pregnant women.",
        }[ps])
    result["population_limitations"] = limits
    return result
