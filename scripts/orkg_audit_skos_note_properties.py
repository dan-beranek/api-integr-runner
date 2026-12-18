#!/usr/bin/env python3
"""Read-only exact URI lookup for SKOS scopeNote and historyNote in ORKG."""
import json
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://orkg.org/api/predicates"
PROPERTIES = {
    "scopeNote": "http://www.w3.org/2004/02/skos/core#scopeNote",
    "historyNote": "http://www.w3.org/2004/02/skos/core#historyNote",
}

def lookup(uri: str) -> list[dict]:
    query = urlencode({"uri": uri, "page": 0, "size": 100})
    request = Request(
        f"{BASE}?{query}",
        headers={"Accept": "application/json", "User-Agent": "DIO-ODI-SKOS-note-URI-audit/1.0"},
    )
    with urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict) and isinstance(payload.get("content"), list):
        items = payload["content"]
    else:
        raise RuntimeError("Unexpected ORKG predicate collection response.")
    if not all(isinstance(item, dict) for item in items):
        raise RuntimeError("ORKG returned a non-object predicate result.")
    return [item for item in items if item.get("uri") == uri]

def main() -> int:
    result = {
        "schema": "dio-odi-orkg-skos-note-uri-audit/1.0.0",
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "read_only": True,
        "production_writes_performed": False,
        "predicates": {},
    }
    for name, uri in PROPERTIES.items():
        matches = lookup(uri)
        result["predicates"][name] = {
            "uri": uri,
            "exact_match_count": len(matches),
            "matches": [
                {"id": item.get("id"), "label": item.get("label"), "uri": item.get("uri")}
                for item in matches
            ],
        }
        if len(matches) > 1:
            raise RuntimeError(f"Multiple ORKG predicates use the exact {name} URI.")
    with open("orkg-skos-note-uri-audit.json", "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
