"""
Migration: clinical scoring redesign. Idempotent and non-destructive.
Run once from the backend folder:  python migrate_clinical_scoring_v2.py

* Adds NEW nullable columns to visits and followups (PRAGMA-checked, never drops anything).
* Marks every existing row that has a legacy risk score / triage level as scoring_version='legacy_v1'
  so the UI and API can label it and keep it out of NEWS2 charts.
* Does NOT delete or rewrite risk_score, triage_level or current_risk_score. Historical data is preserved.
* Back up data/medialert.db before running.
"""
import os
import shutil
import sqlite3
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "medialert.db")

VISIT_COLUMNS = [
    ("news2_detail", "TEXT"),                 # JSON stored as TEXT in SQLite
    ("triage_category", "TEXT"),
    ("triage_result", "TEXT"),                # JSON
    ("clinician_review_required", "INTEGER"),
    ("scoring_version", "TEXT"),
]
FOLLOWUP_COLUMNS = [
    ("news2_score", "INTEGER"),
    ("news2_detail", "TEXT"),
    ("scoring_version", "TEXT"),
]


def _add(cur, table, cols):
    cur.execute(f"PRAGMA table_info({table})")
    existing = {r[1] for r in cur.fetchall()}
    if not existing:
        raise SystemExit(f"Table '{table}' not found in {DB_PATH}")
    added, skipped = [], []
    for name, typ in cols:
        if name in existing:
            skipped.append(name)
        else:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {name} {typ}")
            added.append(name)
    return added, skipped


def migrate(db_path=DB_PATH, backup=True):
    if backup and os.path.exists(db_path):
        dest = db_path + ".bak-" + datetime.now().strftime("%Y%m%d%H%M%S")
        shutil.copy2(db_path, dest)
        print(f"Backup written: {dest}")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    v_added, v_skipped = _add(cur, "visits", VISIT_COLUMNS)
    f_added, f_skipped = _add(cur, "followups", FOLLOWUP_COLUMNS)
    cur.execute("UPDATE visits SET scoring_version='legacy_v1' WHERE scoring_version IS NULL AND (risk_score IS NOT NULL OR triage_level IS NOT NULL)")
    legacy_visits = cur.rowcount
    cur.execute("UPDATE followups SET scoring_version='legacy_v1' WHERE scoring_version IS NULL AND current_risk_score IS NOT NULL")
    legacy_followups = cur.rowcount
    conn.commit()
    conn.close()
    print("visits    added:", v_added or "none", "| existed:", v_skipped or "none")
    print("followups added:", f_added or "none", "| existed:", f_skipped or "none")
    print(f"Marked legacy_v1: {legacy_visits} visits, {legacy_followups} follow-ups (no values deleted or changed).")


if __name__ == "__main__":
    migrate()
