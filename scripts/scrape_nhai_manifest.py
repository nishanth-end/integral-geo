#!/usr/bin/env python3
"""
Discover all NHAI MIS PDF reports from the backend CMS API and update the manifest.

Calls POST https://nhai.gov.in/nhai/api/rest_api (nid=project-informations-mis, language=en),
parses the returned HTML body for Current (#tab-1) and Archive (#tab-2) tabs, normalizes
metadata and filenames, writes data/pdf_manifest.json, and upserts into data/manifest.db.
"""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import quote, unquote, urlsplit, urlunsplit

import requests

from manifest_db import DEFAULT_DB_PATH, get_connection

API_URL = "https://nhai.gov.in/nhai/api/rest_api"
DEFAULT_MANIFEST_PATH = Path("data/pdf_manifest.json")
UA = "integral-geo-archiver/0.2 (civic research; contact: nishanthenggex@gmail.com)"

MONTH_MAP = {
    "jan": ("01", "jan", 1),
    "feb": ("02", "feb", 2),
    "mar": ("03", "mar", 3),
    "apr": ("04", "apr", 4),
    "may": ("05", "may", 5),
    "jun": ("06", "jun", 6),
    "jul": ("07", "jul", 7),
    "aug": ("08", "aug", 8),
    "sep": ("09", "sep", 9),
    "oct": ("10", "oct", 10),
    "nov": ("11", "nov", 11),
    "dec": ("12", "dec", 12),
}

SIZE_RE = re.compile(r"([\d.]+)\s*(KB|MB|GB|B)", re.I)
FY_RE = re.compile(r"(\d{4})\s*[-–]\s*(\d{2,4})")


class _MISBodyParser(HTMLParser):
    """Parse NHAI MIS CMS HTML body into structured PDF entries."""

    def __init__(self) -> None:
        super().__init__()
        self.tab: Optional[str] = None
        self.fy: Optional[str] = None
        self.month: Optional[str] = None
        self._in_h3 = False
        self._in_acc = False
        self._in_pdf_link = False
        self._in_size = False
        self._buf: List[str] = []
        self._pending: Optional[Dict] = None
        self.items: List[Dict] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        attr_map = dict(attrs)
        cls = attr_map.get("class", "")
        if tag == "div" and attr_map.get("id") in ("tab-1", "tab-2"):
            self.tab = "current" if attr_map["id"] == "tab-1" else "archive"
        elif tag == "h3":
            self._in_h3 = True
            self._buf = []
        elif tag == "a" and "accTrigger" in cls:
            self._in_acc = True
            self._buf = []
        elif tag == "a" and attr_map.get("href", "").strip().lower().endswith(".pdf"):
            self._in_pdf_link = True
            self._buf = []
            self._pending = {
                "tab": self.tab,
                "fy_raw": self.fy,
                "month_raw": self.month,
                "url": attr_map["href"].strip(),
                "title_attr": (attr_map.get("title") or "").strip(),
            }
        elif tag == "span" and "pdfSize" in cls and self.items:
            self._in_size = True
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        text = " ".join("".join(self._buf).split())
        if tag == "h3" and self._in_h3:
            self.fy = text
            self._in_h3 = False
        elif tag == "a" and self._in_acc:
            self.month = text
            self._in_acc = False
        elif tag == "a" and self._in_pdf_link and self._pending is not None:
            self._pending["title"] = text or self._pending["title_attr"]
            self.items.append(self._pending)
            self._pending = None
            self._in_pdf_link = False
        elif tag == "span" and self._in_size:
            self.items[-1]["size_hint"] = text.strip("() ")
            self._in_size = False

    def handle_data(self, data: str) -> None:
        if self._in_h3 or self._in_acc or self._in_pdf_link or self._in_size:
            self._buf.append(data)


def normalize_fy(fy_raw: Optional[str]) -> str:
    """Convert 'FY 2026-27' -> '2026-27'."""
    if not fy_raw:
        return "unknown-fy"
    m = FY_RE.search(fy_raw)
    if not m:
        return fy_raw.strip().replace(" ", "_")
    start_year = int(m.group(1))
    end_part = m.group(2)
    end_short = end_part[-2:] if len(end_part) == 4 else end_part
    return f"{start_year}-{end_short}"


def normalize_month(month_raw: Optional[str], fy_norm: str) -> tuple:
    """Return (month_short, calendar_month) e.g. ('oct', '2026-10')."""
    if not month_raw:
        return ("unk", None)
    key = month_raw.strip()[:3].lower()
    if key not in MONTH_MAP:
        return (month_raw.strip().lower()[:3], None)
    mm, short, month_num = MONTH_MAP[key]
    cal_month = None
    m = FY_RE.search(fy_norm)
    if m:
        start_year = int(m.group(1))
        cal_year = start_year if month_num >= 4 else start_year + 1
        cal_month = f"{cal_year:04d}-{mm}"
    return (short, cal_month)


def classify_title(title: str) -> str:
    """Map raw NHAI report title to a canonical report_category."""
    t = title.lower().strip()
    if "balance" in t and "award" in t:
        return "balance_for_award"
    if "completed" in t or "pcc" in t or "pcod" in t:
        return "completed_pcc_pcod"
    if "under implementation" in t or "under construction" in t:
        return "under_implementation"
    if "awarded" in t and ("not start" in t or "not appointed" in t):
        return "awarded_not_start"
    if "awarded in fy" in t:
        return "projects_awarded_fy"
    if "performance report" in t:
        return "nhai_performance"
    return "other"


