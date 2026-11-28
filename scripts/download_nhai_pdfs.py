#!/usr/bin/env python3
"""
Download NHAI MIS PDFs listed in manifest.db to data/raw/ with normalized filenames.

Idempotent: skips rows whose local_path already exists on disk (and source != 'failed').
Includes retry with exponential backoff, Wayback Machine fallback on 404, PDF header check,
SHA-256 hashing, size verification against manifest hints, and pypdf metadata extraction.
"""
import argparse
import hashlib
import re
import time
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests
from pypdf import PdfReader

from manifest_db import DEFAULT_DB_PATH, get_connection
from scrape_nhai_manifest import UA, parse_size_bytes

DEFAULT_OUT_DIR = Path("data/raw")

MONTHS = {
    m: i
    for i, m in enumerate(
        ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"],
        1,
    )
}
STATUS_RE = re.compile(
    r"status\s+as\s+on\s+(\d{1,2})(?:st|nd|rd|th)?[\s,.\-/]+([A-Za-z]{3,9})\.?[\s,.\-/]+(\d{4})",
    re.I,
)
STATUS_NUM_RE = re.compile(r"status\s+as\s+on\s+(\d{1,2})[./-](\d{1,2})[./-](\d{4})", re.I)


def parse_status_date(text: str) -> Optional[str]:
    """Extract ISO date string from 'Status as on ...' text inside a PDF."""
    m = STATUS_RE.search(text)
    if m:
        mon = MONTHS.get(m.group(2)[:3].lower())
        if mon:
            try:
                return date(int(m.group(3)), mon, int(m.group(1))).isoformat()
            except ValueError:
                return None
    m = STATUS_NUM_RE.search(text)
    if m:
        try:
            return date(int(m.group(3)), int(m.group(2)), int(m.group(1))).isoformat()
        except ValueError:
            return None
    return None


def inspect_pdf(path: Path) -> Dict:
    """Read page count, text presence, and status_date from a PDF file."""
    reader = PdfReader(str(path))
    text = ""
    for page in reader.pages[:2]:
        text += (page.extract_text() or "") + "\n"
    return {
        "status_date": parse_status_date(text),
        "page_count": len(reader.pages),
        "has_text": int(len(text.strip()) > 30),
    }


def is_size_verified(actual_bytes: int, size_hint: Optional[str]) -> int:
    """Return 1 if actual size is within tolerance of size_hint (or no hint exists)."""
    expected = parse_size_bytes(size_hint)
    if not expected:
        return 1
    tolerance = max(16 * 1024, int(expected * 0.15))
    return int(abs(actual_bytes - expected) <= tolerance)


def _fetch_with_retries(
    session: requests.Session, url: str, retries: int = 3, timeout: int = 45
) -> Optional[bytes]:
    """GET a URL with exponential backoff; return bytes if it looks like a PDF."""
    for attempt in range(retries):
        try:
            resp = session.get(url, timeout=timeout)
            if resp.status_code == 200 and resp.content[:5] == b"%PDF-":
                return resp.content
            if resp.status_code == 404:
                return None
        except requests.RequestException:
            pass
        if attempt + 1 < retries:
            time.sleep(1.5 * (2 ** attempt))
    return None


def _wayback_lookup(session: requests.Session, url: str) -> Optional[str]:
    """Find latest 200 OK Wayback snapshot URL for a given PDF URL."""
    try:
        resp = session.get(
            "https://web.archive.org/cdx/search/cdx",
            params={
                "url": url,
                "output": "json",
                "fl": "timestamp,original",
                "filter": "statuscode:200",
                "limit": "-1",
            },
            timeout=20,
        )
        resp.raise_for_status()
        rows = resp.json()
        if len(rows) > 1:
            ts, orig = rows[-1]
            return f"https://web.archive.org/web/{ts}id_/{orig}"
    except (requests.RequestException, ValueError):
        return None
    return None


def fetch_pdf_bytes(
    session: requests.Session, url: str, retries: int = 3
) -> Tuple[Optional[bytes], str]:
    """Try NHAI directly first, then fall back to Wayback Machine."""
    data = _fetch_with_retries(session, url, retries=retries)
    if data is not None:
        return data, "nhai"

    wb_url = _wayback_lookup(session, url)
    if wb_url:
        data = _fetch_with_retries(session, wb_url, retries=2)
        if data is not None:
            return data, "wayback"

    return None, "failed"


