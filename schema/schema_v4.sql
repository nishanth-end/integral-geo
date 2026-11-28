-- ============================================================================
-- NHAI Road Accountability Tracker — Schema v4 (Unified Multi-Year Schema)
-- Extends Schema v3 additively to accommodate all 6 NHAI MIS report categories
-- across all Financial Years (2020-21 to 2026-27+) and all layout eras.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ----------------------------------------------------------------------------
-- LAYER 1: project_snapshots — immutable record of what one source document
-- said about one project row on one date. Never edited or merged after insert.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS project_snapshots (
    snapshot_key                    TEXT PRIMARY KEY,   -- {CAT_CODE}-{sr_no}-{cal_month}-{row_idx}
    sr_no_source                    INTEGER NOT NULL,
    source_document                 TEXT NOT NULL,
    snapshot_date                   DATE NOT NULL,
    source_pdf_filename             TEXT,
    source_pdf_report_date          DATE,
    source_pdf_normalized           TEXT,
    source_pdf_page                 INTEGER,
    financial_year                  TEXT,
    report_category                 TEXT,
    calendar_month                  TEXT,
    status                          TEXT NOT NULL,
    canonical_project_id            TEXT,               -- nullable until matched
    project_name_raw                TEXT,
    corridor_name                   TEXT,
    total_length_km                 REAL,
    chainage_start_km               REAL,
    chainage_end_km                 REAL,
    loa_date_civil_work             TEXT,
    appointed_date_contractor       TEXT,
    agreement_date_contractor       TEXT,
    scheduled_completion_date       TEXT,
    likely_completion_date          TEXT,
    o_and_m_end_date                TEXT,
    completion_date                 TEXT,
    total_awarded_cost_cr           REAL,
    cumulative_phys_progress_pct    REAL,
    cumulative_fin_progress_pct     REAL,
    cumulative_length_completed_km  REAL,
    current_project_stage           TEXT,
    piu                             TEXT,
    project_type                    TEXT,
    mode_raw                        TEXT REFERENCES modes(name),
    is_concession                   BOOLEAN,
    lanes_raw                       TEXT,
    lanes_min                       INTEGER,
    lanes_max                       INTEGER,
    has_paved_shoulder              BOOLEAN,
    has_multiple_locations          BOOLEAN DEFAULT 0,
    location_mentions_count         INTEGER DEFAULT 0,
    ingested_at                     TEXT NOT NULL,
    lat_start                       REAL,
    lng_start                       REAL,
    lat_end                         REAL,
    lng_end                         REAL,
    geocode_method                  TEXT,
    geocode_confidence              TEXT,
    FOREIGN KEY (canonical_project_id) REFERENCES canonical_projects(canonical_project_id)
);

CREATE INDEX IF NOT EXISTS idx_snapshots_canonical ON project_snapshots(canonical_project_id);
CREATE INDEX IF NOT EXISTS idx_snapshots_date ON project_snapshots(snapshot_date);
CREATE INDEX IF NOT EXISTS idx_snapshots_cat_cal ON project_snapshots(report_category, calendar_month);

-- ----------------------------------------------------------------------------
-- LAYER 2: canonical_projects — one row per real-world physical highway
-- project.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS canonical_projects (
    canonical_project_id            TEXT PRIMARY KEY,
    current_status                  TEXT,
    current_corridor_name           TEXT,
    current_snapshot_key            TEXT REFERENCES project_snapshots(snapshot_key),
    first_seen_date                 DATE,
    last_seen_date                  DATE
);

