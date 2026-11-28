"""Unit tests for the header-driven unified NHAI parser and Schema v4."""
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from parse_nhai_unified import (
    build_col_map,
    canonicalize_header,
    is_header_row,
    matches_state,
    parse_lanes,
)


def test_canonicalize_header_variants():
    assert canonicalize_header("S.no") == "sr_no"
    assert canonicalize_header("Sr. No.") == "sr_no"
    assert canonicalize_header("Project Strech") == "project_name"
    assert canonicalize_header("Strech") == "project_name"
    assert canonicalize_header("NH(New)") == "nh"
    assert canonicalize_header("By") == "mode"
    assert canonicalize_header("Total Lengt h") == "total_length"
    assert canonicalize_header("Concessio naire") == "concessionaire"
    assert canonicalize_header("LOA Date -Civil Work") == "loa_date"
    assert canonicalize_header("Appointed Date/Star t Date- Contracto r") == "start_date"
    assert canonicalize_header("Total Awarded Cost (Rs Cr)") == "awarded_cost_cr"
    assert canonicalize_header("O&M End Date (As per Contract)") == "om_end_date"
    assert canonicalize_header("Current Project Stage") == "current_stage"
    assert canonicalize_header("AE/IE/SC Name") == "ie_ae_sc"


def test_header_detection_skips_banner():
    banner = ["Under Implementation Status as on 01-Oct-2025", "", "", "", "", ""]
    real_hdr = ["Sr. No.", "Project Name", "NH(New)", "Total Length", "Mode", "State"]
    assert not is_header_row(banner)
    assert is_header_row(real_hdr)


def test_reordered_columns_mapping():
    # 2024-06/08 moved State to column 1
    hdr = ["Sr. No.", "State", "Project Name", "Mode", "Lanes", "NH(New)", "Total Length"]
    col_map = build_col_map(hdr)
    assert col_map["state"] == 1
    assert col_map["project_name"] == 2
    assert col_map["nh"] == 5


def test_state_filter_karnataka_and_all():
    assert matches_state("Karnataka", "Some highway", "Karnataka")
    assert matches_state("Maharashtra / Karnataka", "Some highway", "Karnataka")
    assert not matches_state("Tamil Nadu", "Some highway in TN", "Karnataka")
    assert matches_state("Tamil Nadu", "Some highway in TN", "ALL")


def test_parse_lanes():
    assert parse_lanes("4L/6L") == (4, 6, False)
    assert parse_lanes("4L PS") == (4, 4, True)
    assert parse_lanes("Intermediate Lane (IL)") == (1, 2, False)


def test_schema_v4_ddl_loads():
    schema_sql = (ROOT / "schema" / "schema_v4.sql").read_text(encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    conn.executescript(schema_sql)
    tables = {
        r[0]
        for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
        ).fetchall()
    }
    assert "project_snapshots" in tables
    assert "nhai_performance_snapshots" in tables
    assert "project_lifecycle_summary" in tables
    conn.close()
