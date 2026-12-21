#!/usr/bin/env python3
"""Connect DIO's recommended media-theory readings to the explicit theory concepts."""
from __future__ import annotations
import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

DIO_PAPER = "R2000437"
HAS_SUBJECT = "hasSubject"
CITES = "P121000"
CONTRIBUTION = "P31"
RECOMMENDED = "P234000"

CULTURAL_HEGEMONY = "R2005095"
DISCOURSE = "R2005096"

SOURCES = {
    "R2005015": {
        "label": "Laclau & Mouffe (1985) — Hegemony and Socialist Strategy: Towards a Radical Democratic Politics",
        "subjects": {CULTURAL_HEGEMONY, DISCOURSE},
    },
    "R2005016": {
        "label": "Hall (1973) — Encoding and Decoding in the Television Discourse",
        "subjects": {DISCOURSE},
    },
    "R2005086": {
        "label": "Laclau & Mouffe (2001) — Hegemony and Socialist Strategy: Towards a Radical Democratic Politics (2nd ed.)",
        "subjects": {DISCOURSE},
    },
}

SUBJECT_LABELS = {
    CULTURAL_HEGEMONY: "Cultural Hegemony",
    DISCOURSE: "Discourse",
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
            token, "resources", DIO_PAPER,
            "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search",
            expected_class="Paper",
        )
        common.verify_entity(token, "predicates", HAS_SUBJECT, "has subject")
        common.verify_entity(token, "predicates", RECOMMENDED, "recommended further reading")

        for rid, label in SUBJECT_LABELS.items():
            common.verify_entity(token, "resources", rid, label, expected_class="C139003")

        recommended_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=RECOMMENDED
        ))
        cites_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=CITES
        ))
        contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=CONTRIBUTION
        ))
        if len(recommended_before) != 8:
            raise common.SafeFailure("DIO Paper recommended-reading count is not the expected protected value of eight.")
        if len(cites_before) != 16:
            raise common.SafeFailure("Protected DIO Paper Cites set is not the expected 16.")
        if len(contributions_before) != 5:
            raise common.SafeFailure("Protected DIO Paper Contribution set is not the expected five.")

        for rid, spec in SOURCES.items():
            common.verify_entity(token, "resources", rid, spec["label"])
            if rid == "R2005015" or rid == "R2005016":
                if rid not in recommended_before:
                    raise common.SafeFailure(f"Expected DIO recommended reading {rid} is not linked.")
            else:
                thesis_cites = exact_object_ids(get_all_statements(
                    token, subject_id="R2005069", predicate_id=CITES
                ))
                if rid not in thesis_cites:
                    raise common.SafeFailure(f"Expected thesis citation {rid} is not linked.")

        source_subjects_before = {
            rid: exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id=HAS_SUBJECT
            ))
            for rid in SOURCES
        }

        write_started = True
        edges = []
        for source_id, spec in SOURCES.items():
            for concept_id in sorted(spec["subjects"]):
                edges.append(ensure_edge(
                    token, source_id, HAS_SUBJECT, concept_id,
                    f"Media-theory source subject classification: {source_id} → {SUBJECT_LABELS[concept_id]}",
                ))

        source_subjects_after = {}
        for source_id, spec in SOURCES.items():
            actual = exact_object_ids(get_all_statements(
                token, subject_id=source_id, predicate_id=HAS_SUBJECT
            ))
            if not spec["subjects"].issubset(actual):
                raise common.SafeFailure(f"Source subject mapping failed read-back for {source_id}.")
            if not source_subjects_before[source_id].issubset(actual):
                raise common.SafeFailure(f"An existing subject classification was lost for {source_id}.")
            source_subjects_after[source_id] = sorted(actual)

        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=RECOMMENDED
        )) != recommended_before:
            raise common.SafeFailure("DIO Paper recommended-reading relations changed.")
        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=CITES
        )) != cites_before:
            raise common.SafeFailure("DIO Paper Cites changed.")
        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id=CONTRIBUTION
        )) != contributions_before:
            raise common.SafeFailure("DIO Paper Contributions changed.")

        print("ORKG_DIO_MEDIA_THEORY_RECOMMENDATIONS_RESULT: SUCCESS")
        print(json.dumps({
            "edges_added_or_reused": edges,
            "source_subjects_after": source_subjects_after,
            "dio_recommended_reading_count_unchanged": len(recommended_before),
            "dio_cites_unchanged": len(cites_before),
            "dio_contributions_unchanged": len(contributions_before),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_DIO_MEDIA_THEORY_RECOMMENDATIONS_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_DIO_MEDIA_THEORY_RECOMMENDATIONS_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact triples before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add evidence-scoped subject edges to DIO recommended further readings and Hall/Laclau cited works; preserve all DIO Paper Cites, Contributions and recommendations.
