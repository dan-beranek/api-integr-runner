#!/usr/bin/env python3
"""Mirror the Reference Vocabulary's explicit Semantic Connectome partonomy into ORKG."""
from __future__ import annotations
import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

CONNECTOME = "R2000486"
HAS_PART = "P17"
IS_PART_OF = "P49028"
DIO_PAPER = "R2000437"
EXPECTED_CITES = 16
EXPECTED_CONTRIBUTIONS = 5

PARTS = {
    "R2000487": {
        "label": "Entity",
        "uri": "https://vocab.danielberanek.cz/dio-odi/#EntityDimension",
    },
    "R2000488": {
        "label": "Representation",
        "uri": "https://vocab.danielberanek.cz/dio-odi/#RepresentationDimension",
    },
    "R2000489": {
        "label": "Interpretation",
        "uri": "https://vocab.danielberanek.cz/dio-odi/#InterpretationDimension",
    },
    "R2000490": {
        "label": "Trust",
        "uri": "https://vocab.danielberanek.cz/dio-odi/#TrustDimension",
    },
    "R2000491": {
        "label": "Relationship",
        "uri": "https://vocab.danielberanek.cz/dio-odi/#RelationshipDimension",
    },
    "R2000492": {
        "label": "Reconstruction",
        "uri": "https://vocab.danielberanek.cz/dio-odi/#ReconstructionDimension",
    },
}
CONNECTOME_URI = "https://vocab.danielberanek.cz/dio-odi/#K6"

def get_resource(token: str, rid: str) -> dict:
    return common.get_json(
        f"{common.ORKG_BASE}/api/resources/{rid}",
        headers=common.api_headers(token),
    )

def main() -> int:
    write_started = False
    try:
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "resources", CONNECTOME, "Semantic Connectome",
            expected_class="C139003",
        )
        connectome = get_resource(token, CONNECTOME)
        if connectome.get("uri") != CONNECTOME_URI:
            raise common.SafeFailure("Semantic Connectome canonical URI did not match the reviewed vocabulary.")

        for rid, spec in PARTS.items():
            common.verify_entity(
                token, "resources", rid, spec["label"],
                expected_class="C139003",
            )
            item = get_resource(token, rid)
            if item.get("uri") != spec["uri"]:
                raise common.SafeFailure(f"Canonical vocabulary URI mismatch for {rid} ({spec['label']}).")

        common.verify_entity(token, "predicates", HAS_PART, "has part")
        common.verify_entity(token, "predicates", IS_PART_OF, "is part of")

        paper_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P121000"
        ))
        paper_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P31"
        ))
        if len(paper_cites_before) != EXPECTED_CITES:
            raise common.SafeFailure("Protected DIO Paper Cites set is not the expected 16.")
        if len(paper_contributions_before) != EXPECTED_CONTRIBUTIONS:
            raise common.SafeFailure("Protected DIO Paper Contribution set is not the expected five.")

        connectome_parts_before = exact_object_ids(get_all_statements(
            token, subject_id=CONNECTOME, predicate_id=HAS_PART
        ))
        inverse_parts_before = {
            rid: exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id=IS_PART_OF
            ))
            for rid in PARTS
        }

        write_started = True
        edges = []
        for rid, spec in PARTS.items():
            edges.append(ensure_edge(
                token,
                CONNECTOME,
                HAS_PART,
                rid,
                f"Semantic Connectome has part: {spec['label']}; mirrored from DIO/ODI Reference Vocabulary dcterms:hasPart",
            ))
            edges.append(ensure_edge(
                token,
                rid,
                IS_PART_OF,
                CONNECTOME,
                f"{spec['label']} is part of Semantic Connectome; mirrored from DIO/ODI Reference Vocabulary dcterms:isPartOf",
            ))

        connectome_parts_after = exact_object_ids(get_all_statements(
            token, subject_id=CONNECTOME, predicate_id=HAS_PART
        ))
        inverse_parts_after = {
            rid: exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id=IS_PART_OF
            ))
            for rid in PARTS
        }

        required_parts = set(PARTS)
        if not required_parts.issubset(connectome_parts_after):
            raise common.SafeFailure("Semantic Connectome has-part relations failed read-back.")
        for rid, spec in PARTS.items():
            if CONNECTOME not in inverse_parts_after[rid]:
                raise common.SafeFailure(f"Inverse is-part-of relation failed read-back for {spec['label']}.")
        if not connectome_parts_before.issubset(connectome_parts_after):
            raise common.SafeFailure("An existing Semantic Connectome has-part relation was lost.")
        for rid, before in inverse_parts_before.items():
            if not before.issubset(inverse_parts_after[rid]):
                raise common.SafeFailure(f"An existing inverse part relation was lost for {rid}.")

        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P121000"
        )) != paper_cites_before:
            raise common.SafeFailure("DIO Paper Cites changed during Semantic Connectome mapping.")
        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P31"
        )) != paper_contributions_before:
            raise common.SafeFailure("DIO Paper Contributions changed during Semantic Connectome mapping.")

        print("ORKG_SEMANTIC_CONNECTOME_PARTS_RESULT: SUCCESS")
        print(json.dumps({
            "source": "dio-odi-reference-model/vocabulary/dio-odi-skos.ttl",
            "source_relations": ["dcterms:hasPart", "dcterms:isPartOf"],
            "orkg_predicates": {
                "has_part": {"id": HAS_PART, "label": "has part"},
                "is_part_of": {"id": IS_PART_OF, "label": "is part of"},
            },
            "connectome": {"id": CONNECTOME, "label": "Semantic Connectome", "uri": CONNECTOME_URI},
            "parts": [{"id": rid, **spec} for rid, spec in PARTS.items()],
            "edges_added_or_reused": edges,
            "connectome_parts_after": sorted(connectome_parts_after),
            "dio_paper_cites_unchanged": len(paper_cites_before),
            "dio_paper_contributions_unchanged": len(paper_contributions_before),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_SEMANTIC_CONNECTOME_PARTS_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_SEMANTIC_CONNECTOME_PARTS_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Materialize the six Semantic Connectome dimensions using the exact hasPart/isPartOf structure from the canonical RDF vocabulary.
