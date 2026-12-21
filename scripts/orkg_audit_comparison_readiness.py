#!/usr/bin/env python3
"""Read-only publication-readiness audit of ORKG Comparison R2004571."""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import get_all_statements, exact_object_ids

COMPARISON_ID = "R2004571"
COMPARISON_TITLE = "SEO, AIO, and DIO as Characterized in Beránek (2026), Chapter 2"
MEDIA = "application/vnd.orkg.comparison.v3+json"
PAPER_ID = "R2000437"
PROFILE_IDS = ["R2004568", "R2004569", "R2004570"]
CONCEPT_IDS = {
    "SEO": "R2004566",
    "AIO": "R2004567",
    "DIO": "R2000483",
}
PROFILE_LABELS = {
    "R2004568": "SEO as characterized in Beránek (2026), Chapter 2",
    "R2004569": "AIO as characterized in Beránek (2026), Chapter 2",
    "R2004570": "DIO as characterized in Beránek (2026), Chapter 2",
}
DIMENSIONS = [
    ("P233014", "Primary optimization object"),
    ("P233015", "Visibility locus"),
    ("P228003", "Optimization objective"),
    ("P33", "Approach"),
    ("P233016", "Boundedness of the optimization target"),
    ("P233017", "Transparency of relevant system behavior"),
    ("P233018", "Measurability as described in the source"),
    ("P233019", "Scope of intervention"),
    ("P233020", "Correction of the failure described"),
    ("P233021", "Skill requirements"),
]
PREDICATE_IDS = [x[0] for x in DIMENSIONS]

def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Accept": MEDIA}

def safe_resource(token: str, rid: str) -> dict:
    item = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{rid}",
        headers=common.api_headers(token),
    )
    return {
        "id": item.get("id"),
        "label": item.get("label"),
        "uri": item.get("uri"),
        "classes": item.get("classes"),
        "extraction_method": item.get("extraction_method"),
    }

def compact_statements(token: str, rows: list[dict]) -> list[dict]:
    result = []
    for row in rows:
        obj = row.get("object") or {}
        rid = obj.get("id")
        obj_label = obj.get("label")
        datatype = obj.get("datatype")
        if isinstance(rid, str) and rid.startswith("L"):
            try:
                literal = common.get_json(
                    f"{common.ORKG_BASE}/api/literals/{rid}",
                    headers=common.api_headers(token),
                )
                obj_label = literal.get("label")
                datatype = literal.get("datatype")
            except common.SafeFailure:
                pass
        elif isinstance(rid, str) and rid.startswith("R"):
            try:
                obj_label = safe_resource(token, rid).get("label") or obj_label
            except common.SafeFailure:
                pass
        result.append({
            "statement_id": row.get("id"),
            "subject_id": (row.get("subject") or {}).get("id"),
            "predicate_id": (row.get("predicate") or {}).get("id"),
            "predicate_label": (row.get("predicate") or {}).get("label"),
            "object_id": rid,
            "object_label": obj_label,
            "datatype": datatype,
        })
    return result

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        comparison = common.get_json(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}",
            headers=auth(token),
        )
        contents = common.get_json(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}/contents",
            headers=auth(token),
        )
        comparison_resource = safe_resource(token, COMPARISON_ID)

        selected = contents.get("selected_paths") or []
        selected_ids = [
            item.get("id") for item in selected if isinstance(item, dict)
        ]
        values = contents.get("values") or {}
        table = {}
        cell_errors = []
        for pid, label in DIMENSIONS:
            rows = values.get(pid)
            row_out = []
            if not isinstance(rows, list) or len(rows) != 1:
                cell_errors.append({
                    "predicate_id": pid,
                    "label": label,
                    "error": "expected exactly one row",
                    "actual_rows": len(rows) if isinstance(rows, list) else None,
                })
                table[pid] = row_out
                continue
            cells = rows[0].get("values") if isinstance(rows[0], dict) else None
            if not isinstance(cells, list) or len(cells) != 3:
                cell_errors.append({
                    "predicate_id": pid,
                    "label": label,
                    "error": "expected exactly three cells",
                    "actual_cells": len(cells) if isinstance(cells, list) else None,
                })
                table[pid] = row_out
                continue
            for index, cell in enumerate(cells):
                row_out.append({
                    "profile_id": PROFILE_IDS[index] if index < len(PROFILE_IDS) else None,
                    "profile_label": PROFILE_LABELS.get(PROFILE_IDS[index]) if index < len(PROFILE_IDS) else None,
                    "value": cell.get("label") if isinstance(cell, dict) else None,
                    "object_id": cell.get("id") if isinstance(cell, dict) else None,
                    "object_type": cell.get("type") if isinstance(cell, dict) else None,
                })
                if not isinstance(cell, dict) or not isinstance(cell.get("label"), str) or not cell["label"].strip():
                    cell_errors.append({
                        "predicate_id": pid,
                        "label": label,
                        "cell_index": index,
                        "error": "empty or invalid cell",
                    })
            table[pid] = row_out

        source_ids = [
            item.get("id") for item in (comparison.get("sources") or [])
            if isinstance(item, dict)
        ]

        profiles = {}
        for profile_id in PROFILE_IDS:
            label = PROFILE_LABELS[profile_id]
            profile = safe_resource(token, profile_id)
            statements = get_all_statements(token, subject_id=profile_id)
            profiles[profile_id] = {
                "resource": profile,
                "statements": compact_statements(token, statements),
            }

        concepts = {
            key: safe_resource(token, rid)
            for key, rid in CONCEPT_IDS.items()
        }

        comparison_statements = get_all_statements(token, subject_id=COMPARISON_ID)
        comparison_incoming = common.get_statements(token, object_id=COMPARISON_ID)
        paper_contributions = get_all_statements(token, subject_id=PAPER_ID, predicate_id="P31")

        invariants = {
            "comparison_id_matches": comparison.get("id") == COMPARISON_ID,
            "comparison_title_matches": comparison.get("title") == COMPARISON_TITLE,
            "comparison_is_unpublished": comparison.get("published") is False,
            "source_order_matches_profiles": source_ids == PROFILE_IDS,
            "selected_paths_match_ten_dimensions": selected_ids == PREDICATE_IDS,
            "three_profiles_attached_to_paper": all(
                profile_id in exact_object_ids(paper_contributions)
                for profile_id in PROFILE_IDS
            ),
            "all_cells_nonempty_and_three_wide": len(cell_errors) == 0,
        }

        result = {
            "audit": "READ_ONLY_PUBLICATION_READINESS",
            "comparison": {
                "api_record": comparison,
                "resource_record": comparison_resource,
                "outgoing_statements": compact_statements(token, comparison_statements),
                "incoming_statements": compact_statements(token, comparison_incoming),
            },
            "comparison_contents": {
                "selected_paths": selected,
                "table": table,
                "cell_errors": cell_errors,
            },
            "source_paper": {
                "id": PAPER_ID,
                "contribution_ids": sorted(exact_object_ids(paper_contributions)),
                "expected_profile_links_present": all(
                    profile_id in exact_object_ids(paper_contributions)
                    for profile_id in PROFILE_IDS
                ),
            },
            "profiles": profiles,
            "concepts": concepts,
            "invariants": invariants,
            "all_invariants_pass": all(invariants.values()),
            "writes_performed": 0,
        }
        print("ORKG_COMPARISON_READINESS_AUDIT: SUCCESS")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_COMPARISON_READINESS_AUDIT: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_COMPARISON_READINESS_AUDIT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Audit live Comparison metadata, content values, source Contributions, semantic concepts and publication-readiness invariants; no writes.
