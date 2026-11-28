#!/usr/bin/env python3
"""
Build data/nhai_karnataka_v4.db from schema/schema_v4.sql and unified parser outputs.

Reads:
  - data/processed/unified_projects.json
  - data/processed/unified_performance.json
  - data/nhai_karnataka_v3.db (preserves highway_geometry cache)

Links monthly snapshots across all 7 FYs to canonical_projects using scripts/identity.py,
populates project_status_history, entities, junction tables, quality flags, and
nhai_performance_snapshots.
"""
import argparse
import json
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_database_v3 import clean_entity_name, split_entities
from identity import find_fuzzy_candidates, make_project_key, normalize_name

REPO_ROOT = SCRIPTS_DIR.parent
DEFAULT_SCHEMA = REPO_ROOT / "schema" / "schema_v4.sql"
DEFAULT_V3_DB = REPO_ROOT / "data" / "nhai_karnataka_v3.db"
DEFAULT_OUT_DB = REPO_ROOT / "data" / "nhai_karnataka_v4.db"
DEFAULT_PROJECTS_JSON = REPO_ROOT / "data" / "processed" / "unified_projects.json"
DEFAULT_PERF_JSON = REPO_ROOT / "data" / "processed" / "unified_performance.json"

CONCESSION_MODES = {"HAM", "BOT", "BOT Toll", "BOT Annuity", "TOT"}


def split_states(state_raw: Optional[str]) -> List[str]:
    """Split multi-state cell (e.g. 'Karnataka / Maharashtra') into clean state names."""
    if not state_raw:
        return []
    parts = [p.strip() for p in re.split(r"[,/&]+", state_raw) if p.strip()]
    return [p for p in parts if p.upper() not in ("TBD", "NA", "N/A", "-")]


def normalize_mode(mode_raw: Optional[str]) -> Optional[str]:
    """Normalize mode string slightly while preserving source fidelity."""
    if not mode_raw:
        return None
    m = " ".join(mode_raw.split()).strip()
    if m.upper() in ("", "-", "--", "NA", "N/A"):
        return None
    return m


