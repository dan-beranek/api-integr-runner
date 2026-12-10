#!/usr/bin/env python3
"""Project every canonical DIO/ODI Reference Vocabulary relation into ORKG.

The pinned SKOS/Turtle file remains the semantic source of truth. This publisher
creates only ORKG relationship statements between already-registered concept
resources; it does not create concepts, papers, citations, or publication links.
"""
from __future__ import annotations

import json
import re
import sys

import orkg_publish_manifest_dataset as common

VOCABULARY_VERSION = "0.2.2"
VOCABULARY_COMMIT = "6fbc2af4b7b4c211401a51f7a04eb3edf27a9770"
VOCABULARY_TTL_URL = (
    "https://raw.githubusercontent.com/dan-beranek/dio-odi-reference-model/"
    f"{VOCABULARY_COMMIT}/vocabulary/dio-odi-skos.ttl"
)
VOCAB_NAMESPACE = "https://vocab.danielberanek.cz/dio-odi/#"

# Exact URI-to-ORKG identity pins established by the earlier concept publication
# runs. A matching label alone is never sufficient to identify a concept.
EXPECTED_CONCEPTS = {
    "DIO": ("Digital Identity Optimization", "R2000483"),
    "ODI": ("Ontology of Digital Identity", "R2001034"),
    "MVDIO": ("Minimum Viable Digital Identity Optimization", "R2000484"),
    "SemanticField": ("Semantic Field", "R2000485"),
    "K6": ("K6 Semantic Connectome", "R2000486"),
    "EntityDimension": ("Entity", "R2000487"),
    "RepresentationDimension": ("Representation", "R2000488"),
    "InterpretationDimension": ("Interpretation", "R2000489"),
    "TrustDimension": ("Trust", "R2000490"),
    "RelationshipDimension": ("Relationship", "R2000491"),
    "ReconstructionDimension": ("Reconstruction", "R2000492"),
    "ReferentialContinuity": ("Referential Continuity", "R2000493"),
    "DistributedRepresentationalState": ("Distributed Digital Representational State", "R2000494"),
    "Observer": ("Observer", "R2000495"),
    "ObservationDomain": ("Observation Domain", "R2000496"),
    "ReconstructionMechanism": ("Reconstruction Mechanism", "R2000497"),
    "DIOProblem": ("DIO Problem", "R2000498"),
    "DIOIntervention": ("DIO Intervention", "R2000499"),
    "IdentityPreservingConstraint": ("Identity-Preserving Constraint", "R2000500"),
    "IdentityPreservingConstraints": ("Identity-Preserving Constraints", "R2000501"),
    "EssentialVector": ("Essential Vector", "R2000502"),
    "IdentityPreservingVariation": ("Identity-Preserving Variation", "R2000503"),
    "MergeFailure": ("Merge Failure", "R2000504"),
    "SplitFailure": ("Split Failure", "R2000505"),
    "SemanticFragmentation": ("Semantic Fragmentation", "R2000506"),
    "TemporalDiscontinuity": ("Temporal Discontinuity", "R2000507"),
    "TemporalMisalignment": ("Temporal Misalignment", "R2000508"),
    "ContextualDisplacement": ("Contextual Displacement", "R2000509"),
    "IdentityCollapse": ("Identity Collapse", "R2000510"),
    "SemanticVulnerability": ("Semantic Vulnerability", "R2000511"),
    "ReconstructionCapture": ("Reconstruction Capture", "R2000512"),
    "EntityResolutionAnomaly": ("Entity Resolution Anomaly", "R2000525"),
    "ReconstructionFailureMode": ("Reconstruction Failure Mode", "R2000526"),
    "ReferentialReconstructionFailure": ("Referential Reconstruction Failure", "R2000527"),
    "SemanticCoherenceFailure": ("Semantic Coherence Failure", "R2000528"),
    "TemporalReconstructionFailure": ("Temporal Reconstruction Failure", "R2000529"),
    "ContextualAdequacyFailure": ("Contextual Adequacy Failure", "R2000530"),
    "EntitySubstitution": ("Entity Substitution", "R2000531"),
    "EntityOmission": ("Entity Omission", "R2000532"),
    "SemanticRobustness": ("Semantic Robustness", "R2000533"),
}

