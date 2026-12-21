#!/usr/bin/env python3
"""Add a source-grounded media-theory lineage branch to the 2011 thesis contribution."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    ensure_description,
    exact_object_ids,
    ensure_edge,
    get_all_statements,
)

THESIS = "R2005069"
THESIS_LABEL = "Beránek (2011) — Reartikulace konceptů ideologie a hegemonie v rámci mediálních studií"
CONTRIBUTION = "R2005070"
CONTRIBUTION_LABEL = "Rearticulation of ideology and hegemony in media studies (Beránek, 2011)"
DIO_PAPER = "R2000437"
DIO_CITES_EXPECTED = 16
DIO_CONTRIBUTIONS_EXPECTED = 5
THESIS_CITES_EXPECTED = 19

HAS_SUBJECT = "hasSubject"
INFLUENCED_BY = "P174296"
DESCRIPTION = "P14"
CONCEPT_CLASS = "C139003"

CONCEPTS = {
    "ideology": {
        "label": "Ideology",
        "uri": "https://www.wikidata.org/entity/Q7257",
        "description": "Set of beliefs and values attributed to a person or group of people. Wikidata item Q7257.",
    },
    "cultural_hegemony": {
        "label": "Cultural Hegemony",
        "uri": "https://www.wikidata.org/entity/Q54427",
        "description": "Marxist notion of cultural dominance. Wikidata item Q54427.",
    },
    "discourse": {
        "label": "Discourse",
        "uri": "https://www.wikidata.org/entity/Q190539",
        "description": "Generalization of the notion of a conversation to any form of communication. Wikidata item Q190539.",
    },
}

# The selected works are explicitly identified as principal theoretical sources
# in the thesis contribution's P33 approach description. Foucault is separately
# described there as engaged in the thesis's discussion of discourse.
INFLUENCE_SOURCES = {
    "R2005088": "Marx & Engels (1952) — Německá ideologie. 1, Feuerbach: protiklad materialistického a idealistického nazírání",
    "R2005087": "Mannheim (1991) — Ideologie a utopie: přednášky a eseje",
    "R2005074": "Althusser (1971) — Ideology and Ideological State Apparatuses (Notes towards an Investigation), in Lenin and Philosophy and Other Essays",
    "R2005075": "Barthes (1997) — Základy sémiologie (in Kritika a pravda)",
    "R2005079": "Gramsci (1959) — Sešity z vězení",
    "R2005092": "Hall (1997b) — The Work of Representation",
    "R2005093": "Hall (1997c) — The Spectacle of the Other",
    "R2005086": "Laclau & Mouffe (2001) — Hegemony and Socialist Strategy: Towards a Radical Democratic Politics (2nd ed.)",
    "R2005067": "Foucault (1980) — Power/Knowledge: Selected Interviews and Other Writings, 1972–1977",
}

SOURCE_SUBJECTS = {
    "R2005074": ("ideology", "Althusser's explicitly titled work on ideology and ideological state apparatuses"),
    "R2005087": ("ideology", "Mannheim's work is explicitly titled Ideology and Utopia"),
    "R2005088": ("ideology", "Marx and Engels's work is explicitly titled The German Ideology"),
    "R2005079": ("cultural_hegemony", "Gramsci is explicitly identified as a principal theoretical source in the thesis approach"),
    "R2005086": ("cultural_hegemony", "Laclau and Mouffe's work is explicitly titled Hegemony and Socialist Strategy"),
    "R2005067": ("discourse", "Foucault is explicitly engaged in the thesis's discussion of discourse"),
}

def ensure_external_concept(token: str, spec: dict) -> tuple[str, bool]:
    uri_matches = common.find_resources_by_uri(token, spec["uri"])
    if len(uri_matches) > 1:
        raise common.SafeFailure(
            f"Multiple ORKG resources use the canonical Wikidata URI {spec['uri']}."
        )
    if uri_matches:
        item = uri_matches[0]
        if item.get("label") != spec["label"]:
            raise common.SafeFailure(
                f"Canonical URI {spec['uri']} resolves to conflicting label {item.get('label')!r}."
            )
        if CONCEPT_CLASS not in (item.get("classes") or []):
            raise common.SafeFailure(
                f"Existing resource {item.get('id')} for {spec['label']} is not typed as Concept."
            )
        return item["id"], False

    resource_id = common.post_entity(
        token,
        "resources",
        common.resource_payload(spec["label"], CONCEPT_CLASS, spec["uri"]),
        "R",
        f"Create source-identified media-theory concept {spec['label']}",
    )
    item = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if (
        item.get("id") != resource_id
        or item.get("label") != spec["label"]
        or item.get("uri") != spec["uri"]
        or CONCEPT_CLASS not in (item.get("classes") or [])
    ):
        raise common.SafeFailure(
            f"New Concept resource {spec['label']} failed canonical-identity read-back."
        )
    return resource_id, True

def statement_ids(rows: list[dict]) -> set[str]:
    return {row.get("id") for row in rows if row.get("id")}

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
        thesis_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id="P31"
        ))
        contribution_precursors_before = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id="P234001"
        ))
        dio_cites_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P121000"
        ))
        dio_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P31"
        ))

        if len(thesis_cites_before) != THESIS_CITES_EXPECTED:
            raise common.SafeFailure("Thesis Cites count is not the expected protected value of 19.")
        if CONTRIBUTION not in thesis_contributions_before:
            raise common.SafeFailure("The thesis-to-contribution P31 edge is missing.")
        if not contribution_precursors_before:
            raise common.SafeFailure("The contribution's existing conceptual-precursor lineage is missing.")
        if len(dio_cites_before) != DIO_CITES_EXPECTED:
            raise common.SafeFailure("Protected DIO Paper Cites set is not the expected 16.")
        if len(dio_contributions_before) != DIO_CONTRIBUTIONS_EXPECTED:
            raise common.SafeFailure("Protected DIO Paper Contribution set is not the expected five.")

        for rid, label in INFLUENCE_SOURCES.items():
            common.verify_entity(token, "resources", rid, label)

        # Confirm every source chosen as an influence is already formally cited
        # by the thesis; do not infer additional sources from author names alone.
        missing_sources = set(INFLUENCE_SOURCES) - thesis_cites_before
        if missing_sources:
            raise common.SafeFailure(
                "Selected influence source(s) are not among the thesis's protected citations: "
                + ", ".join(sorted(missing_sources))
            )

        thesis_subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id=HAS_SUBJECT
        ))
        contribution_subjects_before = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id=HAS_SUBJECT
        ))

        write_started = True
        concept_ids = {}
        concept_creation = {}
        for key, spec in CONCEPTS.items():
            resource_id, created = ensure_external_concept(token, spec)
            concept_ids[key] = resource_id
            concept_creation[key] = created
            ensure_description(
                token, resource_id, spec["description"]
            )

        edges = []
        # The thesis is the publication record; the contribution represents the
        # author's distinct theoretical rearticulation. Both can carry the same
        # three evidence-backed subject classifications.
        for target in (THESIS, CONTRIBUTION):
            for key, concept_id in concept_ids.items():
                edges.append(ensure_edge(
                    token, target, HAS_SUBJECT, concept_id,
                    f"Media-theory subject classification: {target} → {CONCEPTS[key]['label']}",
                ))

        # Map only works explicitly listed as principal theoretical sources in
        # the contribution's approach description, plus Foucault as explicitly
        # engaged in the discourse discussion.
        for source_id, (concept_key, rationale) in SOURCE_SUBJECTS.items():
            edges.append(ensure_edge(
                token,
                source_id,
                HAS_SUBJECT,
                concept_ids[concept_key],
                f"Source-scoped subject mapping: {rationale}",
            ))

        influence_edges = []
        for source_id in INFLUENCE_SOURCES:
            influence_edges.append(ensure_edge(
                token,
                CONTRIBUTION,
                INFLUENCED_BY,
                source_id,
                f"Contribution-level intellectual provenance: explicitly named theoretical source {source_id}",
            ))

        # Read-back: all new concept identities, definitions, subject edges and
        # directed influence edges must resolve exactly once.
        verified_concepts = {}
        for key, spec in CONCEPTS.items():
            item = common.get_json(
                f"{common.ORKG_BASE}/api/resources/{concept_ids[key]}",
                headers=common.api_headers(token),
            )
            if (
                item.get("label") != spec["label"]
                or item.get("uri") != spec["uri"]
                or CONCEPT_CLASS not in (item.get("classes") or [])
            ):
                raise common.SafeFailure(f"Concept identity read-back failed for {key}.")
            desc_ids = exact_object_ids(get_all_statements(
                token, subject_id=concept_ids[key], predicate_id=DESCRIPTION
            ))
            if not desc_ids:
                raise common.SafeFailure(f"Concept description did not persist for {key}.")
            verified_concepts[key] = {
                "id": concept_ids[key],
                "label": spec["label"],
                "uri": spec["uri"],
                "created": concept_creation[key],
            }

        thesis_subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id=HAS_SUBJECT
        ))
        contribution_subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id=HAS_SUBJECT
        ))
        if not set(concept_ids.values()).issubset(thesis_subjects_after):
            raise common.SafeFailure("Thesis media-theory subject links failed read-back.")
        if not set(concept_ids.values()).issubset(contribution_subjects_after):
            raise common.SafeFailure("Contribution media-theory subject links failed read-back.")

        for source_id, (concept_key, _) in SOURCE_SUBJECTS.items():
            source_subjects = exact_object_ids(get_all_statements(
                token, subject_id=source_id, predicate_id=HAS_SUBJECT
            ))
            if concept_ids[concept_key] not in source_subjects:
                raise common.SafeFailure(f"Source subject link failed read-back for {source_id}.")

        contribution_influences_after = exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id=INFLUENCED_BY
        ))
        if not set(INFLUENCE_SOURCES).issubset(contribution_influences_after):
            raise common.SafeFailure("Contribution influenced-by provenance failed read-back.")

        # Integrity guards: no citations, authorship, contributions, or precursor
        # edges are deleted or changed by this additive enrichment.
        if exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id="P121000"
        )) != thesis_cites_before:
            raise common.SafeFailure("Thesis Cites changed during media-theory enrichment.")
        if exact_object_ids(get_all_statements(
            token, subject_id=THESIS, predicate_id="P31"
        )) != thesis_contributions_before:
            raise common.SafeFailure("Thesis Contributions changed during media-theory enrichment.")
        if exact_object_ids(get_all_statements(
            token, subject_id=CONTRIBUTION, predicate_id="P234001"
        )) != contribution_precursors_before:
            raise common.SafeFailure("Contribution precursor lineage changed during media-theory enrichment.")
        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P121000"
        )) != dio_cites_before:
            raise common.SafeFailure("Protected DIO Paper Cites changed during media-theory enrichment.")
        if exact_object_ids(get_all_statements(
            token, subject_id=DIO_PAPER, predicate_id="P31"
        )) != dio_contributions_before:
            raise common.SafeFailure("Protected DIO Paper Contributions changed during media-theory enrichment.")
        if not thesis_subjects_before.issubset(thesis_subjects_after):
            raise common.SafeFailure("An existing thesis subject classification was lost.")
        if not contribution_subjects_before.issubset(contribution_subjects_after):
            raise common.SafeFailure("An existing contribution subject classification was lost.")

        print("ORKG_MEDIA_THEORY_LINEAGE_ENRICHMENT: SUCCESS")
        print(json.dumps({
            "concepts": verified_concepts,
            "thesis_subjects_after": sorted(thesis_subjects_after),
            "contribution_subjects_after": sorted(contribution_subjects_after),
            "source_subject_edges": edges,
            "contribution_influenced_by_edges": influence_edges,
            "thesis_cites_unchanged": len(thesis_cites_before),
            "thesis_contribution_edge_preserved": CONTRIBUTION in thesis_contributions_before,
            "contribution_precursor_edges_preserved": sorted(contribution_precursors_before),
            "dio_paper_cites_unchanged": len(dio_cites_before),
            "dio_paper_contributions_unchanged": len(dio_contributions_before),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_MEDIA_THEORY_LINEAGE_ENRICHMENT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact resources and statements before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_MEDIA_THEORY_LINEAGE_ENRICHMENT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact resources and statements before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add evidence-scoped ideology, cultural-hegemony and discourse concepts plus principal-source lineage for the 2011 thesis contribution; preserve all citations and DIO/ODI precursor edges.
