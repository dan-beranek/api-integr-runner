#!/usr/bin/env python3
"""Read-only inspection of ORKG Comparison head and its published versions."""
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
        "published": data.get("published"),
        "identifiers": identifiers,
        "doi": identifiers.get("doi"),
        "created_at": data.get("created_at"),
        "url": f"https://orkg.org/resource/{comparison_id}",
    }

def main():
    token = common.obtain_token()
    head = inspect_comparison(token, COMPARISON_ID)
    published_versions = ((common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}",
        headers={"Authorization": f"Bearer {token}", **HEADERS},
    ).get("versions") or {}).get("published") or [])

    version_results = []
    for item in published_versions:
        version_id = item.get("id") if isinstance(item, dict) else None
        if not version_id:
            continue
        try:
            version_results.append(inspect_comparison(token, version_id))
        except common.SafeFailure as error:
            version_results.append({
                "id": version_id,
                "inspection_error": str(error),
                "url": f"https://orkg.org/resource/{version_id}",
            })

    resource_results = []
    for item in published_versions:
        version_id = item.get("id") if isinstance(item, dict) else None
        if not version_id:
            continue
        try:
            resource = common.get_json(
                f"{common.ORKG_BASE}/api/resources/{version_id}",
                headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            )
            resource_results.append({
                "id": resource.get("id"),
                "label": resource.get("label"),
                "classes": resource.get("classes"),
                "uri": resource.get("uri"),
                "url": f"https://orkg.org/resource/{version_id}",
            })
        except common.SafeFailure as error:
            resource_results.append({"id": version_id, "inspection_error": str(error)})

    print(json.dumps({
        "comparison_head": head,
        "published_versions": published_versions,
        "published_version_details": version_results,
        "published_version_resource_details": resource_results,
        "writes_performed": False,
    }, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

# [ORKG_READ_ONLY] Inspect Comparison R2004571 head and all immutable published versions before v2 planning; no writes.
