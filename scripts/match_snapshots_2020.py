"""
Script to load 2020 NHAI snapshots and execute cross-snapshot matching against 2026 canonical projects.
Schema v3 Architecture:
- Inserts 68 2020 snapshots into project_snapshots (source_pdf_report_date = '2020-06-26')
- Links entities, NH numbers, and states
- Runs chainage overlap + corridor-name similarity matching
- Links high-confidence matches to canonical_projects
- Queues ambiguous/medium-confidence matches in match_review_queue
"""

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from difflib import SequenceMatcher

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "nhai_karnataka_v3.db"
INPUT_JSON = BASE_DIR / "data" / "processed" / "karnataka_2020_parsed.json"

# Known NH numbering equivalence (Pre-2010 legacy vs Post-2010 current, plus NE-5 / NE-7 designation)
NH_EQUIVALENCE = {
    "NH-4": "NH-48",
    "NH-48": "NH-48",
    "NH-4A": "NH-748",
    "NH-748": "NH-748",
    "NH-7": "NH-44",
    "NH-44": "NH-44",
    "NH-13": "NH-50",
    "NH-50": "NH-50",
    "NH-17": "NH-66",
    "NH-66": "NH-66",
    "NH-63": "NH-67",
    "NH-67": "NH-67",
    "NH-206": "NH-206",
    "NH-69": "NH-206",
    "NH-209": "NH-948",
    "NH-948": "NH-948",
    "NE-5": "NE-7",
    "NE-7": "NE-7",
}

STOP_WORDS = {
    "four", "six", "two", "laning", "lane", "4l", "6l", "2l", "section", "from", "to",
    "km", "ch", "of", "in", "the", "and", "bypass", "including", "pkg", "package", "phase",
    "old", "nh", "state", "karnataka", "border", "project", "strech", "construction"
}


def clean_tokens(text: str) -> set:
    if not text:
        return set()
    cleaned = re.sub(r"[^\w\s]", " ", text.lower())
    tokens = {w for w in cleaned.split() if w and w not in STOP_WORDS and len(w) > 2 and not w.isdigit()}
    return tokens


def text_similarity(t1: str, t2: str) -> float:
    if not t1 or not t2:
        return 0.0
    toks1 = clean_tokens(t1)
    toks2 = clean_tokens(t2)
    if not toks1 or not toks2:
        return SequenceMatcher(None, t1.lower(), t2.lower()).ratio()
    jaccard = len(toks1 & toks2) / len(toks1 | toks2)
    seq = SequenceMatcher(None, t1.lower(), t2.lower()).ratio()
    return 0.6 * jaccard + 0.4 * seq


def nh_compatible(nh1: str, nh2: str) -> bool:
    if not nh1 or not nh2 or nh1 == "NO-NH" or nh2 == "NO-NH":
        return True  # Fallback to text
    eq1 = NH_EQUIVALENCE.get(nh1, nh1)
    eq2 = NH_EQUIVALENCE.get(nh2, nh2)
    return eq1 == eq2 or nh1 == nh2


def calculate_chainage_overlap(s1, e1, s2, e2):
    if s1 is None or e1 is None or s2 is None or e2 is None:
        return 0.0, 0.0, 0.0
    min1, max1 = min(s1, e1), max(s1, e1)
    min2, max2 = min(s2, e2), max(s2, e2)
    
    overlap = max(0.0, min(max1, max2) - max(min1, min2))
    len1 = max(0.001, max1 - min1)
    len2 = max(0.001, max2 - min2)
    union = max(max1, max2) - min(min1, min2)
    
    iou = overlap / max(0.001, union)
    cov1 = overlap / len1  # fraction of 2020 covered
    cov2 = overlap / len2  # fraction of 2026 covered
    return iou, cov1, cov2


def clean_entity_name(name: str) -> str:
    if not name:
        return ""
    name = name.strip()
    name = re.sub(r'\s*\(\s*(?:JV|Joint\s+Venture|Consortium)\s*\)\s*$', '', name, flags=re.IGNORECASE)
    name = re.sub(r'^(?:M/s|M/S|M/s\.|M/S\.)\s*', '', name)
    name = re.sub(r'[\s,.;-]+$', '', name)
    return name.strip()


