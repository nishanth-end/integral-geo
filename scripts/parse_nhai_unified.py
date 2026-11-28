#!/usr/bin/env python3
"""
Header-driven adaptive parser for all NHAI MIS PDFs (2020-21 through 2026-27+).

Handles all 3 structural archetypes:
  1. Project-level grid tables (329 PDFs across 5 project categories)
  2. Borderless text table (2022-23_may_projects_awarded_fy.pdf)
  3. Agency-level 2-column summary sheets (17 nhai_performance PDFs)

Default scope is --state Karnataka (extensible to --state ALL for nationwide).
Outputs:
  - data/processed/unified_projects.json
  - data/processed/unified_performance.json
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pdfplumber

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from identity import normalize_nh
from manifest_db import DEFAULT_DB_PATH, get_connection
from parse_projects import LANE_MAP, extract_chainage, extract_corridor

REPO_ROOT = SCRIPTS_DIR.parent
DEFAULT_OUT_PROJECTS = REPO_ROOT / "data" / "processed" / "unified_projects.json"
DEFAULT_OUT_PERF = REPO_ROOT / "data" / "processed" / "unified_performance.json"

CATEGORY_STATUS_MAP = {
    "balance_for_award": ("BAL", "Balance For Award"),
    "awarded_not_start": ("AWD", "Awarded But Not Started"),
    "under_implementation": ("IMPL", "Under Implementation"),
    "completed_pcc_pcod": ("PCC", "Completed & PCC / PCOD Issued"),
    "projects_awarded_fy": ("PAWD", "Projects Awarded in FY"),
}

FLOAT_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")


def clean_cell(val: Any) -> str:
    """Collapse internal newlines/whitespace and repair known PDF kerning splits."""
    if val is None:
        return ""
    s = re.sub(r"\s+", " ", str(val).replace("\n", " ")).strip()
    return s.replace("Interm ediate", "Intermediate")


def canonicalize_header(col: str) -> str:
    """Map raw PDF column header string (with kerning/typos) to canonical field name."""
    c = re.sub(r"\s+", "", col.lower())
    if c in ("sr.no.", "srno.", "s.no", "sr", "sr.no", "s.no."):
        return "sr_no"
    if c in ("projectname", "strech", "projectstrech"):
        return "project_name"
    if c in ("nh", "nhno", "nh(new)"):
        return "nh"
    if c in ("by", "mode", "modes"):
        return "mode"
    if c in ("totallength", "totallength(km)", "length"):
        return "total_length"
    if c in ("lane", "lanes"):
        return "lanes"
    if c == "state":
        return "state"
    if c in ("ro", "s.ro"):
        return "ro"
    if c in ("dprname", "dprconsultant"):
        return "dpr_name"
    if "loadate" in c:
        return "loa_date"
    if "appointeddate" in c or c in ("startdate", "start/appointeddate"):
        return "start_date"
    if "enddate" in c or "omenddate" in c or "o&menddate" in c:
        return "om_end_date"
    if c == "completiondate":
        return "completion_date"
    if "concession" in c or "concessio" in c:
        return "concessionaire"
    if "awardedcost" in c:
        return "awarded_cost_cr"
    if "currentprojectstage" in c:
        return "current_stage"
    if c == "piu":
        return "piu"
    if c == "projecttype":
        return "project_type"
    if "ie/ae/sc" in c or "ae/ie/sc" in c:
        return "ie_ae_sc"
    if "agreementdate" in c:
        return "agreement_date"
    if "physicalprog" in c:
        return "phys_progress_pct"
    if "financialprog" in c:
        return "fin_progress_pct"
    if "completiom" in c or "completionschedule" in c:
        return "sched_completion"
    if "likelycomp" in c:
        return "likely_completion"
    if "cumulativelength" in c or "cummulativelength" in c:
        return "cum_length_completed"
    return ""


def parse_float(val: str) -> Optional[float]:
    """Extract a float from a numeric cell, returning None for TBD/empty/dash."""
    if not val:
        return None
    s = val.replace(",", "").strip()
    if s.upper() in ("TBD", "NA", "N/A", "-", "--", "NIL"):
        return None
    m = FLOAT_RE.search(s)
    return float(m.group(0)) if m else None


def parse_lanes(lanes_raw: str) -> Tuple[Optional[int], Optional[int], bool]:
    """Return (lanes_min, lanes_max, has_paved_shoulder) from lane code string."""
    if not lanes_raw:
        return None, None, False
    has_ps = "PS" in lanes_raw.upper()
    if lanes_raw in LANE_MAP:
        lmin, lmax = LANE_MAP[lanes_raw]
        return lmin, lmax, has_ps
    m = re.match(r"(\d+)\s*L(?:\s*/\s*(\d+)\s*L)?", lanes_raw, re.I)
    if m:
        lmin = int(m.group(1))
        lmax = int(m.group(2)) if m.group(2) else lmin
        return lmin, lmax, has_ps
    return None, None, has_ps


def is_header_row(cleaned_row: List[str]) -> bool:
    """Detect whether a table row is a column header row (skipping merged banners)."""
    non_empty = [c for c in cleaned_row if c]
    if len(cleaned_row) >= 3 and len(non_empty) < 3:
        return False
    canon = [canonicalize_header(c) for c in cleaned_row]
    # Must contain sr_no or project_name to be a project table header
    return "project_name" in canon or ("sr_no" in canon and sum(1 for x in canon if x) >= 3)


def build_col_map(header_row: List[str]) -> Dict[str, int]:
    """Build {canonical_name: column_index} from a detected header row."""
    col_map: Dict[str, int] = {}
    for idx, cell in enumerate(header_row):
        canon = canonicalize_header(cell)
        if canon and canon not in col_map:
            col_map[canon] = idx
    return col_map


def matches_state(state_val: str, project_name: str, target_state: str) -> bool:
    """Return True if target_state is 'ALL' or matches state_val / project_name."""
    if target_state.upper() == "ALL":
        return True
    needle = target_state.lower()
    if needle in state_val.lower():
        return True
    # Multi-state or missing-state fallback: check project description
    if f"state of {needle}" in project_name.lower() or f"{needle}/" in project_name.lower() or f"/{needle}" in project_name.lower():
        return True
    return False


def parse_nh_list(nh_raw: str) -> Tuple[Optional[str], List[str], List[str]]:
    """Parse NH cell into (primary_nh, all_nhs, quality_flags)."""
    flags = []
    if not nh_raw or nh_raw.upper() in ("TBD", "NA", "N/A", "-", "--"):
        return None, [], flags
    if "," in nh_raw or "/" in nh_raw:
        parts = [p.strip() for p in re.split(r"[,/]", nh_raw) if p.strip()]
        nhs = []
        for p in parts:
            norm = normalize_nh(p)
            if norm and norm not in nhs:
                nhs.append(norm)
        if not nhs:
            flags.append(f"unparseable_nh:{nh_raw}")
            return None, [], flags
        return nhs[0], nhs, flags
    norm = normalize_nh(nh_raw)
    if not norm:
        flags.append(f"unparseable_nh:{nh_raw}")
        return None, [], flags
    return norm, [norm], flags


def extract_grid_pdf(pdf_path: Path, meta: Dict, target_state: str) -> List[Dict]:
    """Parse a project-level grid-table PDF using header-driven column mapping."""
    cat_code, default_status = CATEGORY_STATUS_MAP.get(
        meta["report_category"], ("UNK", meta["report_category"])
    )
    cal_month = meta["calendar_month"] or "unknown"
    snap_date = f"{cal_month}-01" if re.match(r"^\d{4}-\d{2}$", cal_month) else (meta["status_date"] or "1970-01-01")
    if meta["status_date"]:
        snap_date = meta["status_date"]

    rows_out: List[Dict] = []
    col_map: Optional[Dict[str, int]] = None
    row_counter = 0

    with pdfplumber.open(str(pdf_path)) as pdf:
        for page_idx, page in enumerate(pdf.pages, 1):
            tables = page.extract_tables() or []
            for table in tables:
                for raw_row in table:
                    if not raw_row:
                        continue
                    cleaned = [clean_cell(c) for c in raw_row]
                    if not any(cleaned):
                        continue
                    if is_header_row(cleaned):
                        col_map = build_col_map(cleaned)
                        continue
                    # Skip merged banner/footer rows
                    if len([c for c in cleaned if c]) <= 2 and len(cleaned) >= 4:
                        continue
                    if col_map is None:
                        continue

                    def get(field: str) -> str:
                        idx = col_map.get(field)
                        return cleaned[idx] if idx is not None and idx < len(cleaned) else ""

                    sr_raw = get("sr_no")
                    if sr_raw and not re.match(r"^\d+$", sr_raw):
                        continue

                    proj_name = get("project_name")
                    state_raw = get("state") or get("ro")
                    if not proj_name:
                        continue
                    if not matches_state(state_raw, proj_name, target_state):
                        continue

                    row_counter += 1
                    sr_no = int(sr_raw) if sr_raw.isdigit() else row_counter

                    nh_raw = get("nh")
                    primary_nh, nh_list, q_flags = parse_nh_list(nh_raw)
                    c_start, c_end = extract_chainage(proj_name)
                    corridor = extract_corridor(proj_name)
                    lanes_raw = get("lanes")
                    l_min, l_max, has_ps = parse_lanes(lanes_raw)

                    total_len = parse_float(get("total_length"))
                    awarded_cost = parse_float(get("awarded_cost_cr"))
                    phys_pct = parse_float(get("phys_progress_pct"))
                    fin_pct = parse_float(get("fin_progress_pct"))
                    cum_len = parse_float(get("cum_length_completed"))

                    if total_len is None and get("total_length").upper() == "TBD":
                        q_flags.append("tbd_total_length")

                    snapshot_key = f"{cat_code}-{sr_no}-{cal_month}-{row_counter}"
                    rows_out.append({
                        "snapshot_key": snapshot_key,
                        "sr_no_source": sr_no,
                        "source_document": meta["normalized_name"],
                        "source_pdf_filename": meta["original_name"],
                        "source_pdf_normalized": meta["normalized_name"],
                        "source_pdf_page": page_idx,
                        "snapshot_date": snap_date,
                        "source_pdf_report_date": meta["status_date"],
                        "financial_year": meta["financial_year"],
                        "report_category": meta["report_category"],
                        "calendar_month": meta["calendar_month"],
                        "status": default_status,
                        "project_name_raw": proj_name,
                        "corridor_name": corridor,
                        "total_length_km": total_len,
                        "chainage_start_km": c_start,
                        "chainage_end_km": c_end,
                        "loa_date_civil_work": get("loa_date") or None,
                        "appointed_date_contractor": get("start_date") or None,
                        "agreement_date_contractor": get("agreement_date") or None,
                        "scheduled_completion_date": get("sched_completion") or None,
                        "likely_completion_date": get("likely_completion") or None,
                        "o_and_m_end_date": get("om_end_date") or None,
                        "completion_date": get("completion_date") or None,
                        "total_awarded_cost_cr": awarded_cost,
                        "cumulative_phys_progress_pct": phys_pct,
                        "cumulative_fin_progress_pct": fin_pct,
                        "cumulative_length_completed_km": cum_len,
                        "current_project_stage": get("current_stage") or None,
                        "piu": get("piu") or None,
                        "project_type": get("project_type") or None,
                        "mode_raw": get("mode") or None,
                        "lanes_raw": lanes_raw or None,
                        "lanes_min": l_min,
                        "lanes_max": l_max,
                        "has_paved_shoulder": has_ps,
                        "nh_number": primary_nh,
                        "nh_numbers": nh_list,
                        "state_raw": state_raw or None,
                        "concessionaire_or_contractor": get("concessionaire") or None,
                        "dpr_name": get("dpr_name") or None,
                        "ie_ae_sc_name": get("ie_ae_sc") or None,
                        "quality_flags": q_flags,
                    })
    return rows_out


def extract_performance_pdf(pdf_path: Path, meta: Dict) -> List[Dict]:
    """Parse 2-column agency-level NHAI performance summary PDF."""
    cal_month = meta["calendar_month"] or "unknown"
    snap_date = meta["status_date"] or (f"{cal_month}-01" if re.match(r"^\d{4}-\d{2}$", cal_month) else "1970-01-01")
    metrics: List[Dict] = []

    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables() or []:
                for row in table:
                    if not row:
                        continue
                    cleaned = [clean_cell(c) for c in row if clean_cell(c)]
                    if len(cleaned) >= 2:
                        key, val = cleaned[0], cleaned[1]
                        if key.lower() in ("agency:", "particulars", "sr. no."):
                            continue
                        metrics.append({
                            "snapshot_date": snap_date,
                            "financial_year": meta["financial_year"],
                            "calendar_month": meta["calendar_month"],
                            "source_pdf": meta["normalized_name"],
                            "metric_key": key,
                            "metric_value": val,
                            "metric_value_num": parse_float(val),
                        })
    return metrics


def run_unified_parse(
    db_path: Path = DEFAULT_DB_PATH,
    out_projects: Path = DEFAULT_OUT_PROJECTS,
    out_perf: Path = DEFAULT_OUT_PERF,
    target_state: str = "Karnataka",
    limit: Optional[int] = None,
) -> Dict[str, int]:
    """Parse all downloaded PDFs in manifest.db into unified JSON outputs."""
    conn = get_connection(db_path)
    rows = conn.execute(
        """
        SELECT * FROM source_files
        WHERE source IN ('nhai', 'wayback', 'manual') AND local_path IS NOT NULL
        ORDER BY calendar_month ASC, report_category ASC
        """
    ).fetchall()
    conn.close()

    seen_sha = set()
    all_projects: List[Dict] = []
    all_perf: List[Dict] = []
    skipped_dupes = 0
    processed_pdfs = 0

    for idx, r in enumerate(rows, 1):
        if limit is not None and processed_pdfs >= limit:
            break
        sha = r["sha256"]
        if sha and sha in seen_sha:
            skipped_dupes += 1
            continue
        if sha:
            seen_sha.add(sha)

        pdf_path = REPO_ROOT / r["local_path"]
        if not pdf_path.exists():
            continue

        meta = dict(r)
        processed_pdfs += 1

        if meta["report_category"] == "nhai_performance":
            all_perf.extend(extract_performance_pdf(pdf_path, meta))
        else:
            all_projects.extend(extract_grid_pdf(pdf_path, meta, target_state=target_state))

        if processed_pdfs % 50 == 0:
            print(f"  Parsed {processed_pdfs} PDFs -> {len(all_projects)} project rows, {len(all_perf)} perf metrics...")

    out_projects.parent.mkdir(parents=True, exist_ok=True)
    out_projects.write_text(json.dumps(all_projects, indent=2), encoding="utf-8")
    out_perf.write_text(json.dumps(all_perf, indent=2), encoding="utf-8")

    return {
        "pdfs_parsed": processed_pdfs,
        "skipped_duplicate_sha": skipped_dupes,
        "project_rows": len(all_projects),
        "performance_metrics": len(all_perf),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Adaptive header-driven parser for all NHAI MIS PDFs.")
    ap.add_argument("--db", default=str(DEFAULT_DB_PATH), help="manifest.db path")
    ap.add_argument("--out-projects", default=str(DEFAULT_OUT_PROJECTS))
    ap.add_argument("--out-perf", default=str(DEFAULT_OUT_PERF))
    ap.add_argument("--state", default="Karnataka", help="State filter (e.g. 'Karnataka' or 'ALL')")
    ap.add_argument("--limit", type=int, default=None, help="Max PDFs to parse (for testing)")
    args = ap.parse_args()

    stats = run_unified_parse(
        db_path=Path(args.db),
        out_projects=Path(args.out_projects),
        out_perf=Path(args.out_perf),
        target_state=args.state,
        limit=args.limit,
    )
    print(f"Parse complete ({args.state}): {stats}")


if __name__ == "__main__":
    main()
