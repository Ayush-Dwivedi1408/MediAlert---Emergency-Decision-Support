"""Phase 1 migration: patient email + verification flags, OTP channel/target.
Run from project root:  python3 migrate_patient_email.py
Safe to re-run (existing columns are SKIPped). Makes a backup first."""
import os, shutil, sqlite3, sys

DB = os.path.join("data", "medialert.db")

PATIENT_COLS = [
    ("email", "TEXT"),
    ("email_verified", "INTEGER DEFAULT 0"),
    ("mobile_verified", "INTEGER DEFAULT 0"),
    ("is_active", "INTEGER DEFAULT 1"),   # existing patients stay active
]
OTP_COLS = [
    ("channel", "TEXT DEFAULT 'email'"),
    ("target", "TEXT"),
]
INDEX_SQL = (
    "CREATE UNIQUE INDEX IF NOT EXISTS ux_patients_verified_email "
    "ON patients (lower(email)) WHERE email_verified = 1 AND email IS NOT NULL AND email != ''"
)


def cols(con, table):
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def main():
    if not os.path.exists(DB):
        print(f"ABORT: {DB} not found. Run this from the project root (…medialert_project %).")
        sys.exit(1)
    n = 1
    while os.path.exists(f"{DB}.bak{n}"):
        n += 1
    shutil.copy2(DB, f"{DB}.bak{n}")
    print(f"Backup: {DB}.bak{n}")

    con = sqlite3.connect(DB)
    try:
        for table, wanted in (("patients", PATIENT_COLS), ("patient_otps", OTP_COLS)):
            have = cols(con, table)
            if not have:
                raise RuntimeError(f"table {table} not found")
            for name, ddl in wanted:
                if name in have:
                    print(f"SKIP {table}.{name} (already exists)")
                else:
                    con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}")
                    print(f"ADDED {table}.{name}")
        con.execute(INDEX_SQL)
        print("OK unique index on verified emails")
        # safety: old rows with NULL flags -> defaults
        con.execute("UPDATE patients SET is_active = 1 WHERE is_active IS NULL")
        con.execute("UPDATE patients SET email_verified = 0 WHERE email_verified IS NULL")
        con.execute("UPDATE patients SET mobile_verified = 0 WHERE mobile_verified IS NULL")
        con.commit()
    except Exception as e:
        con.rollback()
        print(f"ABORT: {e}  (database unchanged; backup kept)")
        sys.exit(1)
    finally:
        con.close()
    print("MIGRATION_OK")


if __name__ == "__main__":
    main()
