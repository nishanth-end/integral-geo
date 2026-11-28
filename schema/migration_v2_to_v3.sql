-- ============================================================================
-- NHAI Karnataka Road Accountability Tracker — Migration Script: v2 -> v3
-- Reproducible schema evolution documentation
--
-- v2 Schema: Single flat 'projects' table + 'highway_geometry' cache.
-- v3 Schema: Two-layer Snapshot / Canonical architecture with normalized
--            entities (JV splits & roles), junction tables for multi-NH/state,
--            quality audit flags, and match review queue for time-series deduplication.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- Step 1: Create Schema v3 tables (DDL in schema/schema.sql)
-- (canonical_projects, project_snapshots, project_status_history, entities,
--  project_entities, project_nh_numbers, project_states, project_quality_flags,
--  match_review_queue, modes, highway_geometry)

-- Step 2: Migrate highway_geometry cache from v2 database unchanged:
-- INSERT INTO v3.highway_geometry SELECT * FROM v2.highway_geometry;

-- Step 3: Migrate flat v2 project records into v3 snapshot & canonical layer:
-- For each v2 project:
--   a. Insert raw immutable snapshot into project_snapshots with snapshot_key = 'IMPL-{id}-2026-08-01'
--   b. Insert canonical record into canonical_projects with canonical_project_id = 'CAN-IMPL-{id}'
--   c. Link current_snapshot_key = 'IMPL-{id}-2026-08-01'
--   d. Normalize contractor string into entities table and create junction in project_entities
--   e. Parse and insert highway numbers into project_nh_numbers
--   f. Parse and insert states into project_states
--   g. Record initial status in project_status_history
