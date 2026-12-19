import pytest
from app.services.news2 import compute_news2, fahrenheit_to_celsius

BASE = dict(respiratory_rate=16, spo2=97, temperature=98.6, pulse=70, systolic_bp=120)

def run(**over):
    a = dict(BASE, supplemental_oxygen=False, consciousness="A", age=40)
    a.update(over)
    return compute_news2(**a)

def pscore(param, **over):
    return run(**over)["parameter_scores"][param]

@pytest.mark.parametrize("rr,exp", [(8,3),(9,1),(11,1),(12,0),(20,0),(21,2),(24,2),(25,3)])
def test_respiratory_rate_bands(rr, exp):
    assert pscore("respiratory_rate", respiratory_rate=rr) == exp

@pytest.mark.parametrize("sp,exp", [(91,3),(92,2),(93,2),(94,1),(95,1),(96,0),(100,0)])
def test_spo2_scale1_bands(sp, exp):
    assert pscore("spo2", spo2=sp) == exp

@pytest.mark.parametrize("sbp,exp", [(90,3),(91,2),(100,2),(101,1),(110,1),(111,0),(219,0),(220,3)])
def test_systolic_bands(sbp, exp):
    assert pscore("systolic_bp", systolic_bp=sbp) == exp

@pytest.mark.parametrize("p,exp", [(40,3),(41,1),(50,1),(51,0),(90,0),(91,1),(110,1),(111,2),(130,2),(131,3)])
def test_pulse_bands(p, exp):
    assert pscore("pulse", pulse=p) == exp

@pytest.mark.parametrize("f,exp", [(95.0,3),(95.1,1),(96.8,1),(96.9,0),(100.4,0),(100.5,1),(102.2,1),(102.3,2)])
def test_temperature_bands_from_fahrenheit(f, exp):
    assert pscore("temperature", temperature=f) == exp

def test_temperature_celsius_input():
    assert pscore("temperature", temperature=35.0, temperature_unit="C") == 3
    assert pscore("temperature", temperature=39.1, temperature_unit="C") == 2

def test_fahrenheit_conversion_exact_boundaries():
    assert str(fahrenheit_to_celsius(95.0)) == "35.0"
    assert str(fahrenheit_to_celsius(100.4)) == "38.0"

def test_supplemental_oxygen_adds_two():
    assert run(supplemental_oxygen=True)["news2_score"] == 2

@pytest.mark.parametrize("c,exp", [("A",0),("C",3),("V",3),("P",3),("U",3)])
def test_acvpu(c, exp):
    assert pscore("consciousness", consciousness=c) == exp

def test_new_confusion_scores_three():
    assert pscore("consciousness", consciousness="A", new_confusion=True) == 3

def test_normal_vitals_zero_and_complete():
    r = run()
    assert r["news2_score"] == 0 and r["is_complete"] and r["aggregate_category"] == "LOW"

def test_maximum_score_is_20_and_high():
    r = run(respiratory_rate=30, spo2=85, temperature=95.0, pulse=140, systolic_bp=80,
            supplemental_oxygen=True, consciousness="U")
    assert r["news2_score"] == 20 and r["aggregate_category"] == "HIGH"

@pytest.mark.parametrize("total_params,cat", [
    (dict(respiratory_rate=21, pulse=95), "LOW"),                         # 2+1 = 3 -> low
    (dict(respiratory_rate=21, pulse=111, spo2=94), "MEDIUM"),            # 2+2+1 = 5
    (dict(respiratory_rate=25, pulse=131, systolic_bp=90, spo2=91), "HIGH"),
])
def test_aggregate_categories(total_params, cat):
    assert run(**total_params)["aggregate_category"] == cat

def test_single_three_gives_low_medium_and_flag():
    r = run(respiratory_rate=8)
    assert r["news2_score"] == 3 and r["single_parameter_escalation"] and r["aggregate_category"] == "LOW_MEDIUM"

def test_single_three_for_low_temperature_and_high_sbp():
    assert run(temperature=95.0)["single_parameter_escalation"]
    assert run(systolic_bp=220)["single_parameter_escalation"]

def test_aggregate_5_is_medium_and_6_is_medium():
    assert run(respiratory_rate=21, pulse=111, spo2=94)["aggregate_category"] == "MEDIUM"
    assert run(respiratory_rate=21, pulse=111, spo2=92)["aggregate_category"] == "MEDIUM"

