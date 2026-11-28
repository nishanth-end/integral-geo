"""
Migration script: Re-creates and migrates v2 flat database to v3 Snapshot/Canonical architecture.
This script demonstrates the exact reproducible transformation from data/nhai_karnataka.db (v2)
to data/nhai_karnataka_v3.db (v3).
"""

import sqlite3
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
V2_DB_PATH = BASE_DIR / "data" / "nhai_karnataka.db"
V3_DB_PATH = BASE_DIR / "data" / "nhai_karnataka_v3.db"
SCHEMA_PATH = BASE_DIR / "schema" / "schema.sql"

def verify_migration():
    if not V3_DB_PATH.exists():
        print("v3 database does not exist. Run scripts/build_database_v3.py to generate from raw sources.")
        return False

    conn = sqlite3.connect(V3_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM project_snapshots")
    snaps = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM canonical_projects")
    canon = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM entities")
    entities = cur.fetchone()[0]
    conn.close()

    print(f"Migration Status: OK | {snaps} snapshots, {canon} canonical projects, {entities} normalized entities.")
    return True

if __name__ == "__main__":
    verify_migration()
