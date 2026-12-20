#!/usr/bin/env python3
"""Add the SEO/AIO/DIO comparison terms to the ORKG research graph.

The canonical DIO/ODI Reference Vocabulary remains authoritative for its 40
mapped concepts and 47 existing internal relations. This publisher adds only
the comparison-scoped cross-links that connect the new SEO/AIO/GEO/AEO terms,
the source Paper, and the existing DIO framework. GEO/AEO inclusion is attached
to the source-scoped AIO Contribution, never to the canonical AIO concept.
"""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common

CONCEPT_CLASS = common.CONCEPT_CLASS_ID
PAPER_ID = "R2000437"
PAPER_LABEL = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)
COMPARISON_ID = "R2004571"
COMPARISON_LABEL = "SEO, AIO, and DIO as Characterized in Beránek (2026), Chapter 2"
DIO_FRAMEWORK_ID = "R2000441"
DIO_FRAMEWORK_LABEL = "Digital Identity Optimization (DIO)"
AIO_PROFILE_ID = "R2004569"
AIO_PROFILE_LABEL = "AIO as characterized in Beránek (2026), Chapter 2"

PREDICATES = {
    "has_subject": ("hasSubject", "has subject"),
    "includes_concept": ("P35070", "includes a concept"),
    "related_to": ("P15001", "related to"),
    "based_on": ("wikidata:P144", "based on"),
    "alternative_label": ("P36018", "alternative label"),
}
BASE_CONCEPTS = {
    "SEO": ("Search Engine Optimization (SEO)", "R2004566"),
    "AIO": ("AI Optimization (AIO)", "R2004567"),
    "DIO": ("Digital Identity Optimization", "R2000483"),
}
NEW_CONCEPTS = {
    "GEO": "Generative Engine Optimization (GEO)",
    "AEO": "Answer Engine Optimization (AEO)",
}
PROFILES = {
    "SEO": ("R2004568", "SEO as characterized in Beránek (2026), Chapter 2", "R2004566"),
    "AIO": (AIO_PROFILE_ID, AIO_PROFILE_LABEL, "R2004567"),
    "DIO": ("R2004570", "DIO as characterized in Beránek (2026), Chapter 2", "R2000483"),
}


class TermNetworkError(common.SafeFailure):
    """The live ORKG graph differs from the reviewed term-network contract."""


def resolve_new_concept(token: str, label: str) -> tuple[str | None, bool]:
    """Resolve an exact concept label or mark it for safe creation."""
    matches = common.find_resources_by_exact_label(token, label)
    if len(matches) > 1:
        raise TermNetworkError(
            f"Multiple ORKG resources use exact concept label {label!r}; "
            "no writes were made."
        )
    if not matches:
        return None, True

    item = matches[0]
    resource_id = item.get("id")
    if not isinstance(resource_id, str) or not resource_id.startswith("R"):
        raise TermNetworkError(f"Exact-label match for {label!r} has no valid Resource ID.")
    if CONCEPT_CLASS not in (item.get("classes") or []):
        raise TermNetworkError(
            f"Exact-label match {resource_id} for {label!r} is not typed as a concept."
        )
    if item.get("uri"):
        raise TermNetworkError(
            f"Exact-label match {resource_id} for {label!r} has an unreviewed URI; "
            "do not adopt it as the study term."
        )
    return resource_id, False


def create_concept(token: str, label: str) -> str:
    """Create one minimal concept Resource without an invented external URI."""
    print(f"CREATE_CONCEPT: {label}")
    resource_id = common.post_entity(
        token,
        "resources",
        common.resource_payload(label, CONCEPT_CLASS),
        "R",
        f"ORKG concept creation for {label!r}",
    )
    entity = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if (
        entity.get("id") != resource_id
        or entity.get("label") != label
        or CONCEPT_CLASS not in (entity.get("classes") or [])
        or entity.get("uri")
    ):
        raise TermNetworkError(
            f"New concept {label!r} failed exact ID/label/class read-back."
        )
    return resource_id


