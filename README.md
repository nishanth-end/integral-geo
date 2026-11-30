# NHAI Karnataka Road Project Tracker

A public, open-source database and map tracking NHAI (National Highways
Authority of India) road projects in Karnataka — their contractors,
execution status, and (eventually) the officials responsible for them.

Built from publicly available NHAI MIS monthly reports. The goal is simple:
give citizens, journalists, and researchers an accessible way to see who is
building what, where, under which contract, and how that compares to reality
on the ground.

## Why

NHAI publishes project data, but it's scattered across hundreds of monthly PDFs
with inconsistent headers, legacy highway numbers, and no longitudinal tracking.
There is currently no free, public tool that ties together **project +
contractor + geography + accountability** for Indian national highways.

## Status

🚧 **Active development — Schema v4 ingestion complete; open for geocoding contributions.**

- [x] Header-driven unified NHAI PDF parser (`scripts/parse_nhai_unified.py`)
- [x] Schema v4 SQLite database (`data/nhai_karnataka_v4.db`): **9,653** project snapshots across **303** monthly PDFs, rolled up into **294** canonical projects
- [x] Stable canonical project identity, status history, entity extraction, and `pytest` suite
- [x] Lightweight geocoding seed exported (`data/geocoding_seed.csv` & `data/geocoding_seed.json`)
- [ ] **Open challenge:** Karnataka NH network graph + accurate project geocoding (see [CONTRIBUTING.md](CONTRIBUTING.md))
- [ ] Updated v4 interactive map export
- [ ] Engineer/official data via RTI (separate track)

## Scope

- **Geography:** Karnataka (`--state Karnataka`, extensible via unified parser)
- **Agency:** NHAI projects across all 5 MIS report categories (*Under Implementation*, *Balance for Award*, *Awarded but Not Started*, *Completed & PCC/PCOD*, *Projects Awarded in FY*)
- **Traceability:** Every snapshot links back to `source_pdf_normalized` and `source_pdf_page`.

## Project structure

```text
integral-geo/
├── data/
│   ├── nhai_karnataka_v4.db   # Schema v4 SQLite database (9,653 snapshots / 294 canonicals)
│   ├── geocoding_seed.csv     # Lightweight 294-project seed for GIS / geocoding contributors
│   ├── geocoding_seed.json    # JSON version of the geocoding seed
│   ├── manifest.db            # PDF download & parse manifest
│   └── osm_cache/             # Cached OSM highway geometries
├── schema/
│   └── schema_v4.sql          # Schema v4 DDL
├── scripts/
│   ├── parse_nhai_unified.py  # Header-driven PDF parser
│   ├── build_database_v4.py   # SQLite v4 builder + canonical rollup
│   ├── identity.py            # NH/state/chainage normalization & key generation
│   └── export_geocoding_seed.py
├── tests/                     # pytest unit test suite
├── frontend/                  # React + TypeScript + Vite editorial web app
├── CONTRIBUTING.md            # How to contribute to geocoding
├── LICENSE                    # GPL-3.0 (code)
└── DATA_LICENSE               # Data license
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt  # or install pdfplumber, rapidfuzz, pytest

# Run unit tests
.venv/bin/pytest tests/ -v

# Regenerate the lightweight geocoding seed from SQLite
.venv/bin/python3 scripts/export_geocoding_seed.py
```

### Frontend development

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173 (serves frontend/data/ at /data)
npm test          # Vitest suite
npm run build     # Production bundle in frontend/dist/
```

See [frontend/README.md](frontend/README.md) for environment variables (`frontend/.env.example`), architecture, and where to edit editorial content (`frontend/src/content/editorialContent.ts`).

## Contributing

**Contributors welcome — especially for GIS / OpenStreetMap / geocoding!**
You do not need to parse PDFs to help. Start with `data/geocoding_seed.csv` or `data/geocoding_seed.json` and read [CONTRIBUTING.md](CONTRIBUTING.md) for the input/output contract and validation rules.

## Data accuracy & methodology

This project prioritizes traceability over completeness. Where source data is
ambiguous, garbled, or incomplete (e.g. malformed NH numbers, missing chainage
information), fields are left as `null` rather than guessed. A missing value
is preferable to a confidently wrong one on a public accountability tool.

## License

- **Code** is licensed under the [GNU General Public License v3.0](LICENSE).
- **Compiled dataset** is licensed separately; see [DATA_LICENSE](DATA_LICENSE).
