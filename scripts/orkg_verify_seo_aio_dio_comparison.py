#!/usr/bin/env python3
"""Read-only verification of the SEO/AIO/DIO ORKG Comparison draft."""
from __future__ import annotations
import json
import orkg_publish_manifest_dataset as common

COMPARISON_ID = "R2004571"
EXPECTED_SOURCES = ["R2004568", "R2004569", "R2004570"]
EXPECTED_PATHS = [
    "P233014", "P233015", "P228003", "P33", "P233016",
    "P233017", "P233018", "P233019", "P233020", "P233021",
]
MEDIA = "application/vnd.orkg.comparison.v3+json"

def main() -> int:
    token = common.obtain_token()
    headers = {"Authorization": f"Bearer {token}", "Accept": MEDIA}
    comparison = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}", headers=headers
    )
    contents = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}/contents", headers=headers
    )
    sources = [
        item.get("id") for item in (comparison.get("sources") or [])
        if isinstance(item, dict)
    ]
    selected = [
        item.get("id") for item in (contents.get("selected_paths") or [])
        if isinstance(item, dict)
    ]
    values = contents.get("values") or {}
    table = {}
    errors = []
    for predicate_id in EXPECTED_PATHS:
        rows = values.get(predicate_id)
        if not isinstance(rows, list) or len(rows) != 1:
            errors.append(f"{predicate_id}: expected exactly one row")
            table[predicate_id] = rows
            continue
        cells = rows[0].get("values") if isinstance(rows[0], dict) else None
        if not isinstance(cells, list) or len(cells) != 3:
            errors.append(f"{predicate_id}: expected exactly three cell values")
            table[predicate_id] = rows
            continue
        table[predicate_id] = [
            cell.get("label") if isinstance(cell, dict) else None
            for cell in cells
        ]
        if any(value is None for value in table[predicate_id]):
            errors.append(f"{predicate_id}: one or more cells are empty")

    if comparison.get("id") != COMPARISON_ID:
        errors.append("comparison ID mismatch")
    if comparison.get("published") is not False:
        errors.append("comparison is not explicitly marked unpublished")
    if sources != EXPECTED_SOURCES:
        errors.append(f"source mismatch: {sources}")
    if selected != EXPECTED_PATHS:
        errors.append(f"selected path mismatch: {selected}")

    result = {
        "status": "VERIFIED" if not errors else "VERIFICATION_FAILED",
        "comparison": {
            "id": comparison.get("id"),
            "title": comparison.get("title"),
            "published": comparison.get("published"),
            "sources": sources,
        },
        "selected_paths": selected,
        "table_cells": table,
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as error:
        print(f"ORKG Comparison verification failed: {error}")
        raise SystemExit(1)
