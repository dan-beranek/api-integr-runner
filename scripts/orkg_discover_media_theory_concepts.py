#!/usr/bin/env python3
"""Read-only ORKG discovery of media-theory concepts for the DIO intellectual-lineage branch."""
from __future__ import annotations
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

TERMS = [
    "ideology",
    "hegemony",
    "discourse",
    "representation",
    "power",
    "nodal point",
    "articulation",
    "signifying practices",
    "media studies",
]

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        results = {}
        for term in TERMS:
            params = urlencode({"q": term, "exact": "false", "page": 0, "size": 50})
            payload = common.get_json(
                f"{common.ORKG_BASE}/api/resources?{params}",
                headers=common.api_headers(token),
            )
            rows = common.page_content(payload, "ORKG media-theory concept search")
            results[term] = [
                {
                    "id": item.get("id"),
                    "label": item.get("label"),
                    "uri": item.get("uri"),
                    "classes": item.get("classes"),
                }
                for item in rows[:25]
            ]

        print("ORKG_MEDIA_THEORY_CONCEPT_DISCOVERY: SUCCESS")
        print(json.dumps({
            "read_only": True,
            "terms": TERMS,
            "results": results,
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_MEDIA_THEORY_CONCEPT_DISCOVERY: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_MEDIA_THEORY_CONCEPT_DISCOVERY: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Search existing ORKG concept nodes in the media-theory lineage; no writes.
