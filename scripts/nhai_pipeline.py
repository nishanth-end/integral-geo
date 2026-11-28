#!/usr/bin/env python3
"""
Unified CLI for the NHAI MIS PDF download pipeline.

Subcommands:
  sync       Discover manifest, download missing PDFs, and print coverage report
  manifest   Refresh data/pdf_manifest.json and data/manifest.db from NHAI CMS API
  download   Download pending/failed PDFs from data/manifest.db to data/raw/
  reconcile  Match existing manual PDFs in data/raw/ and data/raw_2020/
  report     Print coverage, download status, and data-quality summary
"""
import argparse
import sys
from pathlib import Path

# Allow running from repo root as `python scripts/nhai_pipeline.py`
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from download_nhai_pdfs import DEFAULT_OUT_DIR, run_download
from manifest_db import DEFAULT_DB_PATH, get_connection
from reconcile_existing import run_reconcile
from scrape_nhai_manifest import DEFAULT_MANIFEST_PATH, run_scrape


def print_report(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Print a summary of manifest coverage, download status, and anomalies."""
    conn = get_connection(db_path)

    total = conn.execute("SELECT COUNT(*) FROM source_files").fetchone()[0]
    downloaded = conn.execute(
        "SELECT COUNT(*) FROM source_files WHERE source IN ('nhai', 'wayback', 'manual')"
    ).fetchone()[0]
    failed = conn.execute(
        "SELECT COUNT(*) FROM source_files WHERE source = 'failed'"
    ).fetchone()[0]
    pending = total - downloaded - failed

    print(f"\n=== NHAI PDF Pipeline Report ({db_path}) ===")
    print(f"Total manifest entries : {total}")
    print(f"  Downloaded           : {downloaded}")
    print(f"  Pending              : {pending}")
    print(f"  Failed               : {failed}")

    print("\nBy Financial Year:")
    fy_rows = conn.execute(
        """
        SELECT COALESCE(financial_year, 'unknown') AS fy,
               COUNT(*) AS total,
               SUM(CASE WHEN source IN ('nhai', 'wayback', 'manual') THEN 1 ELSE 0 END) AS ok
        FROM source_files
        GROUP BY fy
        ORDER BY fy DESC
        """
    ).fetchall()
    for r in fy_rows:
        print(f"  {r['fy']:10s} : {r['ok']:3d} / {r['total']:3d} downloaded")

    print("\nBy Report Category:")
    cat_rows = conn.execute(
        """
        SELECT COALESCE(report_category, 'unknown') AS cat,
               COUNT(*) AS total,
               SUM(CASE WHEN source IN ('nhai', 'wayback', 'manual') THEN 1 ELSE 0 END) AS ok
        FROM source_files
        GROUP BY cat
        ORDER BY total DESC
        """
    ).fetchall()
    for r in cat_rows:
        print(f"  {r['cat']:22s} : {r['ok']:3d} / {r['total']:3d} downloaded")

    no_text = conn.execute(
        "SELECT COUNT(*) FROM source_files WHERE has_text = 0 AND source IN ('nhai', 'wayback', 'manual')"
    ).fetchone()[0]
    unverified = conn.execute(
        "SELECT COUNT(*) FROM source_files WHERE verified = 0 AND source IN ('nhai', 'wayback', 'manual')"
    ).fetchone()[0]
    dupes = conn.execute(
        """
        SELECT COUNT(*) FROM (
          SELECT sha256 FROM source_files WHERE sha256 IS NOT NULL GROUP BY sha256 HAVING COUNT(*) > 1
        )
        """
    ).fetchone()[0]

    print("\nQuality & Integrity:")
    print(f"  Needs OCR (has_text=0) : {no_text}")
    print(f"  Size mismatch          : {unverified}")
    print(f"  Duplicate SHA-256 sets : {dupes}")
    conn.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="NHAI MIS PDF pipeline CLI.")
    ap.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite manifest DB path")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST_PATH), help="JSON manifest path")
    ap.add_argument("--out", default=str(DEFAULT_OUT_DIR), help="Output directory for PDFs")
    ap.add_argument("--no-verify", action="store_true", help="Disable TLS verification")

    sub = ap.add_subparsers(dest="command", required=True)

    p_sync = sub.add_parser("sync", help="Refresh manifest, download missing PDFs, and report")
    p_sync.add_argument("--category", default=None)
    p_sync.add_argument("--fy", default=None)
    p_sync.add_argument("--limit", type=int, default=None)
    p_sync.add_argument("--delay", type=float, default=1.0)

    p_man = sub.add_parser("manifest", help="Refresh JSON + SQLite manifest from NHAI API")
    p_man.add_argument("--from-file", default=None, help="Offline rest_api JSON file")

    p_dl = sub.add_parser("download", help="Download missing PDFs from manifest.db")
    p_dl.add_argument("--category", default=None)
    p_dl.add_argument("--fy", default=None)
    p_dl.add_argument("--limit", type=int, default=None)
    p_dl.add_argument("--delay", type=float, default=1.0)
    p_dl.add_argument("--retries", type=int, default=3)

    p_rec = sub.add_parser("reconcile", help="Reconcile existing manual PDFs")
    p_rec.add_argument("--apply", action="store_true", help="Rename files and update DB")

    sub.add_parser("report", help="Show coverage and integrity report")

    args = ap.parse_args()
    db_path = Path(args.db)
    manifest_path = Path(args.manifest)
    out_dir = Path(args.out)

    if args.command == "manifest":
        entries = run_scrape(
            manifest_path=manifest_path,
            db_path=db_path,
            from_json_file=Path(args.from_file) if args.from_file else None,
            verify_tls=not args.no_verify,
        )
        print(f"Manifest updated: {len(entries)} PDFs.")

    elif args.command == "download":
        stats = run_download(
            db_path=db_path,
            out_dir=out_dir,
            category=args.category,
            fy=args.fy,
            limit=args.limit,
            delay=args.delay,
            retries=args.retries,
            verify_tls=not args.no_verify,
        )
        print(f"Download finished: {stats}")

    elif args.command == "reconcile":
        stats = run_reconcile(
            db_path=db_path,
            raw_dir=out_dir,
            extra_dirs=[Path("data/raw_2020")],
            apply=args.apply,
        )
        print(f"Reconcile finished: {stats}")

    elif args.command == "report":
        print_report(db_path=db_path)

    elif args.command == "sync":
        entries = run_scrape(
            manifest_path=manifest_path,
            db_path=db_path,
            verify_tls=not args.no_verify,
        )
        print(f"Manifest updated: {len(entries)} PDFs.")
        stats = run_download(
            db_path=db_path,
            out_dir=out_dir,
            category=args.category,
            fy=args.fy,
            limit=args.limit,
            delay=args.delay,
            verify_tls=not args.no_verify,
        )
        print(f"Download finished: {stats}")
        print_report(db_path=db_path)


if __name__ == "__main__":
    main()
