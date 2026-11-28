"""
Parser for the 2020 NHAI Archive (Status as on 26 June 2020):
1. 01CompletedPCCPCODIssuedmay.pdf (PCC)
2. 02UImay.pdf (IMPL)
3. 03AwardedButNotStart.pdf (AWD)
4. 04BFAmay.pdf (BAL)

Extracts Karnataka-only project records, normalizes legacy and bare NH designations,
extracts physical milestone chainages, and structures snapshots for time-series matching.
"""

import json
import re
from pathlib import Path
import pdfplumber

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw_2020"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_JSON = PROCESSED_DIR / "karnataka_2020_parsed.json"

REPORT_DATE = "2020-06-26"


def clean_text(t: str) -> str:
    if not t:
        return ""
    return " ".join(str(t).split())


def parse_float(val: str):
    if not val:
        return None
    val_clean = clean_text(val).replace(",", "")
    m = re.search(r"[-+]?[0-9]*\.?[0-9]+", val_clean)
    if m:
        try:
            return float(m.group(0))
        except ValueError:
            return None
    return None


def parse_chainage(text: str):
    if not text:
        return None, None
    t = clean_text(text)
    
    # 1. Pattern: from km 0.00 to km 26.400 / km. 515.00 to km. 592.24 / km 0.00 - km 4.265
    m = re.search(r"(?:km|ch|chainage)\.?\s*([0-9]+(?:\.[0-9]+)?)\s*(?:to|-|–)\s*(?:km|ch|chainage)?\.?\s*([0-9]+(?:\.[0-9]+)?)", t, re.IGNORECASE)
    if m:
        try:
            return float(m.group(1)), float(m.group(2))
        except ValueError:
            pass

    # 2. Pattern: (Km 340) to Hubli (Km 403.400)
    m = re.search(r"\(?km\.?\s*([0-9]+(?:\.[0-9]+)?)\)?\s*(?:to|–|-)[^\d]*\(?km\.?\s*([0-9]+(?:\.[0-9]+)?)\)?", t, re.IGNORECASE)
    if m:
        try:
            return float(m.group(1)), float(m.group(2))
        except ValueError:
            pass

    # 3. Pattern: Ch. 214.260 - Ch. 247.31
    m = re.search(r"Ch\.?\s*([0-9]+(?:\.[0-9]+)?)\s*-\s*Ch\.?\s*([0-9]+(?:\.[0-9]+)?)", t, re.IGNORECASE)
    if m:
        try:
            return float(m.group(1)), float(m.group(2))
        except ValueError:
            pass

    # 4. Pattern: from Km 121.900 (Banawara) to Km 170.415
    m = re.search(r"Km\.?\s*([0-9]+(?:\.[0-9]+)?)[^K\d]*to\s*Km\.?\s*([0-9]+(?:\.[0-9]+)?)", t, re.IGNORECASE)
    if m:
        try:
            return float(m.group(1)), float(m.group(2))
        except ValueError:
            pass

    return None, None


def normalize_nh(nh_raw: str, text: str):
    raw_s = clean_text(nh_raw).upper() if nh_raw else ""
    
    # Check if raw_s has NH designation
    if raw_s and raw_s != "NULL" and raw_s != "NONE" and raw_s != "-":
        # Handle multiple like "766E & 766EE" or "48"
        nh_parts = re.split(r"[,/&;]+", raw_s)
        cleaned_parts = []
        for p in nh_parts:
            p = p.strip()
            if not p:
                continue
            if p.startswith("NE-") or p.startswith("SH-"):
                cleaned_parts.append(p)
            elif p.startswith("NH-") or p.startswith("NH "):
                cleaned_parts.append(re.sub(r"^NH[-\s]*", "NH-", p))
            elif re.match(r"^[0-9]+[A-Z]*$", p):
                cleaned_parts.append(f"NH-{p}")
            else:
                cleaned_parts.append(p)
        if cleaned_parts:
            return cleaned_parts[0], cleaned_parts

    # If no NH in column, search text
    found = re.findall(r"\b(?:NH|National Highway)[-\s]*([0-9]+[A-Za-z]*)", text or "", re.IGNORECASE)
    if found:
        nhs = [f"NH-{num.upper()}" for num in found]
        return nhs[0], list(dict.fromkeys(nhs))

    return "NO-NH", ["NO-NH"]