def run_download(
    db_path: Path = DEFAULT_DB_PATH,
    out_dir: Path = DEFAULT_OUT_DIR,
    category: Optional[str] = None,
    fy: Optional[str] = None,
    limit: Optional[int] = None,
    delay: float = 1.0,
    retries: int = 3,
    verify_tls: bool = True,
) -> Dict[str, int]:
    """Download pending PDFs from manifest.db into out_dir."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)

    query = "SELECT * FROM source_files WHERE 1=1"
    params: List = []
    if category:
        query += " AND report_category = ?"
        params.append(category)
    if fy:
        query += " AND financial_year = ?"
        params.append(fy)
    query += " ORDER BY calendar_month DESC, report_category ASC"

    rows = conn.execute(query, params).fetchall()
    session = requests.Session()
    session.headers["User-Agent"] = UA
    session.verify = verify_tls

    stats = {"skipped": 0, "downloaded": 0, "failed": 0}
    processed = 0

    for row in rows:
        existing_path = Path(row["local_path"]) if row["local_path"] else None
        if row["source"] not in (None, "failed") and existing_path and existing_path.exists():
            stats["skipped"] += 1
            continue

        if limit is not None and processed >= limit:
            break
        processed += 1

        target_name = row["normalized_name"] or row["original_name"] or f"nhai_{row['id']}.pdf"
        target_path = out_dir / target_name
        tmp_path = out_dir / f".tmp_{target_name}"

        data, src = fetch_pdf_bytes(session, row["url"], retries=retries)
        if data is None:
            conn.execute(
                "UPDATE source_files SET source = 'failed' WHERE id = ?",
                (row["id"],),
            )
            conn.commit()
            stats["failed"] += 1
            print(f"  FAILED  {target_name} ({row['url']})")
            continue

        tmp_path.write_bytes(data)
        tmp_path.replace(target_path)

        sha = hashlib.sha256(data).hexdigest()
        size_bytes = len(data)
        verified = is_size_verified(size_bytes, row["size_hint"])

        try:
            info = inspect_pdf(target_path)
        except Exception as exc:
            print(f"  WARN    could not inspect {target_name}: {exc}")
            info = {"status_date": None, "page_count": None, "has_text": 0}

        conn.execute(
            """
            UPDATE source_files
            SET local_path = ?, sha256 = ?, source = ?,
                status_date = COALESCE(status_date, ?),
                page_count = ?, has_text = ?,
                file_size_bytes = ?, verified = ?,
                downloaded_at = datetime('now')
            WHERE id = ?
            """,
            (
                str(target_path),
                sha,
                src,
                info["status_date"],
                info["page_count"],
                info["has_text"],
                size_bytes,
                verified,
                row["id"],
            ),
        )
        conn.commit()
        stats["downloaded"] += 1
        v_flag = "verified" if verified else f"size-mismatch({size_bytes}B vs {row['size_hint']})"
        print(f"  OK [{src}] {target_name} ({size_bytes // 1024} KB, {v_flag})")
        if delay > 0:
            time.sleep(delay)

    conn.close()
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description="Download NHAI MIS PDFs from manifest.db.")
    ap.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite manifest DB path")
    ap.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="Output directory for PDFs")
    ap.add_argument("--category", default=None, help="Filter by report_category")
    ap.add_argument("--fy", default=None, help="Filter by financial_year (e.g. 2026-27)")
    ap.add_argument("--limit", type=int, default=None, help="Max PDFs to download in this run")
    ap.add_argument("--delay", type=float, default=1.0, help="Seconds between requests")
    ap.add_argument("--retries", type=int, default=3, help="Retry attempts per URL")
    ap.add_argument("--no-verify", action="store_true", help="Disable TLS verification")
    args = ap.parse_args()

    stats = run_download(
        db_path=Path(args.db),
        out_dir=Path(args.out),
        category=args.category,
        fy=args.fy,
        limit=args.limit,
        delay=args.delay,
        retries=args.retries,
        verify_tls=not args.no_verify,
    )
    print(f"Done: downloaded={stats['downloaded']}, skipped={stats['skipped']}, failed={stats['failed']}")


if __name__ == "__main__":
    main()