def verify_existing_graph(token: str) -> dict[str, str]:
    """Verify the Paper, Comparison, Contributions and three canonical concepts."""
    common.verify_entity(token, "resources", PAPER_ID, PAPER_LABEL, expected_class="Paper")
    common.verify_entity(
        token, "resources", COMPARISON_ID, COMPARISON_LABEL, expected_class="Comparison"
    )
    common.verify_entity(
        token, "resources", DIO_FRAMEWORK_ID, DIO_FRAMEWORK_LABEL,
        expected_class="C123080",
    )

    resolved = {}
    for key, (label, resource_id) in BASE_CONCEPTS.items():
        entity = common.verify_entity(
            token, "resources", resource_id, label, expected_class=CONCEPT_CLASS
        )
        if key == "DIO":
            expected_uri = "https://vocab.danielberanek.cz/dio-odi/#DIO"
            if entity.get("uri") != expected_uri:
                raise TermNetworkError(
                    f"DIO concept {resource_id} lost its canonical URI."
                )
        resolved[key] = resource_id

    for key, (profile_id, profile_label, concept_id) in PROFILES.items():
        common.verify_entity(
            token, "resources", profile_id, profile_label, expected_class="Contribution"
        )
        profile_edges = common.get_statements(
            token, subject_id=profile_id, predicate_id=PREDICATES["related_to"][0]
        )
        exact = [
            s for s in profile_edges
            if (s.get("object") or {}).get("id") == concept_id
        ]
        if len(exact) != 1:
            raise TermNetworkError(
                f"{key} source-scoped Contribution must have exactly one related-to "
                f"link to its canonical concept; found {len(exact)}."
            )

        paper_links = common.get_statements(
            token, subject_id=PAPER_ID, predicate_id="P31"
        )
        if sum((s.get("object") or {}).get("id") == profile_id for s in paper_links) != 1:
            raise TermNetworkError(
                f"Source Paper does not have exactly one contribution link to {profile_id}."
            )

        comparison_links = common.get_statements(
            token, subject_id=COMPARISON_ID, predicate_id="compareContribution"
        )
        if sum(
            (s.get("object") or {}).get("id") == profile_id
            for s in comparison_links
        ) != 1:
            raise TermNetworkError(
                f"Comparison does not have exactly one compareContribution link to {profile_id}."
            )

    return resolved


def build_relation_plan(
    *, seo_id: str, aio_id: str, dio_id: str, geo_id: str, aeo_id: str
) -> list[tuple[str, str, str, str]]:
    """Return only explicit, directionally grounded cross-system relationships."""
    has_subject = PREDICATES["has_subject"][0]
    includes_concept = PREDICATES["includes_concept"][0]
    related_to = PREDICATES["related_to"][0]
    based_on = PREDICATES["based_on"][0]

    edges = [
        # The source Paper directly discusses the three compared approaches.
        (PAPER_ID, has_subject, seo_id, "paper subject: SEO"),
        (PAPER_ID, has_subject, aio_id, "paper subject: AIO"),
        (PAPER_ID, has_subject, dio_id, "paper subject: DIO"),

        # The Comparison directly identifies every term within its declared scope.
        (COMPARISON_ID, has_subject, seo_id, "comparison subject: SEO"),
        (COMPARISON_ID, has_subject, aio_id, "comparison subject: AIO"),
        (COMPARISON_ID, has_subject, dio_id, "comparison subject: DIO"),
        (COMPARISON_ID, has_subject, geo_id, "comparison subject: GEO"),
        (COMPARISON_ID, has_subject, aeo_id, "comparison subject: AEO"),

        # Critical scope guard: GEO/AEO are included only by the AIO study profile.
        (AIO_PROFILE_ID, includes_concept, geo_id, "study-scoped AIO umbrella: GEO"),
        (AIO_PROFILE_ID, includes_concept, aeo_id, "study-scoped AIO umbrella: AEO"),

        # Bridge the canonical DIO concept to the existing applied/theoretical framework.
        (dio_id, related_to, DIO_FRAMEWORK_ID, "DIO concept to DIO framework"),

        # Make the Comparison's provenance machine-readable, not only a DOI literal.
        (COMPARISON_ID, based_on, PAPER_ID, "comparison based on source Paper"),
    ]
    if len(edges) != 12 or len(set((s, p, o) for s, p, o, _ in edges)) != 12:
        raise TermNetworkError("The reviewed term-network plan is not exactly 12 unique edges.")
    return edges


def preflight_edge_duplicates(token: str, edges: list[tuple[str, str, str, str]]) -> None:
    """Reject duplicate existing triples before the first graph write."""
    cache: dict[tuple[str, str], list[dict]] = {}
    for subject_id, predicate_id, object_id, _ in edges:
        key = (subject_id, predicate_id)
        if key not in cache:
            cache[key] = common.get_statements(
                token, subject_id=subject_id, predicate_id=predicate_id
            )
        count = sum(
            (s.get("object") or {}).get("id") == object_id
            for s in cache[key]
        )
        if count > 1:
            raise TermNetworkError(
                f"Duplicate live ORKG triple {subject_id} --{predicate_id}--> {object_id}; "
                "no writes were made."
            )


def publish_edges(
    token: str, edges: list[tuple[str, str, str, str]]
) -> dict:
    created, reused = [], []
    for subject_id, predicate_id, object_id, reason in edges:
        statement_id, was_created = common.ensure_statement(
            token, subject_id, predicate_id, object_id
        )
        common.verify_statement(
            token, statement_id, subject_id, predicate_id, object_id
        )
        (created if was_created else reused).append({
            "statement_id": statement_id,
            "subject_id": subject_id,
            "predicate_id": predicate_id,
            "object_id": object_id,
            "reason": reason,
        })
    return {
        "expected": len(edges),
        "created_count": len(created),
        "reused_count": len(reused),
        "created": created,
        "reused": reused,
    }


