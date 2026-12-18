#!/usr/bin/env python3
"""Read-only inventory of the DIO/ODI subgraph in production ORKG.

The traversal starts from established DIO hub and branch anchors. It preserves
ORKG IDs and statement IDs, but does not recursively follow citations or broad
related-to links into unrelated research graphs. It never writes to ORKG.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from collections import deque
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://orkg.org"
PAGE_SIZE = 100
MAX_NODES = 12000
MAX_STATEMENTS = 60000
REQUEST_DELAY = 0.08

# Existing ORKG identities from the DIO hub, vocabulary and publication workflows.
SEEDS = {
    "R2000441", "R2000437", "R2000442", "R2000480", "R2000463",
    "R2000482", "R2000524", "R2000526", "R2001008", "R2001010",
    "R2001013", "R2001014", "R2001050", "R2001055", "R2001062",
    "R2001063", "R2001064", "R2001065", "R2000440", "R2001066",
    "R2001067", "R2001068", "R2001069", "R2001070", "R2001071",
    "R2003153", "R2003155", "R2003156",
    # DIO/ODI Reference Vocabulary concepts already mapped to ORKG.
    "R2000483", "R2001034", "R2000484", "R2000485", "R2000486",
    "R2000487", "R2000488", "R2000489", "R2000490", "R2000491",
    "R2000492", "R2000493", "R2000494", "R2000495", "R2000496",
    "R2000497", "R2000498", "R2000499", "R2000500", "R2000501",
    "R2000502", "R2000503", "R2000504", "R2000505", "R2000506",
    "R2000507", "R2000508", "R2000509", "R2000510", "R2000511",
    "R2000512", "R2000525", "R2000527", "R2000528", "R2000529",
    "R2000530", "R2000531", "R2000532", "R2000533",
    # External ontology identities for the OLS-imported SKOS note Predicates.
    "P232022", "P232023",
    # All twelve DIO-MF method resources. Some are pre-existing generic ORKG
    # resources and therefore need explicit seeds for their method metadata
    # Statements to enter the bounded DIO-focused audit snapshot.
    "R182151", "R2003228", "R325619", "R691945", "R205032", "R2003229",
    "R2003230", "R2003231", "R285709", "R2003232", "R2003233", "R371149",
}


def parse_additional_seed_ids(raw: str | None) -> set[str]:
    """Parse optional, bounded Resource/Predicate IDs for read-only graph traversal."""
    if not raw or not raw.strip():
        return set()
    values = [part.strip() for part in raw.split(",")]
    if any(not value for value in values):
        raise ValueError("ORKG_ADDITIONAL_SEED_IDS contains an empty ID.")
    if len(values) > 20 or len(set(values)) != len(values):
        raise ValueError("ORKG_ADDITIONAL_SEED_IDS accepts at most 20 unique IDs.")
    invalid = [value for value in values if not re.fullmatch(r"[PR][0-9]+", value)]
    if invalid:
        raise ValueError("Invalid additional ORKG seed ID(s): " + ", ".join(invalid))
    return set(values)

# These predicates express internal structure, not bibliographic discovery.
# In particular, P121000 (Cites) and P15001 (related to) are retained as edges
# but never used to expand arbitrary papers or their contribution trees.
STRUCTURAL_EXPANSION_PREDICATES = {
    "P31", "P32", "P17", "hasPublishedVersion", "SCHEMAORG:version",
    "P104007", "P184097", "P20115",
    # DIO-MF's explicit methodology, method-usage and directed metric relations.
    "P232000", "P232001", "P232002", "P232003",
}
DOMAIN_CLASSES = {"C139003", "C123080", "C164000", "Contribution", "Problem"}
DIO_URI_PREFIXES = (
    "https://vocab.danielberanek.cz/dio-odi/",
    "https://vocab.danielberanek.cz/mappings/",
    "https://method.danielberanek.cz/",
    "https://danielberanek.cz/",
)

def get_json(url: str) -> dict:
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "DIO-ORKG-Graph-Audit/0.2"})
    try:
        with urlopen(req, timeout=40) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"GET failed for {url.split('?')[0]} ({type(exc).__name__})") from None
    if not isinstance(payload, dict):
        raise RuntimeError("ORKG returned a non-object JSON response.")
    time.sleep(REQUEST_DELAY)
    return payload

def page_items(payload: dict) -> list[dict]:
    items = payload.get("content")
    if not isinstance(items, list):
        raise RuntimeError("Unexpected ORKG collection response: missing content[].")
    return [x for x in items if isinstance(x, dict)]

def all_statements(direction: str, resource_id: str) -> list[dict]:
    found = []
    page = 0
    while True:
        params = {f"{direction}_id": resource_id, "page": page, "size": PAGE_SIZE}
        payload = get_json(f"{BASE}/api/statements?{urlencode(params)}")
        items = page_items(payload)
        found.extend(items)
        page_info = payload.get("page") or payload.get("pageable") or {}
        total_pages = payload.get("totalPages")
        if total_pages is None and isinstance(page_info, dict):
            total_pages = page_info.get("totalPages")
        if total_pages is None:
            if len(items) < PAGE_SIZE:
                break
        elif page + 1 >= int(total_pages):
            break
        page += 1
        if page > 1000:
            raise RuntimeError("Pagination safety limit exceeded.")
    return found

def node_snapshot(entity: dict | None) -> dict | None:
    if not isinstance(entity, dict) or not isinstance(entity.get("id"), str):
        return None
    return {
        "id": entity.get("id"),
        "label": entity.get("label"),
        "entity_type": entity.get("_class"),
        "classes": entity.get("classes") or [],
        "uri": entity.get("uri"),
        "datatype": entity.get("datatype"),
        "created_at": entity.get("created_at"),
        "created_by": entity.get("created_by"),
    }

def should_expand(node: dict, predicate_id: str | None, seed_ids: set[str] | None = None) -> bool:
    if node["id"] in (seed_ids if seed_ids is not None else SEEDS):
        return True
    uri = node.get("uri") or ""
    if any(uri.startswith(prefix) for prefix in DIO_URI_PREFIXES):
        return True
    classes = set(node.get("classes") or [])
    if classes & {"C139003", "C123080", "C164000"}:
        # The DIO-MF Metric Specification class is a bounded first-party branch.
        return True
    # Contributions/problems are part of the DIO graph only when reached
    # through an explicit structural edge. Papers cited by DIO papers are not.
    return bool(classes & {"Contribution", "Problem"}) and predicate_id in STRUCTURAL_EXPANSION_PREDICATES

def main() -> int:
    try:
        additional_seed_ids = parse_additional_seed_ids(os.getenv("ORKG_ADDITIONAL_SEED_IDS", ""))
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    seed_ids = SEEDS | additional_seed_ids

    nodes: dict[str, dict] = {}
    statements: dict[str, dict] = {}
    queue = deque(sorted(seed_ids))
    visited = set()
    truncated = False

    while queue:
        resource_id = queue.popleft()
        if resource_id in visited:
            continue
        visited.add(resource_id)
        if len(visited) > MAX_NODES or len(statements) >= MAX_STATEMENTS:
            truncated = True
            break

        for direction in ("subject", "object"):
            for statement in all_statements(direction, resource_id):
                sid = statement.get("id")
                if not isinstance(sid, str):
                    continue
                statements[sid] = statement
                predicate = node_snapshot(statement.get("predicate"))
                predicate_id = predicate["id"] if predicate else None
                for role in ("subject", "predicate", "object"):
                    snap = node_snapshot(statement.get(role))
                    if snap:
                        prior = nodes.get(snap["id"], {})
                        nodes[snap["id"]] = {**prior, **{k: v for k, v in snap.items() if v not in (None, [], "")}}
                        if role != "predicate" and should_expand(nodes[snap["id"]], predicate_id, seed_ids) and snap["id"] not in visited:
                            queue.append(snap["id"])
                if len(statements) >= MAX_STATEMENTS:
                    truncated = True
                    break
            if truncated:
                break
        if truncated:
            break

    edge_rows = []
    for sid, st in sorted(statements.items()):
        s, p, o = (node_snapshot(st.get(k)) for k in ("subject", "predicate", "object"))
        edge_rows.append({
            "id": sid,
            "subject": s["id"] if s else None,
            "predicate": p["id"] if p else None,
            "object": o["id"] if o else None,
            "created_at": st.get("created_at"),
            "created_by": st.get("created_by"),
        })

    classes = {}
    for n in nodes.values():
        for cls in n.get("classes", []):
            classes[cls] = classes.get(cls, 0) + 1

    graph = {
        "schema": "dio-orkg-subgraph-inventory/0.2.0",
        "source": "https://orkg.org/",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "seed_ids": sorted(seed_ids),
        "default_seed_ids": sorted(SEEDS),
        "additional_seed_ids": sorted(additional_seed_ids),
        "traversal": {
            "directions": ["subject", "object"],
            "page_size": PAGE_SIZE,
            "structural_expansion_predicates": sorted(STRUCTURAL_EXPANSION_PREDICATES),
            "domain_classes_expanded": sorted(DOMAIN_CLASSES),
            "excluded_fanout_predicates": ["P121000 (Cites)", "P15001 (related to)"],
            "max_nodes": MAX_NODES,
            "max_statements": MAX_STATEMENTS,
            "truncated": truncated,
        },
        "nodes": sorted(nodes.values(), key=lambda x: x["id"]),
        "statements": edge_rows,
        "raw_statements": [statements[k] for k in sorted(statements)],
    }
    summary = {
        "schema": "dio-orkg-subgraph-summary/0.2.0",
        "generated_at": graph["generated_at"],
        "seed_count": len(seed_ids),
        "visited_resource_ids": len(visited),
        "node_count": len(nodes),
        "statement_count": len(statements),
        "class_counts": dict(sorted(classes.items())),
        "truncated": truncated,
        "note": "DIO-focused structural traversal. Citations and broad related-to links are retained as edges but are not recursively expanded.",
    }
    os.makedirs("orkg-graph-audit", exist_ok=True)
    with open("orkg-graph-audit/graph.json", "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    with open("orkg-graph-audit/summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if truncated:
        print("WARNING: traversal reached a safety limit; inventory is incomplete.", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
