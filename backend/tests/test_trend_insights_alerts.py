from app.services.deterioration import analyze_news2_trend, compute_recovery_status
from app.services.insights import compute_health_score, build_symptom_progress, build_personal_trends
from app.services.alerts import build_alert_specs
from app.services.news2 import compute_news2

def ob(score, ok=True, ts=None, single=False):
    return {"news2_score": score, "is_complete": ok, "single_parameter_escalation": single, "timestamp": ts}

def test_no_observations_insufficient():
    assert analyze_news2_trend([])["status"] == "INSUFFICIENT_DATA"
    assert analyze_news2_trend(None)["status"] == "INSUFFICIENT_DATA"

def test_single_observation_insufficient():
    assert analyze_news2_trend([ob(2)])["status"] == "INSUFFICIENT_DATA"

def test_zero_to_positive_is_rising_not_stable():
    assert analyze_news2_trend([ob(0), ob(3)])["status"] == "RISING"

def test_falling_and_unchanged():
    assert analyze_news2_trend([ob(5), ob(2)])["status"] == "FALLING"
    assert analyze_news2_trend([ob(2), ob(2)])["status"] == "UNCHANGED"

def test_zero_to_zero_unchanged():
    assert analyze_news2_trend([ob(0), ob(0)])["status"] == "UNCHANGED"

def test_fluctuating():
    assert analyze_news2_trend([ob(1), ob(5), ob(1), ob(5)])["status"] == "FLUCTUATING"

def test_incomplete_excluded_not_treated_as_zero():
    r = analyze_news2_trend([ob(4), ob(None, ok=False), ob(0, ok=False)])
    assert r["status"] == "INSUFFICIENT_DATA" and r["incomplete_observations_excluded"] == 2

def test_incomplete_between_complete_ignored():
    r = analyze_news2_trend([ob(1), ob(0, ok=False), ob(4)])
    assert r["status"] == "RISING" and r["observations_used"] == 2

def test_experimental_no_probability_not_sole_determinant():
    r = analyze_news2_trend([ob(1), ob(4)])
    assert r["experimental"] and r["is_probability"] is False and r["sole_triage_determinant"] is False
    assert "Experimental deterioration trend indicator" == r["indicator_name"]
    assert not any(("probab" in k and k != "is_probability") or "predicted" in k or "forecast" in k for k in r)

def test_irregular_intervals_flagged():
    ts = ["2026-01-01T00:00:00", "2026-01-01T06:00:00", "2026-01-10T06:00:00"]
    assert analyze_news2_trend([ob(1, ts=ts[0]), ob(2, ts=ts[1]), ob(3, ts=ts[2])])["irregular_intervals"] is True

def test_regular_intervals_not_flagged():
    ts = ["2026-01-01T00:00:00", "2026-01-01T06:00:00", "2026-01-01T12:00:00"]
    assert analyze_news2_trend([ob(1, ts=ts[0]), ob(2, ts=ts[1]), ob(3, ts=ts[2])])["irregular_intervals"] is False

def test_rcp_threshold_crossing_reported():
    r = analyze_news2_trend([ob(2), ob(5)])
    assert r["rcp_threshold_crossed"]

def test_legacy_shim_not_analytical():
    from app.services.deterioration import analyze_deterioration
    r = analyze_deterioration([10, 60])
    assert r["status"] == "INSUFFICIENT_DATA" and r["legacy_retired"]

def test_recovery_status_symptom_and_news2():
    assert compute_recovery_status(5, 7, ["cough"], ["cough"])["status"] == "WORSENING"
    assert compute_recovery_status(5, 2, ["cough", "fever"], ["cough"])["status"] == "IMPROVING"
    assert compute_recovery_status(None, None, ["cough"], ["cough"])["status"] == "STABLE"

def test_health_score_uses_trend_status_key_and_bounds():
    assert compute_health_score([0], None) == 100
    assert compute_health_score([], None) is None
    assert compute_health_score([8, 20]) == 0
    assert compute_health_score([6, 2]) > compute_health_score([2, 2]) - 40
    rising = compute_health_score([1, 4]); flat = compute_health_score([4, 4])
    assert rising == flat - 8
    falling = compute_health_score([8, 5]); assert falling == compute_health_score([5, 5]) + 8

def test_health_score_ignores_incomplete():
    assert compute_health_score([0, 10], None, [True, False]) == 100

def test_symptom_resolved_then_reappeared_not_resolved():
    out = build_symptom_progress(["cough"], [{"symptoms_improved": ["cough"], "symptoms_worsened": [], "day_number": 2}], {"cough": 2})
    row = [r for r in out if r.get("symptom") == "cough"]
    assert not row or row[0].get("status") != "Resolved"

def test_alerts_from_news2_and_no_alert_for_normal():
    ok = compute_news2(16, 97, 98.6, 70, 120, supplemental_oxygen=False, consciousness="A", age=40)
    assert build_alert_specs(ok, {}) == []
    high = compute_news2(30, 85, 98.6, 140, 80, supplemental_oxygen=True, consciousness="A", age=40)
    assert any(a["severity"] == "HIGH" for a in build_alert_specs(high, {}))

def test_alert_for_single_parameter_three():
    r = compute_news2(8, 97, 98.6, 70, 120, supplemental_oxygen=False, consciousness="A", age=40)
    specs = build_alert_specs(r, {})
    assert specs and all(a["severity"] in ("MEDIUM", "HIGH") for a in specs)