# ORKG projection predicates. These are deliberately existing predicate IDs:
# no duplicate predicates are created by this workflow.
RELATED_TO_PREDICATE = ("P15001", "related to")
HAS_PART_PREDICATE = ("P17", "has part")
HAS_SUBCATEGORY_PREDICATE = ("P231048", "has subcategory")

CONCEPT_BLOCK_RE = re.compile(
    r"^dio-odi:(?P<local>[A-Za-z0-9_-]+)\s+a\s+skos:Concept\s*;"
    r"(?P<body>.*?)(?=^dio-odi:|^<https?://|\Z)",
    re.MULTILINE | re.DOTALL,
)
PREDICATE_RE = re.compile(
    r"(?P<predicate>skos:(?:related|broader|narrower)|"
    r"dcterms:(?:hasPart|isPartOf))\s+(?P<objects>[^;.]+)"
)
LOCAL_ID_RE = re.compile(r"dio-odi:([A-Za-z0-9_-]+)")
PREF_LABEL_RE = re.compile(r'skos:prefLabel\s+"([^"]+)"')


class RelationMappingError(common.SafeFailure):
    """The source vocabulary or its ORKG projection is not in the approved state."""


def parse_vocabulary_ttl(\n    ttl: str, *, require_canonical_concepts: bool = True\n) -> tuple[dict[str, str], list[tuple[str, str, str]]]:
    """Return local concept IDs/labels and supported relation triples."""
    if f'owl:versionInfo "{VOCABULARY_VERSION}"' not in ttl:
        raise RelationMappingError(
            f"Expected Reference Vocabulary version {VOCABULARY_VERSION} was not found."
        )

    concepts: dict[str, str] = {}
    triples: list[tuple[str, str, str]] = []
    for match in CONCEPT_BLOCK_RE.finditer(ttl):
        local_id = match.group("local")
        body = match.group("body")
        label_match = PREF_LABEL_RE.search(body)
        if not label_match:
            raise RelationMappingError(
                f"Concept {local_id!r} has no English preferred label."
            )
        if local_id in concepts:
            raise RelationMappingError(f"Duplicate concept subject {local_id!r}.")
        concepts[local_id] = label_match.group(1)

        for relation_match in PREDICATE_RE.finditer(body):
            predicate = relation_match.group("predicate")
            object_ids = LOCAL_ID_RE.findall(relation_match.group("objects"))
            if not object_ids:
                raise RelationMappingError(
                    f"Relation {local_id} {predicate} has no DIO/ODI concept object."
                )
            triples.extend((local_id, predicate, object_id) for object_id in object_ids)

    if require_canonical_concepts:
        if len(concepts) != len(EXPECTED_CONCEPTS):
            raise RelationMappingError(
                f"Expected {len(EXPECTED_CONCEPTS)} concepts; parsed {len(concepts)}."
            )
        if set(concepts) != set(EXPECTED_CONCEPTS):
            missing = sorted(set(EXPECTED_CONCEPTS) - set(concepts))
            unexpected = sorted(set(concepts) - set(EXPECTED_CONCEPTS))
            raise RelationMappingError(
                f"Concept identity set changed; missing={missing}, unexpected={unexpected}."
            )
        for local_id, label in concepts.items():
            expected_label = EXPECTED_CONCEPTS[local_id][0]
            if label != expected_label:
                raise RelationMappingError(
                    f"Concept {local_id} label changed from {expected_label!r} to {label!r}."
                )

    valid_ids = set(concepts)
    for subject_id, predicate, object_id in triples:
        if subject_id not in valid_ids or object_id not in valid_ids:
            raise RelationMappingError(
                f"Relation references an unknown concept: {subject_id} {predicate} {object_id}."
            )
    return concepts, triples