# ---- missing and invalid data --------------------------------------------------
def test_missing_vital_never_becomes_zero_and_is_incomplete():
    r = compute_news2(respiratory_rate=None, spo2=97, temperature=98.6, pulse=70, systolic_bp=120,
                      supplemental_oxygen=False, consciousness="A", age=40)
    assert r["score_status"] == "INCOMPLETE" and not r["is_complete"]
    assert "respiratory_rate" in r["missing_parameters"]
    assert r["parameter_scores"].get("respiratory_rate") is None
    assert r["score_is_minimum"] is True

def test_missing_oxygen_and_consciousness_are_incomplete():
    r = compute_news2(**BASE, age=40)
    assert r["score_status"] == "INCOMPLETE"
    assert "supplemental_oxygen" in r["missing_parameters"] and "consciousness" in r["missing_parameters"]

def test_all_missing_is_no_data_not_low():
    r = compute_news2(None, None, None, None, None, age=40)
    assert r["score_status"] == "NO_DATA" and r["news2_score"] is None
    assert r["aggregate_category"] != "LOW"

def test_invalid_value_is_warned_and_treated_missing():
    r = run(spo2=150)
    assert r["validation_warnings"] and "spo2" in r["missing_parameters"] and not r["is_complete"]

def test_zero_value_is_valid_not_missing_for_spo2_rr():
    r = run(respiratory_rate=0)
    assert "respiratory_rate" not in r["missing_parameters"]
    assert r["parameter_scores"]["respiratory_rate"] == 3

# ---- age / pregnancy / scale 2 --------------------------------------------------
def test_under_16_suppressed():
    r = run(age=10)
    assert r["score_status"] == "NOT_APPLICABLE" and r["news2_score"] is None and not r["news2_applicable"]
    assert "16" in r["applicability_note"]

def test_age_15_suppressed_and_16_computed():
    assert run(age=15)["news2_score"] is None
    r16 = run(age=16)
    assert r16["news2_score"] == 0 and r16["clinician_review_required"]

def test_age_17_review_warning_and_18_clean():
    assert run(age=17)["clinician_review_required"]
    assert not run(age=18)["clinician_review_required"]

def test_unknown_age_computes_with_warning():
    r = run(age=None)
    assert r["news2_score"] == 0 and any("age" in w.lower() for w in r["validation_warnings"])

def test_pregnancy_limitation_always_disclosed():
    r = run()
    assert r["pregnancy_status"] == "not_collected"
    assert any("pregnan" in x.lower() for x in r["population_limitations"])
    assert any("under 16" in x.lower() or "below 16" in x.lower() or "<16" in x or "16" in x for x in r["population_limitations"])

def test_scale2_is_disabled_and_scale1_used():
    r = run(spo2=88, spo2_scale=2)
    assert r["spo2_scale"] == 1 and r["parameter_scores"]["spo2"] == 3
    assert any("scale 2" in w.lower() for w in r["validation_warnings"])

def test_output_has_required_schema_keys():
    r = run()
    for k in ["news2_score","parameter_scores","parameter_values","spo2_scale","supplemental_oxygen","consciousness_status",
              "single_parameter_escalation","aggregate_category","escalation_recommendation","missing_parameters",
              "validation_warnings","reference_name","reference_version"]:
        assert k in r

def test_evidence_levels_are_separate_and_unclaimed():
    ev = run()["evidence_levels"]
    assert ev["clinician_reviewed"] in (False, None, "none", "NONE") or not ev["clinician_reviewed"]
    assert not ev["prospectively_validated"]


# ---- pregnancy (self-reported, asked for female patients) -------------------------
def test_pregnancy_yes_suppresses_news2():
    r = run(pregnancy_status="yes")
    assert r["score_status"] == "NOT_APPLICABLE" and r["news2_score"] is None
    assert r["pregnancy_status"] == "yes" and r["clinician_review_required"]
    assert any("pregnan" in x.lower() for x in r["population_limitations"])

def test_pregnancy_unsure_computes_but_flags_review():
    r = run(pregnancy_status="unsure")
    assert r["news2_score"] == 0 and r["clinician_review_required"] and r["pregnancy_status"] == "unsure"
    assert any("unsure" in w.lower() for w in r["validation_warnings"])

def test_pregnancy_no_computes_and_states_self_reported():
    r = run(pregnancy_status="no")
    assert r["news2_score"] == 0 and r["pregnancy_status"] == "no"
    assert any("self-reported" in x for x in r["population_limitations"])

def test_pregnancy_not_asked_stays_not_collected_and_junk_ignored():
    assert run()["pregnancy_status"] == "not_collected"
    assert run(pregnancy_status="maybe")["pregnancy_status"] == "not_collected"

def test_under_16_stays_age_suppressed_even_with_pregnancy_no():
    assert run(age=12, pregnancy_status="no")["score_status"] == "NOT_APPLICABLE"