def normalize_entity_key(name: str) -> str:
    cleaned = clean_entity_name(name)
    return " ".join(cleaned.lower().split())


def load_and_match():
    with open(INPUT_JSON, "r", encoding="utf-8") as f:
        snaps_2020 = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 1. Fetch 2026 Canonical Projects & Snapshots
    cur.execute("""
        SELECT 
            cp.canonical_project_id,
            cp.current_status,
            cp.current_corridor_name,
            cp.current_snapshot_key,
            ps.chainage_start_km,
            ps.chainage_end_km,
            ps.total_length_km,
            ps.status as snap_status,
            pnn.nh_number
        FROM canonical_projects cp
        JOIN project_snapshots ps ON cp.current_snapshot_key = ps.snapshot_key
        LEFT JOIN project_nh_numbers pnn ON ps.snapshot_key = pnn.snapshot_key
    """)
    canon_2026_rows = cur.fetchall()
    
    # Group 2026 canonical by canonical_project_id
    canon_2026 = {}
    for r in canon_2026_rows:
        cid = r['canonical_project_id']
        if cid not in canon_2026:
            canon_2026[cid] = {
                "canonical_project_id": cid,
                "current_status": r['current_status'],
                "corridor_name": r['current_corridor_name'],
                "snapshot_key": r['current_snapshot_key'],
                "chainage_start_km": r['chainage_start_km'],
                "chainage_end_km": r['chainage_end_km'],
                "total_length_km": r['total_length_km'],
                "nh_numbers": []
            }
        if r['nh_number'] and r['nh_number'] not in canon_2026[cid]['nh_numbers']:
            canon_2026[cid]['nh_numbers'].append(r['nh_number'])

    print(f"Loaded {len(canon_2026)} distinct 2026 canonical projects.")

    # 2. Reset 2020 historical batch in Database v3 cleanly
    cur.execute("DELETE FROM match_review_queue WHERE snapshot_key LIKE '%2020-06-26'")
    cur.execute("DELETE FROM project_states WHERE snapshot_key LIKE '%2020-06-26'")
    cur.execute("DELETE FROM project_nh_numbers WHERE snapshot_key LIKE '%2020-06-26'")
    cur.execute("DELETE FROM project_entities WHERE snapshot_key LIKE '%2020-06-26'")
    cur.execute("DELETE FROM project_status_history WHERE snapshot_date = '2020-06-26'")
    cur.execute("DELETE FROM project_snapshots WHERE snapshot_date = '2020-06-26'")
    conn.commit()

    # 3. Insert 2020 Snapshots into project_snapshots (unlinked initially)
    ingested_at = datetime.utcnow().isoformat()
    
    for s in snaps_2020:
        # Insert or ignore snapshot
        cur.execute("""
            INSERT OR REPLACE INTO project_snapshots (
                snapshot_key, sr_no_source, source_document, snapshot_date,
                source_pdf_filename, source_pdf_report_date,
                status, canonical_project_id, project_name_raw, corridor_name,
                total_length_km, chainage_start_km, chainage_end_km,
                loa_date_civil_work, appointed_date_contractor,
                mode_raw, is_concession, lanes_raw, ingested_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            s['snapshot_key'], s['sr_no_source'], s['source_document'], s['snapshot_date'],
            s['source_pdf_filename'], s['source_pdf_report_date'],
            s['status'], s['project_name_raw'], s['corridor_name'],
            s['total_length_km'], s['chainage_start_km'], s['chainage_end_km'],
            s.get('loa_date_civil_work'), s.get('appointed_date_contractor'),
            s.get('mode_raw'), False, s.get('lanes_raw'), ingested_at
        ))

        # Insert NH numbers
        for nh in s.get('nh_numbers', []):
            if nh and nh != "NO-NH":
                cur.execute("""
                    INSERT OR IGNORE INTO project_nh_numbers (snapshot_key, nh_number, is_state_highway)
                    VALUES (?, ?, ?)
                """, (s['snapshot_key'], nh, 1 if nh.startswith('SH-') else 0))

        # Insert States (supports multi-state border projects)
        states = s.get('states', ['Karnataka'])
        for st in states:
            cur.execute("""
                INSERT OR IGNORE INTO project_states (snapshot_key, state_name)
                VALUES (?, ?)
            """, (s['snapshot_key'], st))

        # Insert Entities
        ent_name = s.get('concessionaire_or_contractor') or s.get('dpr_name')
        if ent_name and ent_name != "Not listed":
            cleaned_ent = clean_entity_name(ent_name)
            norm_ent = normalize_entity_key(ent_name)
            if cleaned_ent:
                cur.execute("SELECT entity_id FROM entities WHERE normalized_name = ?", (norm_ent,))
                row = cur.fetchone()
                if row:
                    ent_id = row[0]
                else:
                    cur.execute("""
                        INSERT INTO entities (name, normalized_name, entity_type)
                        VALUES (?, ?, ?)
                    """, (cleaned_ent, norm_ent, s.get('entity_role', 'contractor')))
                    ent_id = cur.lastrowid
                
                cur.execute("""
                    INSERT OR IGNORE INTO project_entities (snapshot_key, entity_id, role)
                    VALUES (?, ?, ?)
                """, (s['snapshot_key'], ent_id, s.get('entity_role', 'contractor')))

    conn.commit()
    print(f"Inserted {len(snaps_2020)} snapshots from 2020 archive into Database v3.")

    # 3. RUN MATCHING ALGORITHM
    matches_high = []
    matches_ambiguous = []
    unmatched_snaps = []

    for s in snaps_2020:
        s_key = s['snapshot_key']
        s_nh = s.get('nh_number')
        s_chs, s_che = s.get('chainage_start_km'), s.get('chainage_end_km')
        s_corr = s.get('corridor_name', '')
        s_status = s.get('status', '')

        candidates = []

        for cid, c in canon_2026.items():
            c_nhs = c['nh_numbers']
            c_chs, c_che = c['chainage_start_km'], c['chainage_end_km']
            c_corr = c['corridor_name']

            # Check NH compatibility
            nh_match = any(nh_compatible(s_nh, c_nh) for c_nh in c_nhs) if s_nh and c_nhs else True

            # Calculate Text Similarity
            sim = text_similarity(s_corr, c_corr)

            # Calculate Chainage Overlap
            iou, cov_2020, cov_2026 = calculate_chainage_overlap(s_chs, s_che, c_chs, c_che)

            # Match criteria scoring
            # High confidence if:
            # A. Same NH + high chainage overlap (IoU >= 0.70 or cov_2020 >= 0.85) + positive token overlap
            # B. Exact landmark/package match in text (sim >= 0.80) on same NH
            score = 0.0
            if nh_match:
                if iou >= 0.70 or (cov_2020 >= 0.85 and cov_2026 >= 0.60):
                    score = 0.90 + 0.10 * sim
                elif cov_2020 >= 0.50 or cov_2026 >= 0.50:
                    score = 0.65 + 0.30 * sim
                elif sim >= 0.75:
                    score = 0.70 + 0.25 * sim
                elif sim >= 0.50:
                    score = 0.45 + 0.30 * sim

            if score >= 0.45:
                candidates.append({
                    "canonical_id": cid,
                    "canonical_obj": c,
                    "score": score,
                    "iou": iou,
                    "cov_2020": cov_2020,
                    "cov_2026": cov_2026,
                    "sim": sim,
                    "nh_match": nh_match
                })

        candidates.sort(key=lambda x: x['score'], reverse=True)

        if candidates and candidates[0]['score'] >= 0.80:
            best = candidates[0]
            # Verify no close runner-up with conflicting chainage
            if len(candidates) > 1 and candidates[1]['score'] >= 0.75 and candidates[1]['canonical_id'] != best['canonical_id']:
                # Ambiguous collision -> queue for review
                matches_ambiguous.append((s, candidates[:2], "Conflicting candidate canonical projects with close match scores"))
                cur.execute("""
                    INSERT INTO match_review_queue (snapshot_key, candidate_canonical_project_id, match_reason, resolution)
                    VALUES (?, ?, ?, 'pending')
                """, (s_key, best['canonical_id'], f"Score {best['score']:.2f} but runner-up {candidates[1]['canonical_id']} score {candidates[1]['score']:.2f}"))
            else:
                matches_high.append((s, best))
                # Link canonical_project_id on snapshot
                cur.execute("""
                    UPDATE project_snapshots
                    SET canonical_project_id = ?
                    WHERE snapshot_key = ?
                """, (best['canonical_id'], s_key))
                
                # Add to project_status_history
                cur.execute("""
                    INSERT INTO project_status_history (canonical_project_id, status, source_document, snapshot_date)
                    VALUES (?, ?, ?, ?)
                """, (best['canonical_id'], s_status, s['source_document'], s['snapshot_date']))
        elif candidates and candidates[0]['score'] >= 0.50:
            best = candidates[0]
            matches_ambiguous.append((s, [best], f"Medium confidence score ({best['score']:.2f}): text sim={best['sim']:.2f}, chainage cov={best['cov_2020']:.2f}"))
            cur.execute("""
                INSERT INTO match_review_queue (snapshot_key, candidate_canonical_project_id, match_reason, resolution)
                VALUES (?, ?, ?, 'pending')
            """, (s_key, best['canonical_id'], f"Medium confidence score ({best['score']:.2f}): text sim={best['sim']:.2f}, chainage cov={best['cov_2020']:.2f}"))
        else:
            unmatched_snaps.append(s)

    conn.commit()
    conn.close()

    print("=" * 80)
    print("STAGE 13 SNAPSHOT MATCHING VERIFICATION REPORT")
    print("=" * 80)
    print(f"Total 2020 Karnataka Snapshots Evaluated : {len(snaps_2020)}")
    print(f"  - High Confidence Matches (Auto-linked): {len(matches_high)}")
    print(f"  - Ambiguous / Medium (In Review Queue) : {len(matches_ambiguous)}")
    print(f"  - Genuinely Unmatched (Historical only): {len(unmatched_snaps)}")
    print("=" * 80)

    print("\nSAMPLE OF 10 HIGH-CONFIDENCE MATCHES (2020 vs 2026 SIDE-BY-SIDE):")
    print("-" * 105)
    for i, (s20, match) in enumerate(matches_high[:10], 1):
        c26 = match['canonical_obj']
        ch20 = f"Km {s20.get('chainage_start_km')} - {s20.get('chainage_end_km')}" if s20.get('chainage_start_km') is not None else "N/A"
        ch26 = f"Km {c26.get('chainage_start_km')} - {c26.get('chainage_end_km')}" if c26.get('chainage_start_km') is not None else "N/A"
        print(f"MATCH #{i:02d} | Canonical ID: {match['canonical_id']} | Match Score: {match['score']:.2f} (IoU: {match['iou']:.2f}, TextSim: {match['sim']:.2f})")
        print(f"  [2020 ({s20['snapshot_key']})]: NH: {s20['nh_number']:8s} | Ch: {ch20:18s} | Status: {s20['status']}")
        print(f"    Corridor: {s20['corridor_name']}")
        print(f"  [2026 ({c26['snapshot_key']})]: NH: {c26['nh_numbers']} | Ch: {ch26:18s} | Status: {c26['current_status']}")
        print(f"    Corridor: {c26['corridor_name']}")
        print("-" * 105)

    if matches_ambiguous:
        print("\nSAMPLE OF AMBIGUOUS MATCHES ROUTED TO match_review_queue:")
        print("-" * 105)
        for s20, cand_list, reason in matches_ambiguous[:5]:
            best = cand_list[0]
            c26 = best['canonical_obj']
            print(f"REVIEW ITEM | Snapshot: {s20['snapshot_key']} -> Candidate: {best['canonical_id']} (Score: {best['score']:.2f})")
            print(f"  Reason: {reason}")
            print(f"  2020 Corridor: {s20['corridor_name']} (NH: {s20['nh_number']})")
            print(f"  2026 Corridor: {c26['corridor_name']} (NH: {c26['nh_numbers']})")
            print("-" * 105)


if __name__ == "__main__":
    load_and_match()
