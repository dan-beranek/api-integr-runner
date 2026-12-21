#!/usr/bin/env python3
"""Enrich the Entity Resolution Crisis paper with its current DIO/ODI topic structure."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

TARGET = "R2000463"
TARGET_LABEL = "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions"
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
            expected_class="Paper",
        )
        common.verify_entity(token, "predicates", HAS_SUBJECT, "has subject")

        for rid, spec in SUBJECTS.items():
            common.verify_entity(
                token, "resources", rid, spec["label"],
                expected_class=spec["class"],
            )

        before_statements = get_all_statements(token, subject_id=TARGET)
        before_ids = {
            row.get("id") for row in before_statements if row.get("id")
        }
        subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=TARGET, predicate_id=HAS_SUBJECT
        ))
        cites_before = exact_object_ids(get_all_statements(
            token, subject_id=TARGET, predicate_id="P121000"
        ))
        contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=TARGET, predicate_id="P31"
        ))

        write_started = True
        edges = []
        for rid, spec in SUBJECTS.items():
            edges.append(ensure_edge(
                token,
                TARGET,
                HAS_SUBJECT,
                rid,
                f"Current topical classification for the Entity Resolution Crisis paper: {spec['label']}",
            ))

        subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=TARGET, predicate_id=HAS_SUBJECT
        ))
        if not set(SUBJECTS).issubset(subjects_after):
            raise common.SafeFailure("The Entity Resolution Crisis paper subject set failed read-back.")

        after_statements = get_all_statements(token, subject_id=TARGET)
        after_ids = {row.get("id") for row in after_statements if row.get("id")}
        if not before_ids.issubset(after_ids):
            raise common.SafeFailure("A pre-existing Entity Resolution Crisis paper statement was lost.")

        cites_after = exact_object_ids(get_all_statements(
            token, subject_id=TARGET, predicate_id="P121000"
        ))
        contributions_after = exact_object_ids(get_all_statements(
            token, subject_id=TARGET, predicate_id="P31"
        ))
        if cites_after != cites_before:
            raise common.SafeFailure("The Entity Resolution Crisis paper's citation set changed.")
        if contributions_after != contributions_before:
            raise common.SafeFailure("The Entity Resolution Crisis paper's contribution set changed.")

        print("ORKG_ENTITY_RESOLUTION_CRISIS_PAPER_SUBJECTS_RESULT: SUCCESS")
        print(json.dumps({
            "target": {"id": TARGET, "label": TARGET_LABEL},
            "subjects_before": sorted(subjects_before),
            "subjects_after": sorted(subjects_after),
            "edges_added_or_reused": edges,
            "historical_entity_resolution_anomaly_preserved": "R2000525" in subjects_after,
            "pre_existing_statements_preserved": len(before_ids),
            "cites_unchanged": len(cites_after),
            "contributions_unchanged": len(contributions_after),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_ENTITY_RESOLUTION_CRISIS_PAPER_SUBJECTS_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_ENTITY_RESOLUTION_CRISIS_PAPER_SUBJECTS_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add current DIO/ODI and reconstruction failure-mode subjects to the Entity Resolution Crisis paper while preserving its historical term and all existing graph statements.