def parse_completed_pcc(filepath: Path):
    print(f"Parsing 2020 Completed & PCC from {filepath.name}...")
    results = []
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for t in tables:
                for r in t:
                    if not r or not r[0]:
                        continue
                    sr_str = str(r[0]).strip()
                    if not sr_str.isdigit():
                        continue
                    # Cols: 0:Sr, 1:Strech, 2:nh, 3:By, 4:Length, 5:StartDate, 6:EndDate, 7:Concessionaire, 8:State
                    if len(r) < 9:
                        continue
                    state = clean_text(r[8])
                    if "karnataka" not in state.lower():
                        continue

                    sr = int(sr_str)
                    corridor_raw = clean_text(r[1])
                    primary_nh, all_nhs = normalize_nh(r[2], corridor_raw)
                    ch_s, ch_e = parse_chainage(corridor_raw)
                    length_km = parse_float(r[4])
                    start_date = clean_text(r[5])
                    end_date = clean_text(r[6])
                    concessionaire = clean_text(r[7])

                    results.append({
                        "snapshot_key": f"PCC20-{sr}-{REPORT_DATE}",
                        "sr_no_source": sr,
                        "source_document": filepath.name,
                        "source_pdf_filename": filepath.name,
                        "source_pdf_report_date": REPORT_DATE,
                        "snapshot_date": REPORT_DATE,
                        "status": "Completed & PCC / PCOD Issued",
                        "project_name_raw": corridor_raw,
                        "corridor_name": corridor_raw,
                        "nh_number": primary_nh,
                        "nh_numbers": all_nhs,
                        "total_length_km": length_km,
                        "chainage_start_km": ch_s,
                        "chainage_end_km": ch_e,
                        "appointed_date_contractor": start_date if start_date != "(NULL)" else None,
                        "end_date_contract": end_date if end_date != "(NULL)" else None,
                        "concessionaire_or_contractor": concessionaire if concessionaire != "(NULL)" else None,
                        "dpr_name": None,
                        "entity_role": "concessionaire",
                        "state_raw": state,
                        "states": ["Karnataka"]
                    })
    return results


def parse_under_implementation(filepath: Path):
    print(f"Parsing 2020 Under Implementation from {filepath.name}...")
    results = []
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for t in tables:
                for r in t:
                    if not r or not r[0]:
                        continue
                    sr_str = str(r[0]).strip()
                    if not sr_str.isdigit():
                        continue
                    # Cols: 0:Sr, 1:Strech, 2:nh, 3:By, 4:Length, 5:StartDate, 6:EndDate, 7:Concessionaire, 8:State
                    if len(r) < 9:
                        continue
                    state = clean_text(r[8])
                    if "karnataka" not in state.lower():
                        continue

                    sr = int(sr_str)
                    corridor_raw = clean_text(r[1])
                    primary_nh, all_nhs = normalize_nh(r[2], corridor_raw)
                    ch_s, ch_e = parse_chainage(corridor_raw)
                    length_km = parse_float(r[4])
                    start_date = clean_text(r[5])
                    end_date = clean_text(r[6])
                    concessionaire = clean_text(r[7])

                    results.append({
                        "snapshot_key": f"IMPL20-{sr}-{REPORT_DATE}",
                        "sr_no_source": sr,
                        "source_document": filepath.name,
                        "source_pdf_filename": filepath.name,
                        "source_pdf_report_date": REPORT_DATE,
                        "snapshot_date": REPORT_DATE,
                        "status": "Under Implementation",
                        "project_name_raw": corridor_raw,
                        "corridor_name": corridor_raw,
                        "nh_number": primary_nh,
                        "nh_numbers": all_nhs,
                        "total_length_km": length_km,
                        "chainage_start_km": ch_s,
                        "chainage_end_km": ch_e,
                        "appointed_date_contractor": start_date if start_date != "(NULL)" else None,
                        "end_date_contract": end_date if end_date != "(NULL)" else None,
                        "concessionaire_or_contractor": concessionaire if concessionaire != "(NULL)" else None,
                        "dpr_name": None,
                        "entity_role": "contractor",
                        "state_raw": state,
                        "states": ["Karnataka"]
                    })
    return results


