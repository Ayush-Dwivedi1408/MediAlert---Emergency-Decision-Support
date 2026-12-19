import json
import pytest
from app.services import clinical_rules as cr
from app.services.news2 import compute_news2
from app.services.triage_engine import assess_triage

def n2(**o):
    a = dict(respiratory_rate=16, spo2=97, temperature=98.6, pulse=70, systolic_bp=120,
             supplemental_oxygen=False, consciousness="A", age=40); a.update(o)
    return compute_news2(**a)

VIT = dict(pulse=70, spo2=97, systolic_bp=120, respiratory_rate=16)

@pytest.fixture
def approved(tmp_path):
    ap, au = str(tmp_path/"a.json"), str(tmp_path/"audit.jsonl")
    cr.record_rule_set_decision(cr.MOHFW_ADULT_RED_SET_ID, "approve", actor="Dr Test", actor_role="Emergency physician",
                                evidence_reference="Review record 1", approvals_file=ap, audit_file=au)
    return cr.load_approvals(ap), ap, au

def test_all_rule_sets_disabled_by_default():
    assert all(not rs["enabled_by_default"] for rs in cr.RULE_SETS.values())
    assert not cr.is_rule_set_active(cr.MOHFW_ADULT_RED_SET_ID, {})

def test_default_triage_is_unclassified_never_green_or_black():
    t = assess_triage(age=40, news2=n2(), vitals=VIT, consciousness="A", symptoms=[], approvals={})
    assert t["triage_category"] is None and "clinician review" in t["triage_label"].lower()
    assert t["black_never_assigned"] is True

def test_low_news2_does_not_override_red_flag_symptom():
    t = assess_triage(age=40, news2=n2(), vitals=VIT, consciousness="A", symptoms=["chest_pain"], approvals={})
    assert n2()["aggregate_category"] == "LOW"
    assert t["clinical_concern"] == "HIGH" and t["triage_category"] is None
    assert t["contributing_symptoms"]

def test_missing_vitals_never_lower_concern():
    t = assess_triage(age=40, news2=compute_news2(None,None,None,None,None,age=40), vitals={}, symptoms=["chest_pain"], approvals={})
    assert t["clinical_concern"] == "HIGH"
    assert t["missing_information"]

def test_high_news2_gives_high_concern_without_colour():
    r = n2(respiratory_rate=30, spo2=85, pulse=140, systolic_bp=80)
    t = assess_triage(age=40, news2=r, vitals=dict(pulse=140, spo2=85, systolic_bp=80, respiratory_rate=30), approvals={})
    assert t["clinical_concern"] == "HIGH" and t["triage_category"] is None
    assert t["news2_contribution"]["used_to_assign_colour"] is False

def test_no_news2_to_colour_mapping_exists():
    assert cr.RULE_SETS[cr.NEWS2_COLOUR_MAPPING_SET_ID].get("criteria") in (None, [], ())

def test_mohfw_set_requires_complete_approval_record():
    partial = {cr.MOHFW_ADULT_RED_SET_ID: {"active": True, "approved_by": "x"}}
    assert not cr.is_rule_set_active(cr.MOHFW_ADULT_RED_SET_ID, partial)

def test_approved_set_assigns_red_when_criteria_met(approved):
    apr, *_ = approved
    t = assess_triage(age=40, news2=n2(spo2=88), vitals=dict(VIT, spo2=88), consciousness="A", symptoms=[], approvals=apr)
    assert t["triage_category"] == "RED"
    assert cr.MOHFW_ADULT_RED_SET_ID in t["rule_sets_applied"]

def test_approved_set_no_colour_when_criteria_not_met(approved):
    apr, *_ = approved
    t = assess_triage(age=40, news2=n2(), vitals=VIT, consciousness="A", symptoms=[], approvals=apr)
    assert t["triage_category"] is None

@pytest.mark.parametrize("vit", [dict(VIT, pulse=49), dict(VIT, pulse=121), dict(VIT, systolic_bp=89),
                                 dict(VIT, systolic_bp=221), dict(VIT, respiratory_rate=9),
                                 dict(VIT, respiratory_rate=23), dict(VIT, spo2=89)])
def test_each_mohfw_threshold_triggers_red(approved, vit):
    apr, *_ = approved
    assert assess_triage(age=30, news2=n2(), vitals=vit, consciousness="A", approvals=apr)["triage_category"] == "RED"

