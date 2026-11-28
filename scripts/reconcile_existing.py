#!/usr/bin/env python3
"""
Reconcile manually downloaded PDFs in data/raw/ and data/raw_2020/ with manifest.db.

Matches files by SHA-256, local_path, or original filename (stripping any 12-char hex
prefix from fetch_nhai_pdfs.py). Defaults to dry-run; pass --apply to rename files to
the normalized {FY}_{month}_{category}.pdf convention and backfill manifest.db.
"""
import argparse
import hashlib
import re
from pathlib import Path
from typing import Dict, List, Optional

from download_nhai_pdfs import inspect_pdf, is_size_verified
from manifest_db import DEFAULT_DB_PATH, get_connection

HEX_PREFIX_RE = re.compile(r"^[0-9a-f]{12}_(.+)$", re.I)


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def strip_hex_prefix(filename: str) -> str:
    """Remove leading '<12hex>_' prefix added by legacy fetch_nhai_pdfs.py."""
    m = HEX_PREFIX_RE.match(filename)
    return m.group(1) if m else filename


def run_reconcile(
    db_path: Path = DEFAULT_DB_PATH,
    raw_dir: Path = Path("data/raw"),
    extra_dirs: Optional[List[Path]] = None,
    apply: bool = False,
) -> Dict[str, int]:
    """Match local PDFs against manifest.db and optionally rename + backfill."""
    conn = get_connection(db_path)
    rows = conn.execute("SELECT * FROM source_files").fetchall()

    by_sha = {r["sha256"]: r for r in rows if r["sha256"]}
    by_local = {str(Path(r["local_path"])): r for r in rows if r["local_path"]}
    by_orig = {}
    for r in rows:
        if r["original_name"]:
            by_orig.setdefault(r["original_name"].lower(), []).append(r)
        if r["normalized_name"]:
            by_orig.setdefault(r["normalized_name"].lower(), []).append(r)

    scan_dirs = [Path(raw_dir)]
    if extra_dirs:
        scan_dirs.extend(Path(d) for d in extra_dirs)

    pdf_files: List[Path] = []
    for d in scan_dirs:
        if d.exists():
            pdf_files.extend(sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"))

    stats = {"matched": 0, "renamed": 0, "unmatched": 0, "already_normalized": 0}

    for pdf_path in pdf_files:
        sha = sha256_file(pdf_path)
        row = by_sha.get(sha) or by_local.get(str(pdf_path))
        match_method = "sha256/path"

        if row is None:
            stripped = strip_hex_prefix(pdf_path.name).lower()
            candidates = by_orig.get(stripped, [])
            if len(candidates) == 1:
                row = candidates[0]
                match_method = "filename"

        if row is None:
            stats["unmatched"] += 1
            print(f"  UNMATCHED  {pdf_path}")
            continue

        stats["matched"] += 1
        target_name = row["normalized_name"] or row["original_name"]
        target_path = Path(raw_dir) / target_name

        if pdf_path.resolve() == target_path.resolve():
            stats["already_normalized"] += 1
            action = "keep"
        elif target_path.exists():
            action = "target-exists"
        else:
            action = f"rename -> {target_path}"

        print(f"  MATCH [{match_method}] {pdf_path} -> {target_name} ({action})")

        if apply:
            final_path = pdf_path
            if action.startswith("rename"):
                Path(raw_dir).mkdir(parents=True, exist_ok=True)
                pdf_path.replace(target_path)
                final_path = target_path
                stats["renamed"] += 1

            size_bytes = final_path.stat().st_size
            verified = is_size_verified(size_bytes, row["size_hint"])
            try:
                info = inspect_pdf(final_path)
            except Exception:
                info = {"status_date": None, "page_count": None, "has_text": 0}

            conn.execute(
                """
                UPDATE source_files
                SET local_path = ?, sha256 = ?,
                    source = COALESCE(NULLIF(source, 'failed'), 'manual'),
                    status_date = COALESCE(status_date, ?),
                    page_count = COALESCE(page_count, ?),
                    has_text = COALESCE(has_text, ?),
                    file_size_bytes = ?, verified = ?,
                    downloaded_at = COALESCE(downloaded_at, datetime('now'))
                WHERE id = ?
                """,
                (
                    str(final_path),
                    sha,
                    info["status_date"],
                    info["page_count"],
                    info["has_text"],
                    size_bytes,
                    verified,
                    row["id"],
                ),
            )
            conn.commit()

    conn.close()
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description="Reconcile manual PDFs with manifest.db.")
    ap.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite manifest DB path")
    ap.add_argument("--raw-dir", default="data/raw", help="Primary raw PDF directory")
    ap.add_argument("--extra-dir", action="append", default=["data/raw_2020"], help="Additional directories to scan")
    ap.add_argument("--apply", action="store_true", help="Actually rename files and update manifest.db")
    args = ap.parse_args()

    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"Reconciling PDFs ({mode})...")
    stats = run_reconcile(
        db_path=Path(args.db),
        raw_dir=Path(args.raw_dir),
        extra_dirs=[Path(d) for d in args.extra_dir],
        apply=args.apply,
    )
    print(f"Summary: {stats}")


if __name__ == "__main__":
    main()
