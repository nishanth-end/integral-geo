"""
NHAI Project Identity Module.
Computes stable, derived project keys across monthly PDF snapshots
and provides fuzzy candidate matching for potential project updates.
"""

import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple, Union
from rapidfuzz import fuzz

KEY_VERSION = 1


def normalize_nh(nh_raw: Optional[Union[str, int]]) -> str:
    """
    Normalize NH number to a standard format: 'NH-XX' or 'NE-XX'.
    Handles variants like '48', 'NH 48', 'NH-48', 'NH48', 'NE-7', 'NE 7', 'NE7'.
    Garbled comma-separated strings (e.g. '4,44,444') or missing/empty values return empty string ''.
    """
    if nh_raw is None:
        return ""
    raw = str(nh_raw).strip()
    if not raw or "," in raw:
        return ""

    raw_upper = raw.upper()

    # Expressways: NE-7, NE 7, NE7
    ne_match = re.match(r"^NE[\s\-_]?(\d+)$", raw_upper)
    if ne_match:
        return f"NE-{ne_match.group(1)}"

    # National Highways: strip leading NH, spaces, hyphens
    core = re.sub(r"^NH[\s\-_]?", "", raw_upper).strip()
    if core and re.match(r"^[0-9]+[A-Z]?$", core):
        return f"NH-{core}"

    return ""


def normalize_state_list(states: Optional[Union[str, List[str]]]) -> str:
    """
    Normalize states to a comma-separated, alphabetically sorted string of title-cased states.
    e.g. 'Karnataka, Maharashtra' -> 'Karnataka,Maharashtra'
         ['Maharashtra', 'Karnataka'] -> 'Karnataka,Maharashtra'
    Missing/empty values return empty string ''.
    """
    if not states:
        return ""
    if isinstance(states, str):
        parts = [s.strip() for s in states.split(",") if s.strip()]
    else:
        parts = [str(s).strip() for s in states if str(s).strip()]

    cleaned = sorted({p.title() for p in parts})
    return ",".join(cleaned)


def normalize_chainage(val: Optional[Union[float, int, str]]) -> str:
    """
    Normalize chainage distance to string float km formatted to 3 decimal places.
    e.g. 75 -> '75.000', 555.017 -> '555.017'.
    Missing/None/invalid values return empty string ''.
    """
    if val is None or val == "":
        return ""
    try:
        f_val = float(val)
        return f"{f_val:.3f}"
    except (ValueError, TypeError):
        return ""


def normalize_name(name: Optional[str]) -> str:
    """
    Normalize project/corridor name: lowercased, collapse whitespace, strip punctuation.
    Missing/empty values return empty string ''.
    """
    if not name:
        return ""
    # Replace non-alphanumeric characters with space
    s = re.sub(r"[^\w\s]", " ", str(name).lower())
    # Collapse multiple whitespace characters into a single space
    return re.sub(r"\s+", " ", s).strip()


def make_project_key(row: Dict[str, Any]) -> str:
    """
    Generate 16-hex character stable project key:
    sha256 of 'v1|{nh}|{sorted states joined}|{chainage_start}|{chainage_end}|{normalized name}'
    Missing fields are represented as empty tokens.
    Excludes cost, dates, status, completion %, and contractor.
    """
    nh = normalize_nh(row.get("nh_number") if "nh_number" in row else row.get("nh"))
    st = normalize_state_list(
        row.get("state_raw")
        if "state_raw" in row
        else row.get("states", row.get("state"))
    )
    cs = normalize_chainage(row.get("chainage_start_km", row.get("chainage_start")))
    ce = normalize_chainage(row.get("chainage_end_km", row.get("chainage_end")))
    nm = normalize_name(
        row.get("corridor_name")
        if "corridor_name" in row
        else row.get("project_name_raw", row.get("name"))
    )

    token = f"v{KEY_VERSION}|{nh}|{st}|{cs}|{ce}|{nm}"
    return hashlib.sha256(token.encode("utf-8")).hexdigest()[:16]


def assign_batch_keys(
    rows: List[Dict[str, Any]]
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Assign stable project keys to a list of rows from the same PDF/batch.
    Same-PDF collision handling:
      If multiple rows produce the exact same base key, the first occurrence keeps
      the base key, and subsequent occurrences receive an ordinal suffix ('-1', '-2', etc.).
    Returns (assigned_rows, collisions_reported).
    """
    seen_counts: Dict[str, int] = {}
    assigned_rows: List[Dict[str, Any]] = []
    collisions_reported: List[Dict[str, Any]] = []

    for row in rows:
        r = dict(row)
        base_key = make_project_key(r)
        count = seen_counts.get(base_key, 0)
        seen_counts[base_key] = count + 1

        if count == 0:
            r["project_key"] = base_key
        else:
            final_key = f"{base_key}-{count}"
            r["project_key"] = final_key
            collisions_reported.append(
                {
                    "base_key": base_key,
                    "assigned_key": final_key,
                    "row": r,
                    "collision_index": count,
                }
            )

        r["key_version"] = KEY_VERSION
        assigned_rows.append(r)

    return assigned_rows, collisions_reported


def find_fuzzy_candidates(
    row: Dict[str, Any],
    existing_projects: List[Dict[str, Any]],
    threshold: float = 75.0,
) -> List[Tuple[Dict[str, Any], float]]:
    """
    Find candidate projects from existing_projects that match row fuzzy on normalized name.
    Restricted to candidates sharing the same NH number OR having at least one overlapping state.
    Returns list of (candidate_dict, score) sorted descending by score.
    Never auto-merges.
    """
    target_nh = normalize_nh(row.get("nh_number", row.get("nh")))
    target_states_str = normalize_state_list(
        row.get("state_raw", row.get("states", row.get("state")))
    )
    target_states = set(target_states_str.split(",")) if target_states_str else set()
    target_name = normalize_name(
        row.get("corridor_name", row.get("project_name_raw", row.get("name")))
    )

    if not target_name:
        return []

    candidates: List[Tuple[Dict[str, Any], float]] = []

    for ep in existing_projects:
        ep_nh = normalize_nh(ep.get("nh_number", ep.get("nh")))
        ep_states_str = normalize_state_list(
            ep.get("state_raw", ep.get("states", ep.get("state")))
        )
        ep_states = set(ep_states_str.split(",")) if ep_states_str else set()

        # Restriction: must share the same non-empty NH or share at least one state
        same_nh = bool(target_nh and ep_nh and target_nh == ep_nh)
        overlap_state = bool(target_states and ep_states and (target_states & ep_states))

        if not (same_nh or overlap_state):
            continue

        ep_name = normalize_name(
            ep.get("corridor_name", ep.get("project_name_raw", ep.get("name")))
        )
        if not ep_name:
            continue

        # Compute rapidfuzz score (token_sort_ratio handles slight re-orderings well)
        score = float(fuzz.token_sort_ratio(target_name, ep_name))
        if score >= threshold:
            candidates.append((ep, score))

    candidates.sort(key=lambda x: x[1], reverse=True)
    return candidates
