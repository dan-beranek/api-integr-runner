#!/usr/bin/env python3
"""Read-only status inspection for ORKG Comparison R2004571 after an ambiguous publish response."""
import json
import orkg_publish_manifest_dataset as common

COMPARISON_ID = "R2004571"
COMPARISON_MEDIA_TYPE = "application/vnd.orkg.comparison.v3+json"

def main():
    token = common.obtain_token()
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": COMPARISON_MEDIA_TYPE,
        "Content-Type": f"{COMPARISON_MEDIA_TYPE};charset=UTF-8",
    }
    data = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{COMPARISON_ID}",
        headers=headers,
    )
    versions = data.get("versions") or {}
    identifiers = data.get("identifiers") or {}
    result = {
        "comparison_id": data.get("id"),
        "title": data.get("title"),
        "published": data.get("published"),
        "published_versions": versions.get("published"),
        "doi": identifiers.get("doi"),
        "url": f"https://orkg.org/resource/{COMPARISON_ID}",
        "writes_performed": False,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
