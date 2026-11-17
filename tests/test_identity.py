"""
Tests for identity module using real rows from data/nhai_karnataka.db.
No invented test data; no network calls.
"""

import sqlite3
from pathlib import Path
import pytest
from scripts.identity import (
    KEY_VERSION,
    assign_batch_keys,
    find_fuzzy_candidates,
    make_project_key,
    normalize_chainage,
    normalize_name,
    normalize_nh,
    normalize_state_list,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "nhai_karnataka.db"


@pytest.fixture(scope="module")
def db_rows():
    """Load all 100 real project rows from nhai_karnataka.db."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM projects ORDER BY id")
    rows = [dict(r) for r in cursor.fetchall()]
    conn.close()
    return rows


def test_normalize_nh_real_variants():
    # Test real values and variants
    assert normalize_nh("48") == "NH-48"
    assert normalize_nh("NH 48") == "NH-48"
    assert normalize_nh("NH48") == "NH-48"
    assert normalize_nh("NH-48") == "NH-48"
    assert normalize_nh("NE-7") == "NE-7"
    assert normalize_nh("NE 7") == "NE-7"
    assert normalize_nh("NE7") == "NE-7"
    assert normalize_nh("150A") == "NH-150A"
    assert normalize_nh("NH-948A") == "NH-948A"
    # Garbled real row values
    assert normalize_nh("4,44,444") == ""
    assert normalize_nh(None) == ""
    assert normalize_nh("") == ""


def test_normalize_state_list_real():
    # Real multi-state from row 2: 'Karnataka, Maharashtra'
    assert normalize_state_list("Karnataka, Maharashtra") == "Karnataka,Maharashtra"
    assert normalize_state_list("Maharashtra, Karnataka") == "Karnataka,Maharashtra"
    assert normalize_state_list(["Maharashtra", "Karnataka"]) == "Karnataka,Maharashtra"
    assert normalize_state_list("Karnataka") == "Karnataka"
    assert normalize_state_list(None) == ""


def test_normalize_chainage():
    assert normalize_chainage(75.0) == "75.000"
    assert normalize_chainage(555.017) == "555.017"
    assert normalize_chainage("255.77") == "255.770"
    assert normalize_chainage(None) == ""
    assert normalize_chainage("") == ""


def test_normalize_name():
    # Real corridor with em-dash and punctuation
    raw = "Strengthening of Mulbagal–Tayalur–Sundarpalya Road connectin..."
    normalized = normalize_name(raw)
    assert "–" not in normalized
    assert "..." not in normalized
    assert normalized == "strengthening of mulbagal tayalur sundarpalya road connectin"
    assert normalize_name(None) == ""


def test_real_row_missing_nh(db_rows):
    # Real row 16: missing NH number
    row_16 = next(r for r in db_rows if r["id"] == 16)
    assert row_16["nh_number"] is None
    key = make_project_key(row_16)
    assert len(key) == 16
    assert all(c in "0123456789abcdef" for c in key)


def test_real_row_missing_chainage(db_rows):
    # Real row 1: missing chainage
    row_1 = next(r for r in db_rows if r["id"] == 1)
    assert row_1["chainage_start_km"] is None
    assert row_1["chainage_end_km"] is None
    key = make_project_key(row_1)
    assert len(key) == 16
    assert all(c in "0123456789abcdef" for c in key)


def test_real_row_multi_state(db_rows):
    # Real row 2: multi-state
    row_2 = next(r for r in db_rows if r["id"] == 2)
    assert "Maharashtra" in row_2["state_raw"]
    key = make_project_key(row_2)
    assert len(key) == 16


def test_key_excludes_volatile_fields(db_rows):
    # Key must NOT change if contractor, cost, or dates change
    row_7 = next(r for r in db_rows if r["id"] == 7)
    key_orig = make_project_key(row_7)

    modified_row = dict(row_7)
    modified_row["contractor_raw"] = "Completely Different Contractor"
    modified_row["cost"] = 9999.99
    modified_row["status"] = "Completed"
    modified_row["completion_date"] = "2026-12-31"

    key_mod = make_project_key(modified_row)
    assert key_orig == key_mod, "make_project_key must not be affected by contractor/cost/status"


def test_same_pdf_collision_handling(db_rows):
    # Process all 100 rows through batch assignment
    assigned_rows, collisions = assign_batch_keys(db_rows)

    assert len(assigned_rows) == 100
    all_keys = [r["project_key"] for r in assigned_rows]
    # Every assigned key must be unique
    assert len(all_keys) == len(set(all_keys)) == 100

    # Verify that exactly 4 collisions were detected and suffix-handled
    assert len(collisions) == 4
    # Rows 7, 8, 9 collision group
    r7 = next(r for r in assigned_rows if r["id"] == 7)
    r8 = next(r for r in assigned_rows if r["id"] == 8)
    r9 = next(r for r in assigned_rows if r["id"] == 9)
    assert r8["project_key"] == f"{r7['project_key']}-1"
    assert r9["project_key"] == f"{r7['project_key']}-2"

    # Rows 48, 49, 50 collision group
    r48 = next(r for r in assigned_rows if r["id"] == 48)
    r49 = next(r for r in assigned_rows if r["id"] == 49)
    r50 = next(r for r in assigned_rows if r["id"] == 50)
    assert r49["project_key"] == f"{r48['project_key']}-1"
    assert r50["project_key"] == f"{r48['project_key']}-2"


def test_fuzzy_candidate_matching(db_rows):
    # Test fuzzy candidate matching on row 4 vs row 5 (both 'Hubli-Haveri Section' on NH-48)
    row_4 = next(r for r in db_rows if r["id"] == 4)
    row_5 = next(r for r in db_rows if r["id"] == 5)

    candidates = find_fuzzy_candidates(row_4, db_rows, threshold=80.0)
    candidate_ids = [c[0]["id"] for c in candidates]
    # Row 4 itself is in candidates with 100% score, and row 5 should be present
    assert row_5["id"] in candidate_ids
