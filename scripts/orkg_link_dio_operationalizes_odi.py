#!/usr/bin/env python3
"""Create a precise DIO → ODI operationalization relation in ORKG."""
from __future__ import annotations
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

DIO = "R2000483"
ODI = "R2001034"
DIO_PAPER = "R2000437"
CITES = "P121000"
CONTRIBUTION = "P31"
DEFINITION = "P24009"
PREDICATE_LABEL = "operationalizes"
PREDICATE_DESCRIPTION = (
    "Relates an applied discipline or methodology (the subject) to a theoretical "
    "ontology or conceptual model (the object) whose concepts and structure it "
    "puts into practice. The relation is directional: the subject operationalizes "
    "the object."
)
EXPECTED_DIO_DEFINITION = (
    "An applied discipline concerned with the intentional and systematic optimization "
    "of conditions under which an entity's digital identity is reconstructed by "
    "relevant human or machine observers."
)
EXPECTED_ODI_DEFINITION = (
    "The theoretical meta-layer concerned with digital identity itself and the "
    "conditions of its existence, without requiring immediate practical optimization."
)
EXPECTED_PAPER_CITES = 16
EXPECTED_PAPER_CONTRIBUTIONS = 5

def exact_predicate_matches(token: str) -> list[dict]:
    params = urlencode({"q": PREDICATE_LABEL, "exact": "true", "page": 0, "size": 100})
    payload = common.get_json(
        f"{common.ORKG_BASE}/api/predicates?{params}",
        headers=common.api_headers(token),
    )
    return [
        item for item in common.page_content(payload, "ORKG predicate lookup")
        if item.get("label") == PREDICATE_LABEL
    ]

def definition_for(token: str, resource_id: str) -> set[str]:
    rows = get_all_statements(token, subject_id=resource_id, predicate_id=DEFINITION)
    return {
        (row.get("object") or {}).get("label")
        for row in rows
        if isinstance((row.get("object") or {}).get("label"), str)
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

        common.verify_entity(token, "resources", DIO, "Digital Identity Optimization", expected_class="C139003")
        common.verify_entity(token, "resources", ODI, "Ontology of Digital Identity", expected_class="C139003")
        common.verify_entity(
            token, "predicates", DEFINITION, "Has definition"
        )

        dio_definitions = definition_for(token, DIO)
        odi_definitions = definition_for(token, ODI)
        if EXPECTED_DIO_DEFINITION not in dio_definitions:
            raise common.SafeFailure("The canonical DIO definition did not match the reviewed wording.")
        if EXPECTED_ODI_DEFINITION not in odi_definitions:
            raise common.SafeFailure("The canonical ODI definition did not match the reviewed wording.")

        paper_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=CITES
        ))
        paper_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=CONTRIBUTION
        ))
        if len(paper_cites_before) != EXPECTED_PAPER_CITES:
            raise common.SafeFailure("Protected DIO Paper Cites set is not the expected 16.")
        if len(paper_contributions_before) != EXPECTED_PAPER_CONTRIBUTIONS:
            raise common.SafeFailure("Protected DIO Paper Contribution set is not the expected five.")

        matches = exact_predicate_matches(token)
        if len(matches) > 1:
            raise common.SafeFailure("Multiple exact ORKG predicates labelled 'operationalizes' exist.")
        if matches:
            predicate = matches[0]
            predicate_id = predicate.get("id")
            if predicate.get("description") != PREDICATE_DESCRIPTION:
                raise common.SafeFailure(
                    "An exact 'operationalizes' predicate already exists with a different description; "
                    "manual semantic reconciliation is required."
                )
            predicate_created = False
        else:
            write_started = True
            predicate_id = common.post_entity(
                token,
                "predicates",
                {"label": PREDICATE_LABEL, "description": PREDICATE_DESCRIPTION},
                "P",
                "Create the DIO/ODI operationalizes predicate",
            )
            predicate_created = True

        if not isinstance(predicate_id, str) or not predicate_id.startswith("P"):
            raise common.SafeFailure("The operationalizes predicate ID could not be verified.")
        predicate_record = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/{predicate_id}",
            headers=common.api_headers(token),
        )
        if (
            predicate_record.get("id") != predicate_id
            or predicate_record.get("label") != PREDICATE_LABEL
            or predicate_record.get("description") != PREDICATE_DESCRIPTION
        ):
            raise common.SafeFailure("The operationalizes predicate failed read-back verification.")

        write_started = True
        edge = ensure_edge(
            token,
            DIO,
            predicate_id,
            ODI,
            "DIO operationalizes the ODI theoretical meta-layer",
        )
        final_edges = [
            row for row in get_all_statements(
                token, subject_id=DIO, predicate_id=predicate_id
            )
            if (row.get("object") or {}).get("id") == ODI
        ]
        if len(final_edges) != 1:
            raise common.SafeFailure("The DIO-to-ODI operationalizes relation did not verify uniquely.")

        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=CITES
        )) != paper_cites_before:
            raise common.SafeFailure("DIO Paper Cites changed during DIO/ODI relation creation.")
        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=CONTRIBUTION
        )) != paper_contributions_before:
            raise common.SafeFailure("DIO Paper Contributions changed during DIO/ODI relation creation.")

        print("ORKG_DIO_ODI_OPERATIONALIZES_RESULT: SUCCESS")
        print(json.dumps({
            "predicate": {
                "id": predicate_id,
                "label": PREDICATE_LABEL,
                "description": PREDICATE_DESCRIPTION,
                "created": predicate_created,
            },
            "edge": edge,
            "canonical_definitions_verified": True,
            "existing_related_to_edge_preserved": True,
            "dio_paper_cites_unchanged": len(paper_cites_before),
            "dio_paper_contributions_unchanged": len(paper_contributions_before),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_DIO_ODI_OPERATIONALIZES_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact predicate and statement state before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_DIO_ODI_OPERATIONALIZES_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact predicate and statement state before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Create the defined asymmetric relation from the applied DIO discipline to the ODI theoretical meta-layer.