-- ----------------------------------------------------------------------------
-- project_status_history — tracks observed status transitions over time.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS project_status_history (
    id                              INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_project_id            TEXT NOT NULL REFERENCES canonical_projects(canonical_project_id),
    status                          TEXT NOT NULL,
    source_document                 TEXT NOT NULL,
    snapshot_date                   DATE NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_status_history_project ON project_status_history(canonical_project_id);

-- ----------------------------------------------------------------------------
-- match_review_queue — medium-confidence snapshot-to-canonical matches.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS match_review_queue (
    review_id                       INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_key                    TEXT NOT NULL REFERENCES project_snapshots(snapshot_key),
    candidate_canonical_project_id  TEXT REFERENCES canonical_projects(canonical_project_id),
    match_reason                    TEXT,
    resolution                      TEXT DEFAULT 'pending'
);

-- ----------------------------------------------------------------------------
-- entities & entity_aliases — contractors, concessionaires, DPR consultants,
-- and IE/AE/SC oversight firms in one normalized table.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS entities (
    entity_id                       INTEGER PRIMARY KEY AUTOINCREMENT,
    name                            TEXT NOT NULL,
    normalized_name                 TEXT NOT NULL,
    entity_type                     TEXT NOT NULL   -- 'contractor' | 'concessionaire' | 'dpr_consultant' | 'ie_ae_sc'
);

CREATE INDEX IF NOT EXISTS idx_entities_normalized ON entities(normalized_name);

CREATE TABLE IF NOT EXISTS entity_aliases (
    alias_id                        INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id                       INTEGER NOT NULL REFERENCES entities(entity_id),
    alias_name                      TEXT NOT NULL
);

-- ----------------------------------------------------------------------------
-- modes — insert-only lookup for procurement/execution modes.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS modes (
    name                            TEXT PRIMARY KEY,
    is_concession_default           BOOLEAN DEFAULT 0
);

INSERT OR IGNORE INTO modes (name, is_concession_default) VALUES
    ('EPC', 0), ('HAM', 1), ('BOT Toll', 1), ('BOT Annuity', 1),
    ('Item Rate', 0), ('PBMC', 0), ('InvIT', 0), ('OMT', 0),
    ('TOT', 1), ('Not Applicable', 0), ('TBD', 0), ('BOT', 1), ('Other', 0);

-- ----------------------------------------------------------------------------
-- Junction tables
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS project_entities (
    snapshot_key                    TEXT NOT NULL REFERENCES project_snapshots(snapshot_key),
    entity_id                       INTEGER NOT NULL REFERENCES entities(entity_id),
    role                            TEXT NOT NULL,  -- 'contractor' | 'concessionaire' | 'dpr_consultant' | 'ie_ae_sc'
    PRIMARY KEY (snapshot_key, entity_id, role)
);

CREATE TABLE IF NOT EXISTS project_nh_numbers (
    snapshot_key                    TEXT NOT NULL REFERENCES project_snapshots(snapshot_key),
    nh_number                       TEXT NOT NULL,
    is_state_highway                BOOLEAN DEFAULT 0,
    PRIMARY KEY (snapshot_key, nh_number)
);

CREATE TABLE IF NOT EXISTS project_states (
    snapshot_key                    TEXT NOT NULL REFERENCES project_snapshots(snapshot_key),
    state_name                      TEXT NOT NULL,
    PRIMARY KEY (snapshot_key, state_name)
);

CREATE TABLE IF NOT EXISTS project_quality_flags (
    id                              INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_key                    TEXT NOT NULL REFERENCES project_snapshots(snapshot_key),
    flag_type                       TEXT NOT NULL,
    detail                          TEXT
);

CREATE INDEX IF NOT EXISTS idx_quality_flags_snapshot ON project_quality_flags(snapshot_key);

-- ----------------------------------------------------------------------------
-- nhai_performance_snapshots — agency-level 2-column summary sheets.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS nhai_performance_snapshots (
    id                              INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_date                   DATE NOT NULL,
    financial_year                  TEXT,
    calendar_month                  TEXT,
    source_pdf                      TEXT NOT NULL,
    metric_key                      TEXT NOT NULL,
    metric_value                    TEXT,
    metric_value_num                REAL,
    ingested_at                     TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_perf_date ON nhai_performance_snapshots(calendar_month);

-- ----------------------------------------------------------------------------
-- highway_geometry & engineers
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS highway_geometry (
    nh_number                       TEXT PRIMARY KEY,
    geometry_json                   TEXT NOT NULL,
    total_length_km                 REAL,
    fetched_at                      TEXT
);

CREATE TABLE IF NOT EXISTS engineers (
    engineer_id                     INTEGER PRIMARY KEY AUTOINCREMENT,
    name                            TEXT,
    designation                     TEXT,
    jurisdiction                    TEXT
);

-- ----------------------------------------------------------------------------
-- VIEW: project_lifecycle_summary
-- Answers: when was each canonical project awarded, under implementation,
-- and completed (both from observed monthly transitions and explicit dates).
-- ----------------------------------------------------------------------------
CREATE VIEW IF NOT EXISTS project_lifecycle_summary AS
SELECT
    cp.canonical_project_id,
    cp.current_status,
    cp.current_corridor_name,
    cp.first_seen_date,
    cp.last_seen_date,
    MIN(CASE WHEN psh.status = 'Balance For Award' THEN psh.snapshot_date END) AS first_balance_for_award_date,
    MIN(CASE WHEN psh.status = 'Awarded But Not Started' THEN psh.snapshot_date END) AS first_awarded_date,
    MIN(CASE WHEN psh.status = 'Under Implementation' THEN psh.snapshot_date END) AS first_under_impl_date,
    MIN(CASE WHEN psh.status = 'Completed & PCC / PCOD Issued' THEN psh.snapshot_date END) AS first_completed_date,
    MAX(ps.loa_date_civil_work) AS loa_date_civil_work,
    MAX(ps.appointed_date_contractor) AS appointed_date_contractor,
    MAX(ps.completion_date) AS completion_date,
    MAX(ps.o_and_m_end_date) AS o_and_m_end_date,
    MAX(ps.likely_completion_date) AS likely_completion_date,
    COUNT(DISTINCT ps.snapshot_key) AS total_snapshots
FROM canonical_projects cp
LEFT JOIN project_status_history psh ON cp.canonical_project_id = psh.canonical_project_id
LEFT JOIN project_snapshots ps ON cp.canonical_project_id = ps.canonical_project_id
GROUP BY cp.canonical_project_id;
