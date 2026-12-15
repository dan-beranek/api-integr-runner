#!/usr/bin/env python3
"""Read-only discovery of ORKG classes and predicates relevant to DIO-MF.

This script only issues GET requests. It does not create or modify ORKG data.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://orkg.org"
DELAY = 0.1
CLASS_TERMS = ["metric", "measurement", "method", "methodology", "specification", "component", "software"]
PREDICATE_TERMS = [
    "has part", "part of", "uses", "has method", "has status",
    "has identifier", "has definition", "has layer", "related to",
    "has input", "has output", "measures", "based on",
]

def get_json(path: str, params: dict | None = None):
    url = f"{BASE}{path}"
    if params:
        url += "?" + urlencode(params)
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "DIO-ORKG-Schema-Probe/0.1"})
    try:
        with urlopen(req, timeout=40) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return {"_probe_error": type(exc).__name__, "_path": path}
    time.sleep(DELAY)
    return result

def items(payload):
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("content", "items", "results"):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []

def main():
    classes = {}
    predicates = {}
    errors = []
    for term in CLASS_TERMS:
        payload = get_json("/api/classes", {"q": term, "size": 100})
        rows = items(payload)
        if isinstance(payload, dict) and payload.get("_probe_error"):
            errors.append(payload)
        for row in rows:
            if isinstance(row, dict) and row.get("id"):
                classes[row["id"]] = row
    for term in PREDICATE_TERMS:
        payload = get_json("/api/predicates", {"q": term, "size": 100})
        rows = items(payload)
        if isinstance(payload, dict) and payload.get("_probe_error"):
            errors.append(payload)
        for row in rows:
            if isinstance(row, dict) and row.get("id"):
                predicates[row["id"]] = row

    # Resolve known predicate IDs used in the existing DIO graph.
    known_predicate_ids = ["P17", "P31", "P32", "P121000", "P15001", "P104007", "P184097", "P20115"]
    known_predicates = {}
    for pid in known_predicate_ids:
        payload = get_json(f"/api/predicates/{pid}")
        if isinstance(payload, dict) and payload.get("id"):
            known_predicates[pid] = payload
        else:
            errors.append({"id": pid, "error": payload.get("_probe_error", "unexpected_response") if isinstance(payload, dict) else "unexpected_response"})

    # Inspect the existing methodology resource's class assignments and direct statements.
    methodology = get_json("/api/resources/R2003156")
    if not isinstance(methodology, dict) or not methodology.get("id"):
        errors.append({"resource": "R2003156", "error": "resource_lookup_failed"})
        methodology = {}

    result = {
        "schema": "dio-orkg-schema-probe/0.1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "read_only": True,
        "methodology_resource": {
            "id": methodology.get("id"),
            "label": methodology.get("label"),
            "classes": methodology.get("classes", []),
            "uri": methodology.get("uri"),
        },
        "class_search_terms": CLASS_TERMS,
        "classes": sorted(classes.values(), key=lambda x: (x.get("label") or "").lower()),
        "predicate_search_terms": PREDICATE_TERMS,
        "predicates": sorted(predicates.values(), key=lambda x: (x.get("label") or "").lower()),
        "known_predicates": known_predicates,
        "errors": errors,
    }
    os.makedirs("orkg-schema-probe", exist_ok=True)
    with open("orkg-schema-probe/schema.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({
        "schema": result["schema"],
        "methodology_resource": result["methodology_resource"],
        "class_matches": len(result["classes"]),
        "predicate_matches": len(result["predicates"]),
        "known_predicates_resolved": len(known_predicates),
        "errors": errors,
    }, ensure_ascii=False, indent=2))
    return 0 if not errors else 1

if __name__ == "__main__":
    raise SystemExit(main())
