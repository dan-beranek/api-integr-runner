#!/usr/bin/env python3
"""Add the Semantic Web research-field classification to the DIO conceptual paper."""
from __future__ import annotations
import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

PAPER = "R2000437"
INFORMATION_SCIENCE = "R278"
SEMANTIC_WEB = "R141823"
RESEARCH_FIELD = "P30"
EXPECTED_CITES = 16
EXPECTED_CONTRIBUTIONS = 5

def main() -> int:
    write_started = False
    try:
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "resources", PAPER,
            "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search",
            expected_class="Paper",
        )
        common.verify_entity(token, "resources", INFORMATION_SCIENCE, "Information Science")
        common.verify_entity(token, "resources", SEMANTIC_WEB, "Semantic Web", expected_class="ResearchField")
        common.verify_entity(token, "predicates", RESEARCH_FIELD, "research field")

        cites_before = exact_object_ids(get_all_statements(token, subject_id=PAPER, predicate_id="P121000"))
        contributions_before = exact_object_ids(get_all_statements(token, subject_id=PAPER, predicate_id="P31"))
        fields_before = exact_object_ids(get_all_statements(token, subject_id=PAPER, predicate_id=RESEARCH_FIELD))
        if len(cites_before) != EXPECTED_CITES:
            raise common.SafeFailure("Protected DIO Paper Cites set is not the expected 16.")
        if len(contributions_before) != EXPECTED_CONTRIBUTIONS:
            raise common.SafeFailure("Protected DIO Paper Contribution set is not the expected five.")
        if INFORMATION_SCIENCE not in fields_before:
            raise common.SafeFailure("Existing Information Science research-field relation is missing.")
        if fields_before - {INFORMATION_SCIENCE, SEMANTIC_WEB}:
            raise common.SafeFailure("Unexpected research-field relations require manual review.")

        write_started = True
        edge = ensure_edge(
            token, PAPER, RESEARCH_FIELD, SEMANTIC_WEB,
            "Classify the DIO conceptual paper in the Semantic Web research field, alongside Information Science; supported by its explicit treatment of knowledge graphs, semantic representation and the DIO/ODI ontology.",
        )

        fields_after = exact_object_ids(get_all_statements(token, subject_id=PAPER, predicate_id=RESEARCH_FIELD))
        cites_after = exact_object_ids(get_all_statements(token, subject_id=PAPER, predicate_id="P121000"))
        contributions_after = exact_object_ids(get_all_statements(token, subject_id=PAPER, predicate_id="P31"))

        if not {INFORMATION_SCIENCE, SEMANTIC_WEB}.issubset(fields_after):
            raise common.SafeFailure("Semantic Web research field did not verify on read-back.")
        if cites_after != cites_before:
            raise common.SafeFailure("DIO Paper Cites changed during research-field enrichment.")
        if contributions_after != contributions_before:
            raise common.SafeFailure("DIO Paper Contributions changed during research-field enrichment.")

        print("ORKG_DIO_RESEARCH_FIELD_ENRICHMENT_RESULT: SUCCESS")
        print(json.dumps({
            "edge": edge,
            "research_fields_before": sorted(fields_before),
            "research_fields_after": sorted(fields_after),
            "paper_cites_unchanged": len(cites_after),
            "paper_contributions_unchanged": len(contributions_after),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_DIO_RESEARCH_FIELD_ENRICHMENT_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_DIO_RESEARCH_FIELD_ENRICHMENT_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add an evidence-grounded Semantic Web research-field edge to the DIO conceptual paper.