def project_relations(
    triples: list[tuple[str, str, str]],
    *,
    require_canonical_shape: bool = True,
) -> tuple[list[dict], dict]:
    """Normalize symmetric/inverse source assertions into one directed ORKG edge.

    skos:related is symmetric, so reverse duplicate assertions collapse to one
    canonical edge. dcterms:hasPart/isPartOf and skos:broader/narrower are inverse
    pairs; each pair is represented once in its semantically forward direction.
    The original predicates are retained as source_predicates in the result.
    """
    raw_counts = {
        "skos:related": 0,
        "dcterms:hasPart": 0,
        "dcterms:isPartOf": 0,
        "skos:narrower": 0,
        "skos:broader": 0,
    }
    related_pairs: set[tuple[str, str]] = set()
    has_part_pairs: set[tuple[str, str]] = set()
    is_part_of_pairs: set[tuple[str, str]] = set()
    narrower_pairs: set[tuple[str, str]] = set()
    broader_pairs: set[tuple[str, str]] = set()

    for subject_id, predicate, object_id in triples:
        if predicate not in raw_counts:
            raise RelationMappingError(f"Unsupported source predicate {predicate!r}.")
        raw_counts[predicate] += 1
        if subject_id == object_id:
            raise RelationMappingError("Self-relations are not allowed in the vocabulary projection.")
        if predicate == "skos:related":
            related_pairs.add(tuple(sorted((subject_id, object_id))))
        elif predicate == "dcterms:hasPart":
            has_part_pairs.add((subject_id, object_id))
        elif predicate == "dcterms:isPartOf":
            # Convert child isPartOf parent into parent hasPart child.
            is_part_of_pairs.add((object_id, subject_id))
        elif predicate == "skos:narrower":
            narrower_pairs.add((subject_id, object_id))
        elif predicate == "skos:broader":
            # Convert child broader parent into parent narrower child.
            broader_pairs.add((object_id, subject_id))

    if require_canonical_shape:
        expected_raw = {
            "skos:related": 49,
            "dcterms:hasPart": 6,
            "dcterms:isPartOf": 6,
            "skos:narrower": 12,
            "skos:broader": 12,
        }
        if raw_counts != expected_raw:
            raise RelationMappingError(
                f"Reference Vocabulary relation counts changed: {raw_counts!r}."
            )
        if len(related_pairs) != 29:
            raise RelationMappingError(
                f"Expected 29 unique skos:related pairs; found {len(related_pairs)}."
            )
        if len(has_part_pairs) != 6 or has_part_pairs != is_part_of_pairs:
            raise RelationMappingError("The six hasPart/isPartOf inverse pairs did not verify.")
        if len(narrower_pairs) != 12 or narrower_pairs != broader_pairs:
            raise RelationMappingError("The twelve broader/narrower inverse pairs did not verify.")

    projection = []
    for subject_id, object_id in sorted(related_pairs):
        projection.append({
            "subject_local_id": subject_id,
            "predicate_id": RELATED_TO_PREDICATE[0],
            "predicate_label": RELATED_TO_PREDICATE[1],
            "object_local_id": object_id,
            "source_predicates": ["skos:related"],
            "relation_kind": "symmetric-related",
        })
    for subject_id, object_id in sorted(has_part_pairs):
        projection.append({
            "subject_local_id": subject_id,
            "predicate_id": HAS_PART_PREDICATE[0],
            "predicate_label": HAS_PART_PREDICATE[1],
            "object_local_id": object_id,
            "source_predicates": ["dcterms:hasPart", "dcterms:isPartOf"],
            "relation_kind": "part-whole",
        })
    for subject_id, object_id in sorted(narrower_pairs):
        projection.append({
            "subject_local_id": subject_id,
            "predicate_id": HAS_SUBCATEGORY_PREDICATE[0],
            "predicate_label": HAS_SUBCATEGORY_PREDICATE[1],
            "object_local_id": object_id,
            "source_predicates": ["skos:broader", "skos:narrower"],
            "relation_kind": "hierarchy",
        })

    keys = [
        (x["subject_local_id"], x["predicate_id"], x["object_local_id"])
        for x in projection
    ]
    if len(keys) != len(set(keys)):
        raise RelationMappingError("The normalized relation projection contains duplicate edges.")

    summary = {
        "source_triple_counts": raw_counts,
        "unique_related_pairs": len(related_pairs),
        "part_whole_pairs": len(has_part_pairs),
        "hierarchy_pairs": len(narrower_pairs),
        "projected_edge_count": len(projection),
    }
    if require_canonical_shape and summary["projected_edge_count"] != 47:
        raise RelationMappingError(
            f"Expected 47 normalized relation edges; found {summary['projected_edge_count']}."
        )
    return projection, summary