def parse_awarded_not_started(filepath: Path):
    print(f"Parsing 2020 Awarded But Not Started from {filepath.name}...")
    results = []
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for t in tables:
                for r in t:
                    if not r or not r[0]:
                        continue
                    sr_str = str(r[0]).strip()
                    if not sr_str.isdigit():
                        continue
                    # Cols: 0:Sr, 1:Strech, 2:NH, 3:By, 4:Length, 5:LoADate, 6:Concessionaire, 7:State
                    if len(r) < 8:
                        continue
                    state = clean_text(r[7])
                    if "karnataka" not in state.lower():
                        continue

                    sr = int(sr_str)
                    corridor_raw = clean_text(r[1])
                    primary_nh, all_nhs = normalize_nh(r[2], corridor_raw)
                    ch_s, ch_e = parse_chainage(corridor_raw)
                    length_km = parse_float(r[4])
                    loa_date = clean_text(r[5])
                    concessionaire = clean_text(r[6])

                    results.append({
                        "snapshot_key": f"AWD20-{sr}-{REPORT_DATE}",
                        "sr_no_source": sr,
                        "source_document": filepath.name,
                        "source_pdf_filename": filepath.name,
                        "source_pdf_report_date": REPORT_DATE,
                        "snapshot_date": REPORT_DATE,
                        "status": "Awarded But Not Started",
                        "project_name_raw": corridor_raw,
                        "corridor_name": corridor_raw,
                        "nh_number": primary_nh,
                        "nh_numbers": all_nhs,
                        "total_length_km": length_km,
                        "chainage_start_km": ch_s,
                        "chainage_end_km": ch_e,
                        "loa_date_civil_work": loa_date if loa_date != "(NULL)" else None,
                        "concessionaire_or_contractor": concessionaire if concessionaire != "(NULL)" else None,
                        "dpr_name": None,
                        "entity_role": "concessionaire",
                        "state_raw": state,
                        "states": ["Karnataka"]
                    })
    return results


