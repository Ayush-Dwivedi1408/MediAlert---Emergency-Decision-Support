"""Phase 3 migration: admin_otps gets 'channel' and 'target' (the e-mail address a code was sent to).
Run from the project root:  python3 migrate_admin_otp.py        Safe to re-run; makes a backup first."""
import os, shutil, sqlite3, sys

DB = os.path.join("data", "medialert.db")
COLS = [("channel", "TEXT DEFAULT 'email'"), ("target", "TEXT")]

def main():
    if not os.path.exists(DB):
        print(f"ABORT: {DB} not found. Run this from the project root (…medialert_project %)."); sys.exit(1)
    n = 1
    while os.path.exists(f"{DB}.bak{n}"): n += 1
    shutil.copy2(DB, f"{DB}.bak{n}"); print(f"Backup: {DB}.bak{n}")
    con = sqlite3.connect(DB)
    try:
        have = {r[1] for r in con.execute("PRAGMA table_info(admin_otps)")}
        if not have:
            print("NOTE: table admin_otps does not exist yet - nothing to migrate (the app creates it with the new columns).")
        for name, ddl in COLS if have else []:
            if name in have: print(f"SKIP admin_otps.{name} (already exists)")
            else:
                con.execute(f"ALTER TABLE admin_otps ADD COLUMN {name} {ddl}"); print(f"ADDED admin_otps.{name}")
        con.commit()
    except Exception as e:
        con.rollback(); print(f"ABORT: {e}  (database unchanged; backup kept)"); sys.exit(1)
    finally:
        con.close()
    print("MIGRATION_OK")

if __name__ == "__main__":
    main()