def parse_size_bytes(size_hint: Optional[str]) -> Optional[int]:
    """Convert '(1.66 MB)' or '893 KB' to approximate byte count."""
    if not size_hint:
        return None
    m = SIZE_RE.search(size_hint)
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2).upper()
    mult = {"B": 1, "KB": 1024, "MB": 1024 * 1024, "GB": 1024 * 1024 * 1024}[unit]
    return int(val * mult)


def normalize_url(raw_url: str) -> str:
    """Ensure scheme is https and path characters (spaces, &) are properly percent-encoded."""
    parts = urlsplit(raw_url.strip())
    scheme = "https" if parts.scheme in ("http", "https", "") else parts.scheme
    netloc = parts.netloc or "nhai.gov.in"
    # Unquote first to avoid double-encoding, then quote path safely
    clean_path = quote(unquote(parts.path), safe="/-_.~")
    return urlunsplit((scheme, netloc, clean_path, parts.query, ""))


def parse_cms_body(body_html: str) -> List[Dict]:
    """Parse CMS HTML body and return normalized manifest entries."""
    parser = _MISBodyParser()
    parser.feed(body_html)

    entries: List[Dict] = []
    seen_names: Dict[str, int] = {}

    for raw in parser.items:
        fy = normalize_fy(raw.get("fy_raw"))
        month_short, cal_month = normalize_month(raw.get("month_raw"), fy)
        category = classify_title(raw.get("title", ""))
        url = normalize_url(raw["url"])
        original_name = unquote(Path(urlsplit(url).path).name)
        size_hint = raw.get("size_hint", "")

        base_name = f"{fy}_{month_short}_{category}"
        count = seen_names.get(base_name, 0) + 1
        seen_names[base_name] = count
        normalized_name = f"{base_name}.pdf" if count == 1 else f"{base_name}_{count}.pdf"

        entries.append({
            "tab": raw.get("tab") or "unknown",
            "financial_year": fy,
            "month": raw.get("month_raw") or "Unknown",
            "month_short": month_short,
            "calendar_month": cal_month,
            "report_category": category,
            "report_title": raw.get("title", ""),
            "original_name": original_name,
            "normalized_name": normalized_name,
            "url": url,
            "size_hint": size_hint,
            "size_bytes_hint": parse_size_bytes(size_hint),
        })

    return entries


def fetch_cms_body(timeout: int = 30, verify_tls: bool = True) -> str:
    """Fetch the English MIS page body from NHAI's CMS REST endpoint."""
    resp = requests.post(
        API_URL,
        data={"nid": "project-informations-mis", "language": "en"},
        headers={"User-Agent": UA, "Accept": "application/json, text/plain, */*"},
        timeout=timeout,
        verify=verify_tls,
    )
    resp.raise_for_status()
    payload = resp.json()
    if payload.get("_resultflag") == 0:
        raise RuntimeError(f"NHAI CMS API error: {payload.get('message', 'unknown error')}")
    body = payload.get("body")
    if not body:
        raise RuntimeError("NHAI CMS API returned empty 'body'")
    return body


def upsert_manifest_db(entries: List[Dict], db_path: Path = DEFAULT_DB_PATH) -> int:
    """Upsert discovered PDF metadata into manifest.db without clobbering download state."""
    conn = get_connection(db_path)
    upserted = 0
    for item in entries:
        legacy_cat = (
            "under_implementation" if item["report_category"] == "under_implementation" else "other"
        )
        conn.execute(
            """
            INSERT INTO source_files (
              url, original_name, name_date_hint, category,
              tab, financial_year, month, calendar_month,
              report_category, report_title, normalized_name, size_hint
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
              original_name = COALESCE(source_files.original_name, excluded.original_name),
              tab = excluded.tab,
              financial_year = excluded.financial_year,
              month = excluded.month,
              calendar_month = excluded.calendar_month,
              report_category = excluded.report_category,
              report_title = excluded.report_title,
              normalized_name = excluded.normalized_name,
              size_hint = excluded.size_hint
            """,
            (
                item["url"],
                item["original_name"],
                item["original_name"],
                legacy_cat,
                item["tab"],
                item["financial_year"],
                item["month"],
                item["calendar_month"],
                item["report_category"],
                item["report_title"],
                item["normalized_name"],
                item["size_hint"],
            ),
        )
        upserted += 1
    conn.commit()
    conn.close()
    return upserted


def run_scrape(
    manifest_path: Path = DEFAULT_MANIFEST_PATH,
    db_path: Path = DEFAULT_DB_PATH,
    from_json_file: Optional[Path] = None,
    verify_tls: bool = True,
) -> List[Dict]:
    """Run manifest discovery and persist JSON + SQLite outputs."""
    if from_json_file is not None:
        payload = json.loads(Path(from_json_file).read_text(encoding="utf-8"))
        body = payload["body"]
    else:
        body = fetch_cms_body(verify_tls=verify_tls)

    entries = parse_cms_body(body)
    manifest_path = Path(manifest_path)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(entries, indent=2), encoding="utf-8")

    upsert_manifest_db(entries, db_path=db_path)
    return entries


def main() -> None:
    ap = argparse.ArgumentParser(description="Scrape NHAI MIS PDF manifest from CMS API.")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST_PATH), help="Output JSON manifest path")
    ap.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite manifest DB path")
    ap.add_argument("--from-file", default=None, help="Parse a saved rest_api JSON response (offline)")
    ap.add_argument("--no-verify", action="store_true", help="Disable TLS verification")
    args = ap.parse_args()

    entries = run_scrape(
        manifest_path=Path(args.manifest),
        db_path=Path(args.db),
        from_json_file=Path(args.from_file) if args.from_file else None,
        verify_tls=not args.no_verify,
    )
    print(f"Discovered {len(entries)} PDFs -> {args.manifest} and {args.db}")


if __name__ == "__main__":
    main()