def parse_balance_for_award(filepath: Path):
    """
    Parses Balance For Award (04BFAmay.pdf).
    
    KNOWN LIMITATION & LESSON LEARNED:
    Historical NHAI documents for Balance For Award often lack an explicit 'State' column,
    providing only an administrative Regional Office ('RO') field. Relying on 'RO-Bengaluru'
    as a pure proxy for Karnataka is insufficient and error-prone:
      1. Regional Offices frequently administer border packages situated wholly inside neighboring
         states (e.g. 'Tamil Nadu Portion - Hosur - Sarjapura', or packages starting and ending in TN).
      2. Inter-state highway projects administered under other ROs (e.g. RO-Vijayawada) may have
         their starting/ending packages inside Karnataka (e.g. Bethamangala in Karnataka to Byreddypalli).
    
    RULE:
    Always perform a secondary text-scan verification pass over the project description:
      - Exclude packages explicitly designated as another state's portion or starting/ending
        entirely outside the target state.
      - Tag genuine cross-border projects with all relevant states (e.g. ['Karnataka', 'Tamil Nadu']).
    """
    print(f"Parsing 2020 Balance For Award from {filepath.name}...")
    results = []
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for t in tables:
                for r in t:
                    if not r or not r[0]:
                        continue
                    sr_str = str(r[0]).strip()
                    if not sr_str.isdigit():
                        continue
                    # Cols: 0:Sr, 1:RO, 2:Project Strech, 3:NH, 4:Length, 5:Lane, 6:Mode, 7:DPR Consultant
                    if len(r) < 8:
                        continue
                    ro = clean_text(r[1])
                    corridor_raw = clean_text(r[2])
                    corridor_lower = corridor_raw.lower()

                    # Preliminary check: Belongs to RO-Bengaluru or text mentions Karnataka
                    is_candidate = ("bengaluru" in ro.lower() or "bangalore" in ro.lower() or
                                    "karnataka" in corridor_lower or " knt " in corridor_lower)
                    if not is_candidate:
                        continue

                    # SECONDARY VERIFICATION PASS (Text Scan):
                    # 1. Exclude packages explicitly labeled as another state's portion
                    if "tamil nadu portion" in corridor_lower or "(tamil nadu" in corridor_lower:
                        print(f"  [EXCLUDED NON-KARNATAKA] Sr {sr_str}: Explicit Tamil Nadu portion -> {corridor_raw}")
                        continue

                    # 2. Exclude packages starting and ending outside Karnataka (e.g. Belagondapalli (TN) to TN/KNT border)
                    if re.search(r"belagondapalli\s*\(tn\)\s*to\s*tn/knt\s*border", corridor_lower, re.IGNORECASE):
                        print(f"  [EXCLUDED NON-KARNATAKA] Sr {sr_str}: Wholly inside Tamil Nadu -> {corridor_raw}")
                        continue

                    # 3. Detect multi-state cross-border projects
                    states = ["Karnataka"]
                    if "tamil nadu" in corridor_lower or "belagondapalli" in corridor_lower or "(tn)" in corridor_lower:
                        if "Tamil Nadu" not in states:
                            states.append("Tamil Nadu")
                    if "byreddypalli" in corridor_lower or "andhra" in corridor_lower or " ap " in corridor_lower or "ap/" in corridor_lower:
                        if "Andhra Pradesh" not in states:
                            states.append("Andhra Pradesh")

                    sr = int(sr_str)
                    primary_nh, all_nhs = normalize_nh(r[3], corridor_raw)
                    ch_s, ch_e = parse_chainage(corridor_raw)
                    length_km = parse_float(r[4])
                    lanes_raw = clean_text(r[5])
                    mode_raw = clean_text(r[6])
                    dpr_consultant = clean_text(r[7])

                    results.append({
                        "snapshot_key": f"BAL20-{sr}-{REPORT_DATE}",
                        "sr_no_source": sr,
                        "source_document": filepath.name,
                        "source_pdf_filename": filepath.name,
                        "source_pdf_report_date": REPORT_DATE,
                        "snapshot_date": REPORT_DATE,
                        "status": "Balance For Award",
                        "project_name_raw": corridor_raw,
                        "corridor_name": corridor_raw,
                        "nh_number": primary_nh,
                        "nh_numbers": all_nhs,
                        "total_length_km": length_km,
                        "chainage_start_km": ch_s,
                        "chainage_end_km": ch_e,
                        "lanes_raw": lanes_raw if lanes_raw != "(NULL)" else None,
                        "mode_raw": mode_raw if mode_raw != "(NULL)" else None,
                        "concessionaire_or_contractor": None,
                        "dpr_name": dpr_consultant if dpr_consultant != "(NULL)" else None,
                        "entity_role": "dpr_consultant",
                        "state_raw": ", ".join(states),
                        "states": states
                    })
    return results


def main():
    def get_file(f1, f2):
        for candidate in [RAW_DIR / f1, RAW_DIR / f2, BASE_DIR / "data" / "raw" / f1, BASE_DIR / "data" / "raw" / f2]:
            if candidate.exists():
                return candidate
        raise FileNotFoundError(f"Cannot find {f1} or {f2}")

    pcc_file = get_file("01CompletedPCCPCODIssuedmay.pdf", "01CompletedPCCPCODIssuedmay2020.pdf")
    impl_file = get_file("02UImay.pdf", "02UImay2020.pdf")
    awd_file = get_file("03AwardedButNotStart.pdf", "03AwardedButNotStart2020.pdf")
    bal_file = get_file("04BFAmay.pdf", "04BFAmay2020.pdf")

    all_2020 = []
    all_2020.extend(parse_completed_pcc(pcc_file))
    all_2020.extend(parse_under_implementation(impl_file))
    all_2020.extend(parse_awarded_not_started(awd_file))
    all_2020.extend(parse_balance_for_award(bal_file))

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_2020, f, indent=2)

    print("=" * 80)
    print(f"2020 PARSING COMPLETE: Total {len(all_2020)} Karnataka snapshots extracted.")
    print(f"Saved to {OUTPUT_JSON}")
    print("=" * 80)


if __name__ == "__main__":
    main()