def publish_alt_labels(token: str, concept_ids: dict[str, str]) -> dict:
    created, reused = [], []
    for key in ("SEO", "AIO", "GEO", "AEO"):
        value = key
        literal_id, literal_created = common.ensure_literal(token, value, "xsd:string")
        statement_id, statement_created = common.ensure_statement(
            token, concept_ids[key], PREDICATES["alternative_label"][0], literal_id
        )
        common.verify_statement(
            token, statement_id, concept_ids[key],
            PREDICATES["alternative_label"][0], literal_id
        )
        row = {
            "term": key,
            "concept_id": concept_ids[key],
            "literal_id": literal_id,
            "statement_id": statement_id,
            "literal_created": literal_created,
            "statement_created": statement_created,
        }
        (created if statement_created else reused).append(row)
    return {
        "expected": 4,
        "created_statement_count": len(created),
        "reused_statement_count": len(reused),
        "created": created,
        "reused": reused,
    }


def main() -> int:
    writes_started = False
    try:
        print("ORKG SEO/AIO/DIO term network — PRODUCTION")
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token)
        )
        if not user.get("id"):
            raise TermNetworkError("Authenticated ORKG profile could not be verified.")

        concept_ids = verify_existing_graph(token)
        common.verify_entity(token, "predicates", *PREDICATES["has_subject"])
        common.verify_entity(token, "predicates", *PREDICATES["includes_concept"])
        common.verify_entity(token, "predicates", *PREDICATES["related_to"])
        common.verify_entity(token, "predicates", *PREDICATES["based_on"])
        common.verify_entity(token, "predicates", *PREDICATES["alternative_label"])

        # Resolve all candidate GEO/AEO identities before any production write.
        candidates = {}
        create_required = {}
        for key, label in NEW_CONCEPTS.items():
            resource_id, needs_create = resolve_new_concept(token, label)
            candidates[key] = resource_id
            create_required[key] = needs_create

        # Validate every edge with already-known endpoints before creating Resources.
        provisional_geo = candidates["GEO"] or "PENDING_GEO"
        provisional_aeo = candidates["AEO"] or "PENDING_AEO"
        provisional_edges = build_relation_plan(
            seo_id=concept_ids["SEO"],
            aio_id=concept_ids["AIO"],
            dio_id=concept_ids["DIO"],
            geo_id=provisional_geo,
            aeo_id=provisional_aeo,
        )
        known_edges = [
            edge for edge in provisional_edges
            if not edge[2].startswith("PENDING_")
        ]
        preflight_edge_duplicates(token, known_edges)

        writes_started = True
        for key in ("GEO", "AEO"):
            if create_required[key]:
                candidates[key] = create_concept(token, NEW_CONCEPTS[key])
            else:
                common.verify_entity(
                    token, "resources", candidates[key], NEW_CONCEPTS[key],
                    expected_class=CONCEPT_CLASS,
                )
        concept_ids.update(candidates)

        edges = build_relation_plan(
            seo_id=concept_ids["SEO"],
            aio_id=concept_ids["AIO"],
            dio_id=concept_ids["DIO"],
            geo_id=concept_ids["GEO"],
            aeo_id=concept_ids["AEO"],
        )
        preflight_edge_duplicates(token, edges)
        relation_result = publish_edges(token, edges)
        alt_label_result = publish_alt_labels(token, concept_ids)

        if (
            relation_result["created_count"] + relation_result["reused_count"] != 12
            or alt_label_result["created_statement_count"]
            + alt_label_result["reused_statement_count"] != 4
        ):
            raise TermNetworkError("Final statement totals did not verify.")

        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "concepts": {
                key: {
                    "resource_id": concept_ids[key],
                    "label": (
                        BASE_CONCEPTS[key][0] if key in BASE_CONCEPTS
                        else NEW_CONCEPTS[key]
                    ),
                    "canonical_uri_created": False,
                    "class": CONCEPT_CLASS,
                }
                for key in ("SEO", "AIO", "DIO", "GEO", "AEO")
            },
            "relations": relation_result,
            "alternative_labels": alt_label_result,
            "semantic_guards": {
                "geo_aeo_are_not_synonyms_of_aio": True,
                "geo_aeo_included_only_via_aio_source_profile": True,
                "no_canonical_aio_hierarchy_edges_created": True,
                "no_dio_odi_vocabulary_definitions_or_relations_modified": True,
                "comparison_publication_state_modified": False,
            },
            "verification": "VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if writes_started:
            print(
                "IMPORTANT: Some concepts, literals or statements may already exist. "
                "Inspect ORKG and rerun only after checking exact IDs; operations are "
                "idempotent and do not overwrite existing graph data.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            f"PUBLICATION_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        if writes_started:
            print(
                "IMPORTANT: Some ORKG writes may have completed. Inspect exact graph state "
                "before retrying.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
