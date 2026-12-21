#!/usr/bin/env python3
"""Read-only inspection of ORKG Comparison head, published versions and table snapshots."""
import json
import orkg_publish_manifest_dataset as common

COMPARISON_ID = "R2004571"
COMPARISON_MEDIA_TYPE = "application/vnd.orkg.comparison.v3+json"
HEADERS = {
    "Accept": COMPARISON_MEDIA_TYPE,
    "Content-Type": f"{COMPARISON_MEDIA_TYPE};charset=UTF-8",
}


def inspect_comparison(token: str, comparison_id: str) -> dict:
    data = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{comparison_id}",
        headers={"Authorization": f"Bearer {token}", **HEADERS},
    )
    identifiers = data.get("identifiers") or {}
    return {
        "id": data.get("id"),
        "title": data.get("title"),
        "description": data.get("description"),
        "published": data.get("published"),
        "sources": data.get("sources") or [],
        "identifiers": identifiers,
        "doi": identifiers.get("doi"),
        "authors": data.get("authors") or [],
        "created_at": data.get("created_at"),
        "url": f"https://orkg.org/resource/{comparison_id}",
    }


def fetch_contents(token: str, comparison_id: str) -> dict:
    return common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{comparison_id}/contents",
        headers={"Authorization": f"Bearer {token}", **HEADERS},
    )


def summarize_contents(contents: dict) -> dict:
    selected = contents.get("selected_paths") or []
    selected_ids = [
        item.get("id") for item in selected if isinstance(item, dict)
    ]
    values = contents.get("values") or {}
    table = {}
    shape_errors = []
    cell_total = 0
    empty_cells = 0

    for predicate_id in selected_ids:
        rows = values.get(predicate_id)
        if not isinstance(rows, list) or len(rows) != 1:
            shape_errors.append({
                "predicate_id": predicate_id,
                "issue": "expected exactly one row",
                "actual_rows": len(rows) if isinstance(rows, list) else None,
            })
            table[predicate_id] = []
            continue
        cells = rows[0].get("values") if isinstance(rows[0], dict) else None
        if not isinstance(cells, list):
            shape_errors.append({
                "predicate_id": predicate_id,
                "issue": "row has no values array",
            })
            table[predicate_id] = []
            continue

        cell_values = []
        for cell in cells:
            cell_total += 1
            if not isinstance(cell, dict):
                empty_cells += 1
                cell_values.append(None)
                continue
            label = cell.get("label")
            if not isinstance(label, str) or not label.strip():
                empty_cells += 1
            cell_values.append({
                "id": cell.get("id"),
                "type": cell.get("type"),
                "label": label,
            })
        if len(cells) != len(contents.get("titles") or []):
            shape_errors.append({
                "predicate_id": predicate_id,
                "issue": "cell count differs from comparison column count",
                "cell_count": len(cells),
                "column_count": len(contents.get("titles") or []),
            })
        table[predicate_id] = cell_values

    return {
        "selected_paths": selected,
        "selected_path_ids": selected_ids,
        "titles": contents.get("titles") or [],
        "dimension_count": len(selected_ids),
        "cell_count": cell_total,
        "empty_cell_count": empty_cells,
        "shape_errors": shape_errors,
        "table": table,
    }


def main():
    token = common.obtain_token()
    head = inspect_comparison(token, COMPARISON_ID)
    head_contents = summarize_contents(fetch_contents(token, COMPARISON_ID))

    versions = (((common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}",
        headers={"Authorization": f"Bearer {token}", **HEADERS},
    ).get("versions") or {}).get("published") or []))

    version_results = []
    for item in versions:
        version_id = item.get("id") if isinstance(item, dict) else None
        if not version_id:
            continue
        try:
            version = inspect_comparison(token, version_id)
            contents_summary = summarize_contents(fetch_contents(token, version_id))
            version_results.append({
                "comparison": version,
                "contents": contents_summary,
            })
        except common.SafeFailure as error:
            version_results.append({
                "id": version_id,
                "inspection_error": str(error),
                "url": f"https://orkg.org/resource/{version_id}",
            })

    latest_published = version_results[0] if version_results else None
    content_equal = None
    sources_equal = None
    if latest_published and latest_published.get("contents"):
        published_contents = latest_published["contents"]
        content_equal = (
            head_contents["selected_path_ids"] == published_contents["selected_path_ids"]
            and head_contents["table"] == published_contents["table"]
        )
        sources_equal = head.get("sources") == latest_published["comparison"].get("sources")

    print(json.dumps({
        "comparison_head": head,
        "head_contents": head_contents,
        "published_versions": versions,
        "published_version_details": version_results,
        "head_matches_latest_published_snapshot": {
            "selected_paths_and_cell_values_equal": content_equal,
            "source_lists_equal": sources_equal,
        },
        "writes_performed": False,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

# [ORKG_READ_ONLY] Inspect Comparison R2004571 head and all immutable published versions before v2 planning; no writes.
# 2026-12-21: final pre-v2 read-only state inspection; no write behavior.
