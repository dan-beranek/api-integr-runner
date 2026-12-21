#!/usr/bin/env python3
"""Map the Entity Resolution Crisis contribution to its explicitly discussed concepts."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

TARGET = "R2001068"
TARGET_LABEL = "Entity Resolution Crisis in Heterogeneous AI Environments"
HAS_SUBJECT = "hasSubject"

SUBJECTS = {
    "R2000483": {"label": "Digital Identity Optimization", "class": "C139003"},
    "R2001034": {"label": "Ontology of Digital Identity", "class": "C139003"},
    "R124266": {"label": "Entity Resolution", "class": "Problem"},
    "R2000510": {"label": "Identity Collapse", "class": "C139003"},
    "R2000506": {"label": "Semantic Fragmentation", "class": "C139003"},
    "R2000507": {"label": "Temporal Discontinuity", "class": "C139003"},
    "R2000511": {"label": "Semantic Vulnerability", "class": "C139003"},
    "R729081": {"label": "retrieval-augmented generation", "class": "Method"},
}

def main() -> int:
    write_started = False
    try:
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "resources", TARGET, TARGET_LABEL,
            expected_class="Contribution",
        )
        common.verify_entity(token, "predicates", HAS_SUBJECT, "has subject")

        for rid, spec in SUBJECTS.items():
            common.verify_entity(
                token, "resources", rid, spec["label"],
                expected_class=spec["class"],
            )

        existing_subjects = exact_object_ids(get_all_statements(
            token, subject_id=TARGET, predicate_id=HAS_SUBJECT
        ))
        if existing_subjects:
            raise common.SafeFailure(
                "The target contribution already has hasSubject edges; "
                "unexpected state requires manual review."
            )

        # Protect the contribution's textual provenance, research problem,
        # and existing DIO relation; only append subject classifications.
        protected_predicates = ["P14", "P32", "P15001"]
        protected = {
            pid: {
                row.get("id")
                for row in get_all_statements(
                    token, subject_id=TARGET, predicate_id=pid
                )
            }
            for pid in protected_predicates
        }

        write_started = True
        edges = []
        for rid, spec in SUBJECTS.items():
            edges.append(ensure_edge(
                token,
                TARGET,
                HAS_SUBJECT,
                rid,
                f"Subject classification supported by the Entity Resolution Crisis contribution: {spec['label']}",
            ))

        subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=TARGET, predicate_id=HAS_SUBJECT
        ))
        expected = set(SUBJECTS)
        if subjects_after != expected:
            raise common.SafeFailure(
                f"Subject mapping failed exact read-back: {sorted(subjects_after)}"
            )

        for pid in protected_predicates:
            after = {
                row.get("id")
                for row in get_all_statements(
                    token, subject_id=TARGET, predicate_id=pid
                )
            }
            if not protected[pid].issubset(after):
                raise common.SafeFailure(
                    f"Protected pre-existing {pid} statements changed or disappeared."
                )

        print("ORKG_ENTITY_RESOLUTION_CRISIS_SUBJECTS_RESULT: SUCCESS")
        print(json.dumps({
            "target": {"id": TARGET, "label": TARGET_LABEL},
            "edges_added_or_reused": edges,
            "subjects_after": sorted(subjects_after),
            "protected_existing_statement_counts": {
                pid: len(ids) for pid, ids in protected.items()
            },
            "protected_existing_statements_preserved": True,
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_ENTITY_RESOLUTION_CRISIS_SUBJECTS_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_ENTITY_RESOLUTION_CRISIS_SUBJECTS_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add evidence-scoped DIO/ODI, entity-resolution, failure-mode and RAG subjects to the Entity Resolution Crisis contribution.
