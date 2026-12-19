import sqlite3, importlib, sys, os

def test_migration_idempotent_and_preserves_rows(tmp_path, monkeypatch):
    db = tmp_path / "t.db"
    con = sqlite3.connect(db)
    con.execute("CREATE TABLE visits (id INTEGER PRIMARY KEY, risk_score REAL, triage_level TEXT, news2_score INTEGER)")
    con.execute("CREATE TABLE followups (id INTEGER PRIMARY KEY, current_risk_score REAL)")
    con.execute("INSERT INTO visits VALUES (1, 80, 'P1', 7)")
    con.execute("INSERT INTO followups VALUES (1, 40)")
    con.commit(); con.close()
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    m = importlib.import_module("migrate_clinical_scoring_v2")
    fn = [getattr(m, n) for n in dir(m) if n in ("migrate", "run", "main")][0]
    try: fn(str(db))
    except TypeError: monkeypatch.setattr(sys, "argv", ["x", str(db)]); fn()
    try: fn(str(db))
    except TypeError: fn()
    con = sqlite3.connect(db)
    cols = [r[1] for r in con.execute("PRAGMA table_info(visits)")]
    for c in ("news2_detail","triage_category","triage_result","clinician_review_required","scoring_version"):
        assert c in cols
    assert con.execute("SELECT risk_score, triage_level, news2_score, scoring_version FROM visits").fetchone() == (80.0, "P1", 7, "legacy_v1")
    assert con.execute("SELECT current_risk_score, scoring_version FROM followups").fetchone() == (40.0, "legacy_v1")
