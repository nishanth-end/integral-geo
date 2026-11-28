"""Shared SQLite manifest database helpers and schema migrations."""
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path("data/manifest.db")

BASE_SCHEMA = """
CREATE TABLE IF NOT EXISTS source_files (
  id INTEGER PRIMARY KEY,
  url TEXT UNIQUE NOT NULL,
  original_name TEXT,
  local_path TEXT,
  sha256 TEXT,
  source TEXT,            -- 'nhai' | 'wayback' | 'manual' | 'failed'
  status_date TEXT,       -- ISO date read from inside the PDF
  name_date_hint TEXT,    -- raw filename, for comparison only
  category TEXT,          -- legacy: 'under_implementation' | 'other' | 'unknown'
  page_count INTEGER,
  has_text INTEGER,       -- 0 = scanned, needs OCR
  layout_version TEXT,    -- filled in later, when writing parsers
  parse_status TEXT DEFAULT 'pending',
  downloaded_at TEXT
);
"""

MIGRATION_COLUMNS = {
    "tab": "TEXT",
    "financial_year": "TEXT",
    "month": "TEXT",
    "calendar_month": "TEXT",
    "report_category": "TEXT",
    "report_title": "TEXT",
    "normalized_name": "TEXT",
    "size_hint": "TEXT",
    "file_size_bytes": "INTEGER",
    "verified": "INTEGER DEFAULT 0",
}


def get_connection(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open SQLite connection, ensuring base schema and new columns exist."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.executescript(BASE_SCHEMA)

    existing_cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(source_files)").fetchall()
    }
    for col, col_type in MIGRATION_COLUMNS.items():
        if col not in existing_cols:
            conn.execute(f"ALTER TABLE source_files ADD COLUMN {col} {col_type}")
    conn.commit()
    return conn
