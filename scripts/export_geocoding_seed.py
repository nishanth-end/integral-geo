#!/usr/bin/env python3
"""
Export a lightweight geocoding seed (CSV + JSON) from data/nhai_karnataka_v4.db.

Gives contributors all 294 canonical projects with their NH numbers, chainage
milestones, project text, and current status without needing to query SQLite.
"""
import csv
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = REPO_ROOT / "data" / "nhai_karnataka_v4.db"
OUT_CSV = REPO_ROOT / "data" / "geocoding_seed.csv"
OUT_JSON = REPO_ROOT / "data" / "geocoding_seed.json"

FIELDS = [
    "canonical_project_id",
    "current_snapshot_key",
    "current_status",
    "report_category",
    "project_type",
    "nh_numbers",
    "states",
    "current_corridor_name",
    "project_name_raw",
    "chainage_start_km",
    "chainage_end_km",
    "total_length_km",
    "lanes_raw",
    "mode_raw",
    "first_seen_date",
    "last_seen_date",
    "snapshot_count",
    "source_pdf_normalized",
    "source_pdf_page",
]


def export_seed(db_path: Path = DEFAULT_DB) -> int:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    nhs_by_snap = defaultdict(list)
    for r in conn.execute("SELECT snapshot_key, nh_number FROM project_nh_numbers ORDER BY nh_number"):
        nhs_by_snap[r["snapshot_key"]].append(r["nh_number"])

    states_by_snap = defaultdict(list)
    for r in conn.execute("SELECT snapshot_key, state_name FROM project_states ORDER BY state_name"):
        states_by_snap[r["snapshot_key"]].append(r["state_name"])

    snap_counts = dict(
        conn.execute(
            "SELECT canonical_project_id, COUNT(*) FROM project_snapshots GROUP BY canonical_project_id"
        ).fetchall()
    )

    rows = conn.execute(
        """
        SELECT cp.canonical_project_id, cp.current_snapshot_key, cp.current_status,
               cp.current_corridor_name, cp.first_seen_date, cp.last_seen_date,
               ps.report_category, ps.project_type, ps.project_name_raw,
               ps.chainage_start_km, ps.chainage_end_km, ps.total_length_km,
               ps.lanes_raw, ps.mode_raw, ps.source_pdf_normalized, ps.source_pdf_page
        FROM canonical_projects cp
        JOIN project_snapshots ps ON ps.snapshot_key = cp.current_snapshot_key
        ORDER BY cp.canonical_project_id
        """
    ).fetchall()

    records = []
    for r in rows:
        skey = r["current_snapshot_key"]
        rec = {
            "canonical_project_id": r["canonical_project_id"],
            "current_snapshot_key": skey,
            "current_status": r["current_status"],
            "report_category": r["report_category"],
            "project_type": r["project_type"],
            "nh_numbers": nhs_by_snap.get(skey, []),
            "states": states_by_snap.get(skey, []),
            "current_corridor_name": r["current_corridor_name"],
            "project_name_raw": r["project_name_raw"],
            "chainage_start_km": r["chainage_start_km"],
            "chainage_end_km": r["chainage_end_km"],
            "total_length_km": r["total_length_km"],
            "lanes_raw": r["lanes_raw"],
            "mode_raw": r["mode_raw"],
            "first_seen_date": r["first_seen_date"],
            "last_seen_date": r["last_seen_date"],
            "snapshot_count": snap_counts.get(r["canonical_project_id"], 1),
            "source_pdf_normalized": r["source_pdf_normalized"],
            "source_pdf_page": r["source_pdf_page"],
        }
        records.append(rec)

    OUT_JSON.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for rec in records:
            row_csv = dict(rec)
            row_csv["nh_numbers"] = "|".join(rec["nh_numbers"])
            row_csv["states"] = "|".join(rec["states"])
            w.writerow(row_csv)

    conn.close()
    print(f"Exported {len(records)} canonical projects to {OUT_CSV.name} and {OUT_JSON.name}")
    return len(records)


if __name__ == "__main__":
    export_seed()
