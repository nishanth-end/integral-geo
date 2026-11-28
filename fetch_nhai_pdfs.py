#!/usr/bin/env python3
"""
Discover + download every NHAI "Under Implementation" PDF and catalogue it.

  pip install requests pypdf
  python fetch_nhai_pdfs.py --listing-url <NHAI page that links the PDFs> [--since 2020-01]

Safe to re-run: files already in the manifest are skipped. Nothing is overwritten.

Discovery uses two sources, merged by URL:
  1. Any listing page(s) you pass with --listing-url (every .pdf link on them)
  2. The Wayback Machine CDX index for NHAI's mix_file/ folder (finds old files
     that NHAI has since removed from the listing page)

Download tries NHAI first, then falls back to the Wayback copy.
The real "status as on" date is read from inside each PDF, never from the filename.
"""
import argparse
import hashlib
import re
import sqlite3
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from pypdf import PdfReader

FOLDER = "nhai.gov.in/nhai/sites/default/files/mix_file/"
UA = "integral-geo-archiver/0.1 (civic research; contact: nishanthenggex@gmail.com)"
# Filenames are inconsistent (Under_Imlementation, UI_Dec_2021, Under_construction_march25...)
# so this filter is deliberately loose; the real classification happens on PDF text.
NAME_HINT = re.compile(r"(under|^ui[_\- ]|implem|imlem|constr)", re.I)
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
STATUS_RE = re.compile(
    r"status\s+as\s+on\s+(\d{1,2})(?:st|nd|rd|th)?[\s,.\-/]+([A-Za-z]{3,9})\.?[\s,.\-/]+(\d{4})", re.I)
STATUS_NUM_RE = re.compile(r"status\s+as\s+on\s+(\d{1,2})[./-](\d{1,2})[./-](\d{4})", re.I)

SCHEMA = """
CREATE TABLE IF NOT EXISTS source_files (
  id INTEGER PRIMARY KEY,
  url TEXT UNIQUE NOT NULL,
  original_name TEXT,
  local_path TEXT,
  sha256 TEXT,
  source TEXT,            -- 'nhai' | 'wayback' | 'failed'
  status_date TEXT,       -- ISO date read from inside the PDF
  name_date_hint TEXT,    -- raw filename, for comparison only
  category TEXT,          -- 'under_implementation' | 'other' | 'unknown'
  page_count INTEGER,
  has_text INTEGER,       -- 0 = scanned, needs OCR
  layout_version TEXT,    -- filled in later, when writing parsers
  parse_status TEXT DEFAULT 'pending',
  downloaded_at TEXT
);
"""


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


def norm_url(u):
    p = urlparse(u)
    return f"https://{p.netloc.replace(':80', '').replace(':443', '')}{p.path}"


def wanted(url, take_all):
    name = unquote(Path(urlparse(url).path).name)
    return name.lower().endswith(".pdf") and (take_all or NAME_HINT.search(name))


def discover_listing(session, page_url):
    r = session.get(page_url, timeout=60)
    r.raise_for_status()
    parser = LinkParser()
    parser.feed(r.text)
    return {norm_url(urljoin(page_url, h)): None for h in parser.links
            if urlparse(urljoin(page_url, h)).path.lower().endswith(".pdf")}


def discover_wayback(session):
    r = session.get("https://web.archive.org/cdx/search/cdx", timeout=180, params={
        "url": FOLDER + "*", "output": "json", "fl": "timestamp,original",
        "filter": "statuscode:200", "collapse": "urlkey"})
    r.raise_for_status()
    rows = r.json()[1:]  # first row is the header
    return {norm_url(orig): ts for ts, orig in rows}


def parse_status_date(text):
    """Return ISO date string from 'Status as on ...' text, or None."""
    m = STATUS_RE.search(text)
    if m:
        mon = MONTHS.get(m.group(2)[:3].lower())
        if mon:
            return date(int(m.group(3)), mon, int(m.group(1))).isoformat()
    m = STATUS_NUM_RE.search(text)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def classify(first_page_text):
    t = first_page_text.lower()
    if "under implementation" in t or "under construction" in t:
        return "under_implementation"
    return "other" if t.strip() else "unknown"


def inspect_pdf(path):
    reader = PdfReader(str(path))
    text = ""
    for page in reader.pages[:2]:  # page 1 normally has the header; page 2 as backup
        text += (page.extract_text() or "") + "\n"
    return {
        "status_date": parse_status_date(text),
        "category": classify(text),
        "page_count": len(reader.pages),
        "has_text": int(len(text.strip()) > 50),
    }


