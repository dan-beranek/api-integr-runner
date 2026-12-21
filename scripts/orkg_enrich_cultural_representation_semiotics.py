#!/usr/bin/env python3
"""Add a distinct cultural-representation and semiotics branch without conflating DIO Representation."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    ensure_description,
    ensure_edge,
    exact_object_ids,
    get_all_statements,
)

THESIS = "R2005069"
THESIS_LABEL = "Beránek (2011) — Reartikulace konceptů ideologie a hegemonie v rámci mediálních studií"
CONTRIBUTION = "R2005070"
CONTRIBUTION_LABEL = "Rearticulation of ideology and hegemony in media studies (Beránek, 2011)"
DIO_PAPER = "R2000437"

HAS_SUBJECT = "hasSubject"
INFLUENCED_BY = "P174296"
DESCRIPTION = "P14"
CONCEPT_CLASS = "C139003"

EXPECTED_THESIS_CITES = 19
EXPECTED_DIO_CITES = 16
EXPECTED_DIO_CONTRIBUTIONS = 5

CONCEPTS = {
    "cultural_representation": {
        "label": "Cultural Representation",
        "uri": "https://www.wikidata.org/entity/Q20742825",
        "description": (
            "The ways cultural identities, practices, and meanings are portrayed "
            "or expressed in media, language, and other forms of social communication. "
            "Wikidata Q20742825; OpenAlex topic description."
        ),
    },
    "semiotics": {
        "label": "Semiotics",
        "uri": "https://www.wikidata.org/entity/Q60195",
        "description": (
            "The study of signs and symbols and sign processes, where signs and symbols "
            "may include non-linguistic ones. Wikidata Q60195."
        ),
    },
}

# All sources below are already present in either the thesis's current 19
# formal Cites records or the DIO paper's own recommended-further-reading set.
THESIS_SOURCES = {
    "R2005091": "Hall (1997a) — Introduction",
    "R2005092": "Hall (1997b) — The Work of Representation",
    "R2005093": "Hall (1997c) — The Spectacle of the Other",
    "R2005084": "Hall (2005) — Kódování/dekódování",
    "R2005075": "Barthes (1997) — Základy sémiologie (in Kritika a pravda)",
    "R2005076": "Barthes (2004) — Mytologie",
}
DIO_RECOMMENDED_SOURCES = {
    "R2005016": "Hall (1973) — Encoding and Decoding in the Television Discourse",
    "R2005015": "Laclau & Mouffe (1985) — Hegemony and Socialist Strategy: Towards a Radical Democratic Politics",
}

SOURCE_SUBJECTS = {
    "R2005091": {"cultural_representation"},
    "R2005092": {"cultural_representation", "semiotics"},
    "R2005093": {"cultural_representation"},
    "R2005084": {"cultural_representation"},
    "R2005075": {"semiotics"},
    "R2005076": {"semiotics"},
    "R2005016": {"cultural_representation", "semiotics"},
    "R2005015": set(),  # Its existing Cultural Hegemony and Discourse mappings are retained.
}

def ensure_external_concept(token: str, spec: dict) -> tuple[str, bool]:
    matches = common.find_resources_by_uri(token, spec["uri"])
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple ORKG resources use canonical URI {spec['uri']}.")
    if matches:
        item = matches[0]
        if item.get("label") != spec["label"]:
            raise common.SafeFailure(
                f"Canonical URI {spec['uri']} has conflicting ORKG label {item.get('label')!r}."
            )
        if CONCEPT_CLASS not in (item.get("classes") or []):
            raise common.SafeFailure(
                f"Existing resource {item.get('id')} for {spec['label']} is not typed as concept."
            )
        return item["id"], False

    rid = common.post_entity(
        token,
        "resources",
        common.resource_payload(spec["label"], CONCEPT_CLASS, spec["uri"]),
        "R",
        f"Create source-identified concept {spec['label']}",
    )
    item = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{rid}",
        headers=common.api_headers(token),
    )
    if (
        item.get("id") != rid
        or item.get("label") != spec["label"]
        or item.get("uri") != spec["uri"]
        or CONCEPT_CLASS not in (item.get("classes") or [])
    ):
        raise common.SafeFailure(f"New {spec['label']} concept failed identity read-back.")
    return rid, True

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

        common.verify_entity(token, "classes", CONCEPT_CLASS, "concept")
        common.verify_entity(token, "predicates", HAS_SUBJECT, "has subject")
        common.verify_entity(token, "predicates", INFLUENCED_BY, "influenced by")
        common.verify_entity(token, "predicates", DESCRIPTION, "description")

        common.verify_entity(token, "resources", THESIS, THESIS_LABEL, expected_class="C42000")
        common.verify_entity(token, "resources", CONTRIBUTION, CONTRIBUTION_LABEL, expected_class="Contribution")
        common.verify_entity(
            token, "resources", DIO_PAPER,
            "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search",
            expected_class="Paper",
        )

        thesis_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id="P121000"
        ))
        thesis_parts_before = exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id="P31"
        ))
        precursors_before = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id="P234001"
        ))
        dio_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P121000"
        ))
        dio_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P31"
        ))

        if len(thesis_cites_before) != EXPECTED_THESIS_CITES:
            raise common.SafeFailure("Thesis Cites count is not the verified current value of 19.")
        if CONTRIBUTION not in thesis_parts_before:
            raise common.SafeFailure("Thesis-to-contribution P31 edge is missing.")
        if not precursors_before:
            raise common.SafeFailure("The contribution's conceptual-precursor lineage is missing.")
        if len(dio_cites_before) != EXPECTED_DIO_CITES:
            raise common.SafeFailure("Protected DIO Paper Cites set is not the expected 16.")
        if len(dio_contributions_before) != EXPECTED_DIO_CONTRIBUTIONS:
            raise common.SafeFailure("Protected DIO Paper Contribution set is not the expected five.")

        for rid, label in THESIS_SOURCES.items():
            common.verify_entity(token, "resources", rid, label)
            if rid not in thesis_cites_before:
                raise common.SafeFailure(f"Thesis source {rid} is not in the protected Cites set.")
        for rid, label in DIO_RECOMMENDED_SOURCES.items():
            common.verify_entity(token, "resources", rid, label)
            if rid not in exact_object_ids(get_all_statements(
                token, subject_id=DIO_PAPER, predicate_id="P234000"
            )):
                raise common.SafeFailure(f"DIO recommended-reading source {rid} is not linked as recommended further reading.")

        thesis_subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id=HAS_SUBJECT
        ))
        contribution_subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id=HAS_SUBJECT
        ))

        # Protect the distinction between the media-studies concept of cultural
        # representation and DIO's own canonical Representation dimension.
        dio_representation = common.verify_entity(
            token, "resources", "R2000488", "Representation", expected_class="C139003"
        )
        if dio_representation.get("uri") != "https://vocab.danielberanek.cz/dio-odi/#RepresentationDimension":
            raise common.SafeFailure("Canonical DIO Representation identity has changed unexpectedly.")

        write_started = True
        concept_ids = {}
        created = {}
        for key, spec in CONCEPTS.items():
            rid, was_created = ensure_external_concept(token, spec)
            concept_ids[key] = rid
            created[key] = was_created
            ensure_description(token, rid, spec["description"])

        edges = []
        # The thesis publication and its distinct intellectual contribution
        # both carry these subjects. They remain linked to the older DIO layer
        # only by the separately qualified conceptual-precursor relation.
        for target in (THESIS, CONTRIBUTION):
            for key, rid in concept_ids.items():
                edges.append(ensure_edge(
                    token, target, HAS_SUBJECT, rid,
                    f"Media-studies subject classification: {target} → {CONCEPTS[key]['label']}",
                ))

        for source_id, keys in SOURCE_SUBJECTS.items():
            for key in keys:
                edges.append(ensure_edge(
                    token, source_id, HAS_SUBJECT, concept_ids[key],
                    f"Source-scoped subject mapping for {THESIS_SOURCES.get(source_id, DIO_RECOMMENDED_SOURCES.get(source_id))}: {CONCEPTS[key]['label']}",
                ))

        # The contribution explicitly draws on the Hall chapters as part of its
        # media-theory lineage; existing P174296 edges are checked, not replaced.
        hall_chapters = {"R2005091", "R2005092", "R2005093"}
        influences_before = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id=INFLUENCED_BY
        ))
        for source_id in hall_chapters:
            edges.append(ensure_edge(
                token, CONTRIBUTION, INFLUENCED_BY, source_id,
                f"Contribution-level provenance to Hall chapter {source_id}",
            ))

        # Read-back identities, definitions and all subject edges.
        verified_concepts = {}
        for key, spec in CONCEPTS.items():
            rid = concept_ids[key]
            item = common.get_json(
                f"{common.ORKG_BASE}/api/resources/{rid}",
                headers=common.api_headers(token),
            )
            if (
                item.get("id") != rid
                or item.get("label") != spec["label"]
                or item.get("uri") != spec["uri"]
                or CONCEPT_CLASS not in (item.get("classes") or [])
            ):
                raise common.SafeFailure(f"Concept identity read-back failed for {key}.")
            desc_ids = exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id=DESCRIPTION
            ))
            if not desc_ids:
                raise common.SafeFailure(f"Concept description failed read-back for {key}.")
            verified_concepts[key] = {
                "id": rid, "label": spec["label"], "uri": spec["uri"], "created": created[key]
            }

        thesis_subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id=HAS_SUBJECT
        ))
        contribution_subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id=HAS_SUBJECT
        ))
        if not set(concept_ids.values()).issubset(thesis_subjects_after):
            raise common.SafeFailure("Thesis subject edges failed read-back.")
        if not set(concept_ids.values()).issubset(contribution_subjects_after):
            raise common.SafeFailure("Contribution subject edges failed read-back.")

        for source_id, keys in SOURCE_SUBJECTS.items():
            actual = exact_object_ids(get_all_statements(
                token, subject_id=source_id, predicate_id=HAS_SUBJECT
            ))
            required = {concept_ids[key] for key in keys}
            if not required.issubset(actual):
                raise common.SafeFailure(f"Source subject mapping failed read-back for {source_id}.")

        influence_after = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id=INFLUENCED_BY
        ))
        if not hall_chapters.issubset(influence_after):
            raise common.SafeFailure("Hall chapter influence edges failed read-back.")
        if not influences_before.issubset(influence_after):
            raise common.SafeFailure("An existing influence edge was lost.")

        # Immutable bibliographic and DIO protections.
        if exact_object_ids(get_all_statements(token, subject_id=THESIS, predicate_id="P121000")) != thesis_cites_before:
            raise common.SafeFailure("Thesis Cites changed during cultural representation/semiotics enrichment.")
        if exact_object_ids(get_all_statements(token, subject_id=THESIS, predicate_id="P31")) != thesis_parts_before:
            raise common.SafeFailure("Thesis P31 contributions changed.")
        if exact_object_ids(get_all_statements(token, subject_id=CONTRIBUTION, predicate_id="P234001")) != precursors_before:
            raise common.SafeFailure("DIO/ODI precursor lineage changed.")
        if exact_object_ids(get_all_statements(token, subject_id=DIO_PAPER, predicate_id="P121000")) != dio_cites_before:
            raise common.SafeFailure("DIO Paper Cites changed.")
        if exact_object_ids(get_all_statements(token, subject_id=DIO_PAPER, predicate_id="P31")) != dio_contributions_before:
            raise common.SafeFailure("DIO Paper Contributions changed.")
        if not thesis_subjects_before.issubset(thesis_subjects_after):
            raise common.SafeFailure("An existing thesis subject classification was lost.")
        if not contribution_subjects_before.issubset(contribution_subjects_after):
            raise common.SafeFailure("An existing contribution subject classification was lost.")

        print("ORKG_CULTURAL_REPRESENTATION_SEMIOTICS_RESULT: SUCCESS")
        print(json.dumps({
            "concepts": verified_concepts,
            "thesis_subjects_after": sorted(thesis_subjects_after),
            "contribution_subjects_after": sorted(contribution_subjects_after),
            "source_and_subject_edges": edges,
            "hall_chapter_influenced_by_after": sorted(influence_after),
            "dio_representation_concept_kept_distinct": {
                "resource_id": "R2000488",
                "canonical_uri": dio_representation.get("uri"),
                "new_cultural_representation_resource": concept_ids["cultural_representation"],
            },
            "thesis_cites_unchanged": len(thesis_cites_before),
            "dio_paper_cites_unchanged": len(dio_cites_before),
            "dio_paper_contributions_unchanged": len(dio_contributions_before),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_CULTURAL_REPRESENTATION_SEMIOTICS_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact resources and statements before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_CULTURAL_REPRESENTATION_SEMIOTICS_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact resources and statements before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add URI-identified cultural representation and semiotics concepts while preserving the distinction from DIO's Representation dimension and protecting thesis/DIO bibliographic sets.
