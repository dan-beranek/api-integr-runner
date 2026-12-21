#!/usr/bin/env python3
"""Add evidence-scoped DIO/ODI subjects to the measurement methodology and Agentic ER mapping."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

HAS_SUBJECT = "hasSubject"

TARGETS = {
    "dio_measurement_methodology": {
        "id": "R2003153",
        "label": "From Metric Values to Configurations: A Multi-Metric Methodology for Observing Digital Identity Representations within Digital Identity Optimization (DIO)",
        "class": "Paper",
        "subjects": {
            "R2000483": "Digital Identity Optimization",
            "R2000487": "Entity",
            "R2000488": "Representation",
            "R2000493": "Referential Continuity",
            "R2000494": "Distributed Digital Representational State",
            "R124266": "Entity Resolution",
        },
        "cites_expected": 9,
        "contributions_expected": 1,
    },
    "agentic_er_mapping": {
        "id": "R2001010",
        "label": "DIO/ODI-Informed Agentic Entity Resolution: Commit-Boundary Architecture Mapping",
        "class": "CreativeWork",
        "subjects": {
            "R2000483": "Digital Identity Optimization",
            "R2001034": "Ontology of Digital Identity",
            "R2000484": "Minimum Viable Digital Identity Optimization",
            "R124266": "Entity Resolution",
            "R2000526": "Reconstruction Failure Mode",
            "R2000501": "Identity-Preserving Constraints",
        },
        "cites_expected": None,
        "contributions_expected": None,
    },
}

SUBJECT_CLASSES = {
    "R2000483": "C139003",
    "R2000487": "C139003",
    "R2000488": "C139003",
    "R2000493": "C139003",
    "R2000494": "C139003",
    "R124266": "Problem",
    "R2001034": "C139003",
    "R2000484": "C139003",
    "R2000526": "C139003",
    "R2000501": "C139003",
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

        common.verify_entity(token, "predicates", HAS_SUBJECT, "has subject")

        for rid, class_id in SUBJECT_CLASSES.items():
            label = next(
                target["subjects"][rid]
                for target in TARGETS.values()
                if rid in target["subjects"]
            )
            common.verify_entity(
                token, "resources", rid, label, expected_class=class_id
            )

        before = {}
        for key, target in TARGETS.items():
            common.verify_entity(
                token,
                "resources",
                target["id"],
                target["label"],
                expected_class=target["class"],
            )
            existing_subjects = exact_object_ids(get_all_statements(
                token, subject_id=target["id"], predicate_id=HAS_SUBJECT
            ))
            if existing_subjects:
                raise common.SafeFailure(
                    f"{key} already has hasSubject edges {sorted(existing_subjects)}; "
                    "unexpected pre-existing state requires manual review."
                )

            cites = exact_object_ids(get_all_statements(
                token, subject_id=target["id"], predicate_id="P121000"
            ))
            contributions = exact_object_ids(get_all_statements(
                token, subject_id=target["id"], predicate_id="P31"
            ))
            if target["cites_expected"] is not None and len(cites) != target["cites_expected"]:
                raise common.SafeFailure(f"{key} Cites count is not the expected protected value.")
            if target["contributions_expected"] is not None and len(contributions) != target["contributions_expected"]:
                raise common.SafeFailure(f"{key} Contribution count is not the expected protected value.")

            before[key] = {
                "subjects": existing_subjects,
                "cites": cites,
                "contributions": contributions,
            }

        write_started = True
        edges = []
        expected_after = {}
        for key, target in TARGETS.items():
            expected_after[target["id"]] = set(target["subjects"])
            for subject_id, label in target["subjects"].items():
                edges.append(ensure_edge(
                    token,
                    target["id"],
                    HAS_SUBJECT,
                    subject_id,
                    f"Evidence-scoped subject mapping for {target['label']}: {label}",
                ))

        verification = {}
        for key, target in TARGETS.items():
            rid = target["id"]
            subjects_after = exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id=HAS_SUBJECT
            ))
            if subjects_after != expected_after[rid]:
                raise common.SafeFailure(
                    f"{key} subject mapping failed exact read-back: {sorted(subjects_after)}"
                )

            cites_after = exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id="P121000"
            ))
            contributions_after = exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id="P31"
            ))
            if cites_after != before[key]["cites"]:
                raise common.SafeFailure(f"{key} Cites changed during subject mapping.")
            if contributions_after != before[key]["contributions"]:
                raise common.SafeFailure(f"{key} Contributions changed during subject mapping.")

            verification[key] = {
                "resource_id": rid,
                "subjects": sorted(subjects_after),
                "cites_unchanged": len(cites_after),
                "contributions_unchanged": len(contributions_after),
                "verification": "READ_BACK_VERIFIED",
            }

        print("ORKG_DIO_DOWNSTREAM_SUBJECT_MAPPING_RESULT: SUCCESS")
        print(json.dumps({
            "predicate": {"id": HAS_SUBJECT, "label": "has subject"},
            "edges_added_or_reused": edges,
            "targets": verification,
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_DIO_DOWNSTREAM_SUBJECT_MAPPING_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_DIO_DOWNSTREAM_SUBJECT_MAPPING_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add narrowly scoped hasSubject links to DIO-MF and Agentic ER mapping, preserving all Cites and Contributions.