def build_v4_db(
    schema_path: Path = DEFAULT_SCHEMA,
    v3_db_path: Path = DEFAULT_V3_DB,
    out_db_path: Path = DEFAULT_OUT_DB,
    projects_json: Path = DEFAULT_PROJECTS_JSON,
    perf_json: Path = DEFAULT_PERF_JSON,
) -> Dict[str, int]:
    """Build a fresh Schema v4 SQLite database from unified parsed JSON files."""
    if out_db_path.exists():
        out_db_path.unlink()
    out_db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(out_db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(schema_path.read_text(encoding="utf-8"))

    # 1. Preserve highway_geometry cache from v3 DB if available
    geom_copied = 0
    if v3_db_path.exists():
        v3_conn = sqlite3.connect(str(v3_db_path))
        geom_rows = v3_conn.execute(
            "SELECT nh_number, geometry_json, total_length_km, fetched_at FROM highway_geometry"
        ).fetchall()
        v3_conn.close()
        conn.executemany(
            "INSERT OR IGNORE INTO highway_geometry (nh_number, geometry_json, total_length_km, fetched_at) VALUES (?, ?, ?, ?)",
            geom_rows,
        )
        geom_copied = len(geom_rows)

    now_iso = datetime.now(timezone.utc).isoformat()
    projects = json.loads(projects_json.read_text(encoding="utf-8"))
    perf_rows = json.loads(perf_json.read_text(encoding="utf-8")) if perf_json.exists() else []

    # Sort chronologically so canonical_projects & status_history build forward in time
    projects.sort(key=lambda r: (r.get("calendar_month") or "", r.get("snapshot_date") or "", r.get("snapshot_key") or ""))

    entity_cache: Dict[Tuple[str, str], int] = {}
    canonical_by_key: Dict[str, str] = {}
    canonical_candidates: List[Dict] = []

    def get_or_create_entity(name: str, entity_type: str) -> int:
        norm = normalize_name(name)
        key = (norm, entity_type)
        if key in entity_cache:
            return entity_cache[key]
        cur = conn.execute(
            "INSERT INTO entities (name, normalized_name, entity_type) VALUES (?, ?, ?)",
            (name, norm, entity_type),
        )
        eid = cur.lastrowid
        entity_cache[key] = eid
        return eid

    snap_count = 0
    review_count = 0

    for row in projects:
        mode = normalize_mode(row.get("mode_raw"))
        is_concession = None
        if mode:
            is_concession = mode in CONCESSION_MODES or "BOT" in mode.upper() or "HAM" in mode.upper()
            conn.execute(
                "INSERT OR IGNORE INTO modes (name, is_concession_default) VALUES (?, ?)",
                (mode, int(bool(is_concession))),
            )

        # Canonical matching
        pkey = make_project_key(row)
        canon_id = canonical_by_key.get(pkey)
        review_candidate = None
        review_reason = None

        if canon_id is None:
            matches = find_fuzzy_candidates(row, canonical_candidates, threshold=78.0)
            if matches:
                best_cand, score = matches[0]
                if score >= 90.0:
                    canon_id = best_cand["canonical_project_id"]
                else:
                    review_candidate = best_cand["canonical_project_id"]
                    review_reason = f"fuzzy_name_score={score:.1f}"

        if canon_id is None:
            canon_id = f"CAN-{pkey}"
            canonical_by_key[pkey] = canon_id
            cand_record = dict(row)
            cand_record["canonical_project_id"] = canon_id
            canonical_candidates.append(cand_record)
            conn.execute(
                """
                INSERT INTO canonical_projects (
                  canonical_project_id, current_status, current_corridor_name,
                  first_seen_date, last_seen_date
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    canon_id,
                    row["status"],
                    row.get("corridor_name"),
                    row["snapshot_date"],
                    row["snapshot_date"],
                ),
            )

        # Insert snapshot
        conn.execute(
            """
            INSERT OR IGNORE INTO project_snapshots (
              snapshot_key, sr_no_source, source_document, snapshot_date,
              source_pdf_filename, source_pdf_report_date, source_pdf_normalized, source_pdf_page,
              financial_year, report_category, calendar_month, status, canonical_project_id,
              project_name_raw, corridor_name, total_length_km, chainage_start_km, chainage_end_km,
              loa_date_civil_work, appointed_date_contractor, agreement_date_contractor,
              scheduled_completion_date, likely_completion_date, o_and_m_end_date, completion_date,
              total_awarded_cost_cr, cumulative_phys_progress_pct, cumulative_fin_progress_pct,
              cumulative_length_completed_km, current_project_stage, piu, project_type,
              mode_raw, is_concession, lanes_raw, lanes_min, lanes_max, has_paved_shoulder, ingested_at
            ) VALUES (
              ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
              ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            """,
            (
                row["snapshot_key"],
                row["sr_no_source"],
                row["source_document"],
                row["snapshot_date"],
                row.get("source_pdf_filename"),
                row.get("source_pdf_report_date"),
                row.get("source_pdf_normalized"),
                row.get("source_pdf_page"),
                row.get("financial_year"),
                row.get("report_category"),
                row.get("calendar_month"),
                row["status"],
                canon_id,
                row.get("project_name_raw"),
                row.get("corridor_name"),
                row.get("total_length_km"),
                row.get("chainage_start_km"),
                row.get("chainage_end_km"),
                row.get("loa_date_civil_work"),
                row.get("appointed_date_contractor"),
                row.get("agreement_date_contractor"),
                row.get("scheduled_completion_date"),
                row.get("likely_completion_date"),
                row.get("o_and_m_end_date"),
                row.get("completion_date"),
                row.get("total_awarded_cost_cr"),
                row.get("cumulative_phys_progress_pct"),
                row.get("cumulative_fin_progress_pct"),
                row.get("cumulative_length_completed_km"),
                row.get("current_project_stage"),
                row.get("piu"),
                row.get("project_type"),
                mode,
                int(is_concession) if is_concession is not None else None,
                row.get("lanes_raw"),
                row.get("lanes_min"),
                row.get("lanes_max"),
                int(bool(row.get("has_paved_shoulder"))),
                now_iso,
            ),
        )
        snap_count += 1

        # Update canonical_projects pointer & dates
        conn.execute(
            """
            UPDATE canonical_projects
            SET current_status = ?,
                current_corridor_name = COALESCE(?, current_corridor_name),
                current_snapshot_key = ?,
                first_seen_date = MIN(first_seen_date, ?),
                last_seen_date = MAX(last_seen_date, ?)
            WHERE canonical_project_id = ?
            """,
            (
                row["status"],
                row.get("corridor_name"),
                row["snapshot_key"],
                row["snapshot_date"],
                row["snapshot_date"],
                canon_id,
            ),
        )

        # Status history
        conn.execute(
            "INSERT INTO project_status_history (canonical_project_id, status, source_document, snapshot_date) VALUES (?, ?, ?, ?)",
            (canon_id, row["status"], row["source_document"], row["snapshot_date"]),
        )

        # Review queue if medium-confidence candidate existed
        if review_candidate:
            conn.execute(
                "INSERT INTO match_review_queue (snapshot_key, candidate_canonical_project_id, match_reason) VALUES (?, ?, ?)",
                (row["snapshot_key"], review_candidate, review_reason),
            )
            review_count += 1

        # Junctions: NH numbers, states, entities, quality flags
        for nh in row.get("nh_numbers") or []:
            conn.execute(
                "INSERT OR IGNORE INTO project_nh_numbers (snapshot_key, nh_number) VALUES (?, ?)",
                (row["snapshot_key"], nh),
            )

        for st in split_states(row.get("state_raw")):
            conn.execute(
                "INSERT OR IGNORE INTO project_states (snapshot_key, state_name) VALUES (?, ?)",
                (row["snapshot_key"], st),
            )

        # Entities by role
        role_fields = [
            ("concessionaire_or_contractor", "concessionaire" if row["report_category"] in ("completed_pcc_pcod", "awarded_not_start") else "contractor"),
            ("dpr_name", "dpr_consultant"),
            ("ie_ae_sc_name", "ie_ae_sc"),
        ]
        for field, role in role_fields:
            raw_ent = row.get(field)
            if not raw_ent or raw_ent.upper() in ("TBD", "NA", "N/A", "-"):
                continue
            for ent_name in split_entities(raw_ent):
                if not ent_name:
                    continue
                eid = get_or_create_entity(ent_name, role)
                conn.execute(
                    "INSERT OR IGNORE INTO project_entities (snapshot_key, entity_id, role) VALUES (?, ?, ?)",
                    (row["snapshot_key"], eid, role),
                )

        for flag in row.get("quality_flags") or []:
            ftype, _, detail = flag.partition(":")
            conn.execute(
                "INSERT INTO project_quality_flags (snapshot_key, flag_type, detail) VALUES (?, ?, ?)",
                (row["snapshot_key"], ftype, detail or None),
            )

    # Insert agency-level performance metrics
    for pm in perf_rows:
        conn.execute(
            """
            INSERT INTO nhai_performance_snapshots (
              snapshot_date, financial_year, calendar_month, source_pdf,
              metric_key, metric_value, metric_value_num, ingested_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pm["snapshot_date"],
                pm.get("financial_year"),
                pm.get("calendar_month"),
                pm["source_pdf"],
                pm["metric_key"],
                pm.get("metric_value"),
                pm.get("metric_value_num"),
                now_iso,
            ),
        )

    conn.commit()
    canon_count = conn.execute("SELECT COUNT(*) FROM canonical_projects").fetchone()[0]
    conn.close()

    return {
        "snapshots": snap_count,
        "canonical_projects": canon_count,
        "performance_metrics": len(perf_rows),
        "review_queue": review_count,
        "highway_geometry_preserved": geom_copied,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Build NHAI Schema v4 SQLite database.")
    ap.add_argument("--schema", default=str(DEFAULT_SCHEMA))
    ap.add_argument("--v3-db", default=str(DEFAULT_V3_DB))
    ap.add_argument("--out-db", default=str(DEFAULT_OUT_DB))
    ap.add_argument("--projects-json", default=str(DEFAULT_PROJECTS_JSON))
    ap.add_argument("--perf-json", default=str(DEFAULT_PERF_JSON))
    args = ap.parse_args()

    stats = build_v4_db(
        schema_path=Path(args.schema),
        v3_db_path=Path(args.v3_db),
        out_db_path=Path(args.out_db),
        projects_json=Path(args.projects_json),
        perf_json=Path(args.perf_json),
    )
    print(f"Built {args.out_db}: {stats}")


if __name__ == "__main__":
    main()
