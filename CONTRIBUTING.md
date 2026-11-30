# Contributing to Integral Geo (NHAI Karnataka)

Thanks for helping map India's National Highway projects! The PDF ingestion, schema, and canonical project tracking are already built — **the main open challenge is accurate, verifiable geocoding of projects onto Karnataka's highway network.**

---

## The Core Geocoding Problem

NHAI reports projects using free-text descriptions, NH numbers (often pre-2010 legacy numbers like `NH-4`, `NH-17`, `NH-206`), and kilometer chainages (`Km 340.000 to Km 403.400`).

Naive linear interpolation fails because:
1. **Chainage systems reset** at state borders, bypasses, and old/new NH renumberings.
2. **OSM highway ways** are split into dual carriageways, ramps, and disconnected components.
3. **Many rows lack chainages** or are **point structures** (VUPs, flyovers, blackspots) embedded inside a longer parent stretch description.

### Recommended Approach: NH-First Graph + Project Highlighting

Instead of calibrating isolated points blindly:
1. **Build a clean Karnataka National Highway base graph** from OpenStreetMap (`data/osm_cache/` or Overpass), keeping exact `ref` matches inside Karnataka and collapsing parallel dual carriageways.
2. **Highlight projects onto that NH graph** using the best available signal:
   - **Corridor endpoints (`>= 2` named places):** snap both endpoints onto the same NH component and extract the shortest path (gated by `±30%` length agreement when chainage/length exists).
   - **Point structures (VUP / LVUP / VOP / flyover / blackspot):** extract the structure's own chainage/place name (never draw the parent stretch as a line) and place as a `Point`.
   - **Calibrated chainage interpolation:** only within a verified, single-component `(direction, offset)` cluster (`>= 3` distinct anchors, leave-one-out error `<= 15 km`).

---

## Quick Start for Geocoding Contributors

You don't need to touch PDFs or `pdfplumber` to work on geocoding. Start directly from the lightweight seed files:
- **`data/geocoding_seed.csv`** (for QGIS, pandas, DuckDB, spreadsheets)
- **`data/geocoding_seed.json`** (for Python/JS scripts)

Or query the full SQLite database **`data/nhai_karnataka_v4.db`** (see [schema/schema_v4.sql](schema/schema_v4.sql)).

### Regenerating the Seed
```bash
.venv/bin/python3 scripts/export_geocoding_seed.py
```

### Seed Columns
| Column | Meaning |
|---|---|
| `canonical_project_id` | Stable project ID (`CAN-...`) |
| `current_status` | Latest lifecycle status (`Under Implementation`, `Completed & PCC / PCOD Issued`, etc.) |
| `project_type` | `construction`, `blackspot_safety`, `flyover_bridge_structure`, `strengthening_rehab`, `o_and_m_routine`, `consultancy_dpr`, `incident_management`, `unclassified` |
| `nh_numbers` | Extracted NH/NE tags (may include legacy pre-2010 numbers) |
| `project_name_raw` | Full cleaned project text from the latest NHAI MIS report |
| `chainage_start_km`, `chainage_end_km` | Parsed chainage range (`null` if missing) |
| `total_length_km` | Reported project length in km |
| `source_pdf_normalized`, `source_pdf_page` | Exact PDF & page for source verification |

---

## Output Contract for Geocoding PRs

A geocoding submission should produce GeoJSON features (or a mapping keyed by `canonical_project_id`) with:
- **`geometry`**: `LineString` (along actual NH centerline, not a straight line) or `Point` (for single-location structures/blackspots)
- **`geocode_method`**: clear method label (e.g. `endpoint_graph_path`, `nominatim_place_snap`, `calibrated_chainage_interpolation`)
- **`geocode_confidence`**: `verified` / `approximate` / `unplaced`
- **Honest unplaced list**: if a project cannot be placed reliably (missing NH, missing place & chainage, or outside Karnataka), leave it unplaced with a plain-language reason rather than guessing.

---

## Verification & PR Checklist

1. **Run unit tests** before opening a PR:
   ```bash
   .venv/bin/pytest tests/ -v
   ```
2. **Verify against independent checkpoints:** Any new geocoding method should report errors against independent OSM/Nominatim coordinates (e.g. named bridges, junctions, toll plazas not used as calibration anchors).
3. **Never guess or fabricate coordinates:** A project honestly marked unplaced is always better than a wrong line on the map.
4. **Keep large raw PDFs out of git:** Do not commit files under `data/raw/*.pdf`.