def fetch_vocabulary_ttl() -> str:
    status, _, body = common.request_bytes(
        VOCABULARY_TTL_URL,
        headers={"Accept": "text/turtle"},
    )
    if status != 200:
        raise RelationMappingError(
            f"Could not fetch the pinned Reference Vocabulary source (HTTP {status})."
        )
    try:
        return body.decode("utf-8")
    except UnicodeDecodeError:
        raise RelationMappingError("The pinned Reference Vocabulary is not valid UTF-8.") from None


def verify_concepts(token: str, concepts: dict[str, str]) -> dict[str, str]:
    resolved: dict[str, str] = {}
    for local_id, label in concepts.items():
        expected_label, expected_resource_id = EXPECTED_CONCEPTS[local_id]
        if label != expected_label:
            raise RelationMappingError(f"Unexpected concept label for {local_id!r}.")
        resource = common.verify_entity(
            token,
            "resources",
            expected_resource_id,
            expected_label,
            expected_class=common.CONCEPT_CLASS_ID,
        )
        expected_uri = f"{VOCAB_NAMESPACE}{local_id}"
        if resource.get("uri") != expected_uri:
            raise RelationMappingError(
                f"ORKG resource {expected_resource_id} does not carry canonical URI {expected_uri!r}."
            )
        resolved[local_id] = expected_resource_id
    return resolved


def verify_projection_predicates(token: str) -> None:
    for predicate_id, label in (
        RELATED_TO_PREDICATE,
        HAS_PART_PREDICATE,
        HAS_SUBCATEGORY_PREDICATE,
    ):
        common.verify_entity(token, "predicates", predicate_id, label)

    has_part = common.get_json(
        f"{common.ORKG_BASE}/api/predicates/{HAS_PART_PREDICATE[0]}",
        headers=common.api_headers(token),
    )
    description = has_part.get("description") or ""
    if "Reverse property isPartOf" not in description:
        raise RelationMappingError(
            "ORKG has part predicate no longer documents isPartOf as its reverse property."
        )


def statement_key(statement: dict) -> tuple[str | None, str | None, str | None]:
    return (
        (statement.get("subject") or {}).get("id"),
        (statement.get("predicate") or {}).get("id"),
        (statement.get("object") or {}).get("id"),
    )


