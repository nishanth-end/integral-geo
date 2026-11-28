"""
Export script for match_review_queue.
Generates data/match_review_queue_export.csv for human review.
Read-only operation — does not modify database records.
"""

import csv
import re
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "nhai_karnataka_v3.db"
OUTPUT_CSV = BASE_DIR / "data" / "match_review_queue_export.csv"


def format_chainage(ch_start, ch_end):
    if ch_start is not None and ch_end is not None:
        return f"{ch_start:g} - {ch_end:g}"
    if ch_start is not None:
        return f"Km {ch_start:g}"
    return "unlisted"


def extract_match_score(reason_text: str):
    if not reason_text:
        return ""
    # Pattern: Score 0.98 or score (0.68) or score 0.98
    m = re.search(r"(?:Score|score)\s*\(?([0-9]+\.[0-9]+)\)?", reason_text)
    if m:
        try:
            return f"{float(m.group(1)):.2f}"
        except ValueError:
            pass
    return ""


def categorize_reason(reason_text: str):
    if not reason_text:
        return 99, "Other ambiguity"
    if "runner-up" in reason_text:
        return 1, "Multiple candidate packages on same highway"
    if "chainage cov" in reason_text:
        m = re.search(r"chainage cov=([0-9]+\.[0-9]+)", reason_text)
        cov = float(m.group(1)) if m else 0.0
        if cov >= 0.50:
            return 2, "Chainage overlap with low text similarity"
        else:
            return 3, "Moderate text similarity with missing or unaligned chainage"
    return 4, "Other ambiguity"


def export_queue():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    query = """
        SELECT 
            mrq.review_id,
            mrq.snapshot_key AS snapshot_key_2020,
            mrq.candidate_canonical_project_id AS candidate_canonical_id,
            mrq.match_reason AS ambiguity_reason,
            
            -- 2020 snapshot fields
            s20.project_name_raw AS raw_2020,
            s20.corridor_name AS corr_2020,
            s20.chainage_start_km AS ch_start_2020,
            s20.chainage_end_km AS ch_end_2020,
            GROUP_CONCAT(DISTINCT nh20.nh_number) AS nh_2020,
            
            -- 2026 canonical current snapshot fields
            s26.project_name_raw AS raw_2026,
            s26.corridor_name AS corr_2026,
            s26.chainage_start_km AS ch_start_2026,
            s26.chainage_end_km AS ch_end_2026,
            GROUP_CONCAT(DISTINCT nh26.nh_number) AS nh_2026
            
        FROM match_review_queue mrq
        JOIN project_snapshots s20 ON mrq.snapshot_key = s20.snapshot_key
        LEFT JOIN project_nh_numbers nh20 ON s20.snapshot_key = nh20.snapshot_key
        LEFT JOIN canonical_projects cp ON mrq.candidate_canonical_project_id = cp.canonical_project_id
        LEFT JOIN project_snapshots s26 ON cp.current_snapshot_key = s26.snapshot_key
        LEFT JOIN project_nh_numbers nh26 ON s26.snapshot_key = nh26.snapshot_key
        GROUP BY mrq.review_id
    """

    cur.execute(query)
    raw_rows = cur.fetchall()
    conn.close()

    export_records = []
    category_summary = {}

    for r in raw_rows:
        order_idx, cat_name = categorize_reason(r["ambiguity_reason"])
        category_summary[cat_name] = category_summary.get(cat_name, 0) + 1

        ch_2020_str = format_chainage(r["ch_start_2020"], r["ch_end_2020"])
        ch_2026_str = format_chainage(r["ch_start_2026"], r["ch_end_2026"])

        desc_2020 = r["raw_2020"] if r["raw_2020"] else (r["corr_2020"] or "")
        desc_2026 = r["raw_2026"] if r["raw_2026"] else (r["corr_2026"] or "")

        score = extract_match_score(r["ambiguity_reason"])

        record = {
            "order_key": (order_idx, r["nh_2020"] or "", r["review_id"]),
            "category": cat_name,
            "review_id": r["review_id"],
            "2020_snapshot_key": r["snapshot_key_2020"],
            "2020_nh_number": r["nh_2020"] or "unlisted",
            "2020_chainage_range": ch_2020_str,
            "2020_description": desc_2020.strip(),
            "candidate_canonical_id": r["candidate_canonical_id"] or "",
            "2026_nh_number": r["nh_2026"] or "unlisted",
            "2026_chainage_range": ch_2026_str,
            "2026_description": desc_2026.strip(),
            "match_score": score,
            "ambiguity_reason": r["ambiguity_reason"],
            "decision": "",
            "notes": ""
        }
        export_records.append(record)

    # Sort grouped by category order, then highway, then review_id
    export_records.sort(key=lambda x: x["order_key"])

    fieldnames = [
        "review_id",
        "2020_snapshot_key",
        "2020_nh_number",
        "2020_chainage_range",
        "2020_description",
        "candidate_canonical_id",
        "2026_nh_number",
        "2026_chainage_range",
        "2026_description",
        "match_score",
        "ambiguity_reason",
        "decision",
        "notes"
    ]

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for rec in export_records:
            row_dict = {k: rec[k] for k in fieldnames}
            writer.writerow(row_dict)

    print("=" * 80)
    print("STAGE 14: MATCH REVIEW QUEUE EXPORT SUMMARY")
    print("=" * 80)
    print(f"Total Review Items Exported: {len(export_records)}")
    print(f"Output File Location       : {OUTPUT_CSV}")
    print("\nBreakdown by Ambiguity Category:")
    print("-" * 80)
    for cat, count in sorted(category_summary.items(), key=lambda x: -x[1]):
        print(f"  - {cat:55s}: {count:2d} items")
    print("=" * 80)


if __name__ == "__main__":
    export_queue()
