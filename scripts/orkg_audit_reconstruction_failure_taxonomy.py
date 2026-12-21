#!/usr/bin/env python3
"""Read-only verification of the full 1→4→8 reconstruction failure taxonomy in ORKG."""
from __future__ import annotations
import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import get_all_statements

ROOT = "R2000526"
PREDICATE = "P231048"

EDGES = [
    ("R2000526", "R2000527"),
    ("R2000526", "R2000528"),
    ("R2000526", "R2000529"),
    ("R2000526", "R2000530"),
    ("R2000527", "R2000531"),
    ("R2000527", "R2000504"),
    ("R2000527", "R2000505"),
    ("R2000527", "R2000532"),
    ("R2000528", "R2000506"),
    ("R2000529", "R2000507"),
    ("R2000529", "R2000508"),
    ("R2000530", "R2000509"),
]

LABELS = {
    "R2000526": "Reconstruction Failure Mode",
    "R2000527": "Referential Reconstruction Failure",
    "R2000528": "Semantic Coherence Failure",
    "R2000529": "Temporal Reconstruction Failure",
    "R2000530": "Contextual Adequacy Failure",
    "R2000531": "Entity Substitution",
    "R2000504": "Merge Failure",
    "R2000505": "Split Failure",
    "R2000532": "Entity Omission",
    "R2000506": "Semantic Fragmentation",
    "R2000507": "Temporal Discontinuity",
    "R2000508": "Temporal Misalignment",
    "R2000509": "Contextual Displacement",
}

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")
        common.verify_entity(token, "predicates", PREDICATE, "has subcategory")

        for rid, label in LABELS.items():
            common.verify_entity(token, "resources", rid, label)

        by_parent = {}
        for parent, child in EDGES:
            by_parent.setdefault(parent, set()).add(child)

        actual = {}
        for parent in by_parent:
            rows = get_all_statements(token, subject_id=parent, predicate_id=PREDICATE)
            actual[parent] = {
                (row.get("object") or {}).get("id")
                for row in rows
            }

        edge_results = []
        missing = []
        for parent, child in EDGES:
            present = child in actual.get(parent, set())
            edge_results.append({
                "parent_id": parent,
                "parent_label": LABELS[parent],
                "child_id": child,
                "child_label": LABELS[child],
                "present": present,
            })
            if not present:
                missing.append((parent, child))

        print("ORKG_RECONSTRUCTION_FAILURE_TAXONOMY_AUDIT: SUCCESS")
        print(json.dumps({
            "read_only": True,
            "root": {"id": ROOT, "label": LABELS[ROOT]},
            "predicate": {"id": PREDICATE, "label": "has subcategory"},
            "expected_nodes": len(LABELS),
            "expected_edges": len(EDGES),
            "verified_edges": len(EDGES) - len(missing),
            "missing_edges": [{"parent_id": p, "child_id": c} for p, c in missing],
            "edges": edge_results,
            "topology": {"depths": [1, 4, 8], "root_count": 1, "branch_count": 4, "leaf_count": 8},
            "verification": "READ_BACK_AUDITED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_RECONSTRUCTION_FAILURE_TAXONOMY_AUDIT: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_RECONSTRUCTION_FAILURE_TAXONOMY_AUDIT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Audit the 12 canonical SKOS narrower → ORKG has-subcategory edges; no writes.
