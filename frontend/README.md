# Integral Geo Frontend

React + TypeScript + Vite web application for **Integral Geo**, an open-source public infrastructure tracker for NHAI highway projects in Karnataka.

## Stack

- React 19 + TypeScript
- Vite
- React Router v7
- Leaflet (`leaflet`) for interactive spatial mapping
- CSS Modules + CSS custom properties (`src/styles/tokens.css`)
- Vitest + Testing Library
- ESLint + Prettier

## Local Development

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server serves static dataset files directly from `frontend/data/` at `/data/*` (so `scripts/export_full_table.py` and `scripts/export_geojson.py` remain the single source of truth).

## Scripts

```bash
npm run dev           # Start Vite dev server
npm run build         # Typecheck and build production bundle to dist/
npm run preview       # Preview production bundle locally
npm run test          # Run Vitest unit & integration tests
npm run typecheck     # Run TypeScript compiler check
npm run lint          # Run ESLint
npm run format        # Format src/ with Prettier
```

## Environment Variables

Copy `.env.example` to `.env` if you want to override defaults:

- `VITE_DATA_BASE_URL`: Base URL for dataset JSON/GeoJSON/source assets (defaults to `/data`).
- `VITE_REPO_URL`: Optional repository URL displayed in the footer and About page.

## Editing Editorial Copy

All editorial copy and `[CONTENT REQUIRED: ...]` placeholders are centralized in:

- `src/content/editorialContent.ts`

You can edit headlines, introductions, methodology sections, findings drafts, and About copy there without modifying React components.

## Architecture

- `src/app/` — Router, layout shell, document title sync
- `src/pages/` — Overview (`/`), Map (`/map`), Register (`/register`), Project Detail (`/projects/:id`), Findings (`/findings`), Methodology (`/methodology`), About (`/about`)
- `src/features/` — Map canvas, legend, selection panel, filter/sort/pagination helpers
- `src/components/` — Reusable UI primitives, navigation, feedback states
- `src/services/` — Typed fetch wrapper (`api.ts`) and dataset loaders (`projectService.ts`)
- `src/styles/` — Design tokens, typography, global styles
