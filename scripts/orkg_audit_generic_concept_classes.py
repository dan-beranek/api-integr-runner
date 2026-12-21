#!/usr/bin/env python3
"""Read-only ORKG class discovery for selecting a valid generic concept class."""
from __future__ import annotations
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        ids = ["C123080", "C139003"]
        class_details = {}
        for class_id in ids:
            class_details[class_id] = common.get_json(
                f"{common.ORKG_BASE}/api/classes/{class_id}",
                headers=common.api_headers(token),
            )

        params = urlencode({"q": "Concept", "exact": "false", "page": 0, "size": 100})
        payload = common.get_json(
            f"{common.ORKG_BASE}/api/classes?{params}",
            headers=common.api_headers(token),
        )
        results = common.page_content(payload, "ORKG class search")

        print("ORKG_GENERIC_CONCEPT_CLASS_AUDIT: SUCCESS")
        print(json.dumps({
            "read_only": True,
            "known_class_details": class_details,
            "concept_search": results,
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_GENERIC_CONCEPT_CLASS_AUDIT: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_GENERIC_CONCEPT_CLASS_AUDIT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Inspect generic concept and known DIO class metadata; no writes.