def fetch_pdf(session, url, wb_ts):
    candidates = [(url, "nhai"),
                  (f"https://web.archive.org/web/{wb_ts or '2'}id_/{url}", "wayback")]
    for u, src in candidates:
        for attempt in range(3):
            try:
                r = session.get(u, timeout=90)
                if r.status_code == 200 and r.content[:5] == b"%PDF-":
                    return r.content, src
                if r.status_code in (404, 403):
                    break
            except requests.RequestException:
                pass
            time.sleep(2 * (attempt + 1))
    return None, "failed"


def coverage_report(db, since):
    rows = db.execute("SELECT status_date FROM source_files "
                      "WHERE category='under_implementation' AND status_date IS NOT NULL").fetchall()
    have = {}
    for (d,) in rows:
        have[d[:7]] = have.get(d[:7], 0) + 1
    y, m = map(int, since.split("-"))
    today = date.today()
    missing, dupes = [], []
    while (y, m) <= (today.year, today.month):
        key = f"{y:04d}-{m:02d}"
        if key not in have:
            missing.append(key)
        elif have[key] > 1:
            dupes.append(key)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    print(f"\nCoverage since {since}: {len(have)} months present, {len(missing)} missing")
    if missing:
        print("  Missing months:", ", ".join(missing))
    if dupes:
        print("  Months with more than one file:", ", ".join(dupes))
    for label, q in [("No status date found", "status_date IS NULL AND source!='failed'"),
                     ("No text layer (needs OCR)", "has_text=0"),
                     ("Download failed", "source='failed'"),
                     ("Not an Under Implementation report", "category IN ('other','unknown')")]:
        found = db.execute(f"SELECT original_name FROM source_files WHERE {q}").fetchall()
        if found:
            print(f"  {label}: " + ", ".join(n for (n,) in found))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--listing-url", action="append", default=[],
                    help="page(s) on nhai.gov.in that link the PDFs (repeatable)")
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--db", default="data/manifest.db")
    ap.add_argument("--since", default="2020-01", help="earliest month for the coverage report")
    ap.add_argument("--all-pdfs", action="store_true", help="skip the filename filter")
    ap.add_argument("--no-wayback-discovery", action="store_true")
    ap.add_argument("--no-verify", action="store_true", help="ignore TLS errors (some .gov.in chains are broken)")
    ap.add_argument("--delay", type=float, default=1.5, help="seconds between downloads")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    Path(args.db).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(args.db)
    db.executescript(SCHEMA)

    session = requests.Session()
    session.headers["User-Agent"] = UA
    session.verify = not args.no_verify

    found = {}
    for page in args.listing_url:
        try:
            got = discover_listing(session, page)
            print(f"{page}: {len(got)} PDF links")
            found.update(got)
        except requests.RequestException as e:
            print(f"Could not read listing page {page}: {e}")
    if not args.no_wayback_discovery:
        try:
            wb = discover_wayback(session)
            print(f"Wayback index: {len(wb)} PDFs in the folder")
            for u, ts in wb.items():
                found[u] = ts if found.get(u) is None else found[u]
        except (requests.RequestException, ValueError) as e:
            print(f"Wayback discovery failed: {e}")

    todo = [(u, ts) for u, ts in sorted(found.items()) if wanted(u, args.all_pdfs)]
    print(f"{len(todo)} candidate files after filtering")

    for url, ts in todo:
        if db.execute("SELECT 1 FROM source_files WHERE url=? AND source!='failed'", (url,)).fetchone():
            continue
        name = unquote(Path(urlparse(url).path).name)
        data, src = fetch_pdf(session, url, ts)
        if data is None:
            db.execute("INSERT OR REPLACE INTO source_files (url, original_name, source, name_date_hint) "
                       "VALUES (?,?,?,?)", (url, name, "failed", name))
            db.commit()
            print(f"  FAILED  {name}")
            continue
        sha = hashlib.sha256(data).hexdigest()
        dup = db.execute("SELECT original_name FROM source_files WHERE sha256=?", (sha,)).fetchone()
        path = out / f"{sha[:12]}_{name}"
        path.write_bytes(data)
        try:
            info = inspect_pdf(path)
        except Exception as e:  # corrupt PDF etc.
            print(f"  could not read {name}: {e}")
            info = {"status_date": None, "category": "unknown", "page_count": None, "has_text": 0}
        db.execute(
            "INSERT OR REPLACE INTO source_files (url, original_name, local_path, sha256, source, "
            "status_date, name_date_hint, category, page_count, has_text, downloaded_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,datetime('now'))",
            (url, name, str(path), sha, src, info["status_date"], name, info["category"],
             info["page_count"], info["has_text"]))
        db.commit()
        note = f" (same content as {dup[0]})" if dup else ""
        print(f"  ok [{src}] {name} -> {info['status_date']} {info['category']}{note}")
        time.sleep(args.delay)

    coverage_report(db, args.since)


if __name__ == "__main__":
    main()