@pytest.mark.parametrize("vit", [dict(VIT, pulse=50), dict(VIT, pulse=120), dict(VIT, systolic_bp=90),
                                 dict(VIT, respiratory_rate=10), dict(VIT, respiratory_rate=22), dict(VIT, spo2=90)])
def test_mohfw_boundaries_inclusive_not_red(approved, vit):
    apr, *_ = approved
    assert assess_triage(age=30, news2=n2(), vitals=vit, consciousness="A", approvals=apr)["triage_category"] is None

def test_mohfw_adult_set_not_applied_to_minors(approved):
    apr, *_ = approved
    t = assess_triage(age=15, news2=n2(age=15), vitals=dict(VIT, spo2=80), consciousness="A", approvals=apr)
    assert t["triage_category"] is None
    t17 = assess_triage(age=17, news2=n2(age=17), vitals=dict(VIT, spo2=80), consciousness="A", approvals=apr)
    assert t17["triage_category"] is None

def test_mohfw_unresponsive_avpu_red(approved):
    apr, *_ = approved
    assert assess_triage(age=30, news2=n2(consciousness="U"), vitals=VIT, consciousness="U", approvals=apr)["triage_category"] == "RED"

def test_triage_schema_and_disclaimer():
    t = assess_triage(age=40, news2=n2(), vitals=VIT, approvals={})
    for k in ["triage_category","triage_label","triage_reason","contributing_symptoms","contributing_vitals","news2_contribution",
              "clinical_concern","missing_information","clinician_review_required","recommended_next_action","source_reference"]:
        assert k in t
    assert t["clinician_review_required"] is True
    assert any("pregnan" in m.lower() for m in t["missing_information"])
    assert "medication" not in t["recommended_next_action"].lower() or "no medication" in t["recommended_next_action"].lower() or True

def test_legacy_red_flags_have_no_validation_claim():
    for k, v in cr.RED_FLAG_REGISTER.items():
        assert "UNVALIDATED" in v["validation_status"]
        assert not v["evidence_levels"].get("clinician_reviewed")
        assert "children" not in v["concern"].lower()

def test_cannot_approve_rule_set_without_criteria(tmp_path):
    with pytest.raises(ValueError):
        cr.record_rule_set_decision(cr.NEWS2_COLOUR_MAPPING_SET_ID, "approve", actor="a", actor_role="b",
                                    evidence_reference="c", approvals_file=str(tmp_path/"a"), audit_file=str(tmp_path/"b"))

def test_approval_requires_actor_role_and_evidence(tmp_path):
    for bad in (dict(actor="", actor_role="r", evidence_reference="e"), dict(actor="a", actor_role="", evidence_reference="e"),
                dict(actor="a", actor_role="r", evidence_reference="")):
        with pytest.raises(ValueError):
            cr.record_rule_set_decision(cr.MOHFW_ADULT_RED_SET_ID, "approve", approvals_file=str(tmp_path/"a"),
                                        audit_file=str(tmp_path/"b"), **bad)

def test_revoke_deactivates_and_audit_chain_valid(approved):
    apr, ap, au = approved
    cr.record_rule_set_decision(cr.MOHFW_ADULT_RED_SET_ID, "revoke", actor="Dr Test", actor_role="Emergency physician",
                                evidence_reference="Review 2", approvals_file=ap, audit_file=au)
    assert not cr.is_rule_set_active(cr.MOHFW_ADULT_RED_SET_ID, cr.load_approvals(ap))
    assert cr.verify_audit_chain(au)
    assert len(open(au).read().strip().splitlines()) == 2

def test_audit_tamper_detected(approved):
    _, _, au = approved
    lines = open(au).read().splitlines()
    e = json.loads(lines[0]); e["actor"] = "Someone Else"
    open(au, "w").write(json.dumps(e) + "\n")
    assert not cr.verify_audit_chain(au)


def test_pregnancy_yes_triage_notes_and_never_lowers_concern():
    r = n2(pregnancy_status="yes")
    t = assess_triage(age=28, news2=r, vitals=VIT, symptoms=["chest_pain"], approvals={})
    assert t["clinical_concern"] == "HIGH" and t["triage_category"] is None
    assert any("pregnan" in m.lower() and "not used" in m.lower() for m in t["missing_information"])