def publish_projection(
    token: str,
    projection: list[dict],
    concept_resource_ids: dict[str, str],
) -> dict:
    """Preflight the existing graph, create only missing edges, and read them back."""
    involved_subjects = sorted({edge["subject_local_id"] for edge in projection})
    concept_id_values = set(concept_resource_ids.values())
    mapped_predicates = {
        RELATED_TO_PREDICATE[0],
        HAS_PART_PREDICATE[0],
        HAS_SUBCATEGORY_PREDICATE[0],
    }
    existing_edge_map: dict[tuple[str, str, str], list[dict]] = {}

    # Read all current outgoing statements before the first write. This makes the
    # decision set stable for this run and catches duplicates before mutation.
    for local_id in involved_subjects:
        resource_id = concept_resource_ids[local_id]
        statements = common.get_statements(token, subject_id=resource_id)
        for statement in statements:
            key = statement_key(statement)
            if key[1] not in mapped_predicates or key[2] not in concept_id_values:
                continue
            existing_edge_map.setdefault(key, []).append(statement)

    expected_keys = set()
    for edge in projection:
        subject_id = concept_resource_ids[edge["subject_local_id"]]
        object_id = concept_resource_ids[edge["object_local_id"]]
        key = (subject_id, edge["predicate_id"], object_id)
        expected_keys.add(key)
        matches = existing_edge_map.get(key, [])
        if len(matches) > 1:
            raise RelationMappingError(
                f"Duplicate ORKG relation already exists for {key!r}; no writes were made."
            )

    extras = []
    for key, statements in existing_edge_map.items():
        if key not in expected_keys:
            for statement in statements:
                extras.append({
                    "statement_id": statement.get("id"),
                    "subject_id": key[0],
                    "predicate_id": key[1],
                    "object_id": key[2],
                })

    created = []
    reused = []
    for edge in projection:
        subject_id = concept_resource_ids[edge["subject_local_id"]]
        object_id = concept_resource_ids[edge["object_local_id"]]
        predicate_id = edge["predicate_id"]
        key = (subject_id, predicate_id, object_id)
        matches = existing_edge_map.get(key, [])
        if matches:
            statement_id = matches[0].get("id")
            if not isinstance(statement_id, str) or not statement_id.startswith("S"):
                raise RelationMappingError("Existing ORKG relation has no valid statement ID.")
            reused.append(statement_id)
            continue

        print(
            f"CREATE_STATEMENT: {subject_id} --{predicate_id}--> {object_id} "
            f"[{edge['relation_kind']}]"
        )
        statement_id = common.post_entity(
            token,
            "statements",
            common.statement_payload(subject_id, predicate_id, object_id),
            "S",
            "DIO/ODI Reference Model relationship projection",
        )
        common.verify_statement(
            token, statement_id, subject_id, predicate_id, object_id
        )
        created.append(statement_id)

    return {
        "expected_edge_count": len(projection),
        "created_count": len(created),
        "reused_count": len(reused),
        "created_statement_ids": created,
        "reused_statement_ids": reused,
        "unmapped_existing_relationships": extras,
        "verified_created_count": len(created),
    }


def main() -> int:
    write_started = False
    try:
        print("ORKG Publish DIO/ODI Reference Model Relationships — PRODUCTION")
        print(
            f"VOCABULARY_VERSION: {VOCABULARY_VERSION}; "
            f"SOURCE_COMMIT: {VOCABULARY_COMMIT}"
        )

        ttl = fetch_vocabulary_ttl()
        concepts, source_triples = parse_vocabulary_ttl(ttl)
        projection, relation_summary = project_relations(source_triples)

        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise RelationMappingError("Authenticated ORKG profile could not be verified.")

        concept_resource_ids = verify_concepts(token, concepts)
        verify_projection_predicates(token)

        # First write occurs only after the entire vocabulary, all 40 concept
        # identities and all three existing ORKG predicates have passed preflight.
        write_started = True
        result = publish_projection(token, projection, concept_resource_ids)

        if (
            result["created_count"] + result["reused_count"]
            != result["expected_edge_count"]
            or result["verified_created_count"] != result["created_count"]
        ):
            raise RelationMappingError("The final ORKG relation projection count did not verify.")

        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "vocabulary_version": VOCABULARY_VERSION,
            "vocabulary_source_commit": VOCABULARY_COMMIT,
            "concept_count": len(concept_resource_ids),
            "concept_resource_ids": concept_resource_ids,
            "relation_summary": relation_summary,
            "predicate_mapping": {
                "skos:related": {
                    "predicate_id": RELATED_TO_PREDICATE[0],
                    "label": RELATED_TO_PREDICATE[1],
                    "projection": "one canonical edge per symmetric concept pair",
                },
                "dcterms:hasPart/dcterms:isPartOf": {
                    "predicate_id": HAS_PART_PREDICATE[0],
                    "label": HAS_PART_PREDICATE[1],
                    "projection": "one parent-to-component edge per inverse pair",
                },
                "skos:broader/skos:narrower": {
                    "predicate_id": HAS_SUBCATEGORY_PREDICATE[0],
                    "label": HAS_SUBCATEGORY_PREDICATE[1],
                    "projection": "one parent-to-child edge per inverse pair",
                },
            },
            "publication": result,
            "paper_or_publication_resources_created": False,
            "concept_resources_created": False,
            "verification": "VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "IMPORTANT: Relationship statements may have been written. "
                "Inspect the ORKG concept graph before retry; the publisher is "
                "idempotent and will reuse exact existing edges.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            f"PUBLICATION_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "IMPORTANT: Relationship statements may have been written. "
                "Inspect the ORKG concept graph before retry.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
