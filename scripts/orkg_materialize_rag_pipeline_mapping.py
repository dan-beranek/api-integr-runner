#!/usr/bin/env python3
"""Materialize the non-deterministic RAG × DIO reconstruction-failure mapping in ORKG."""
from __future__ import annotations

import json
import sys
import time
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    ensure_description,
    ensure_edge,
    get_all_statements,
)

# Retry only idempotent GETs for transient ORKG server failures. POST writes
# are deliberately not retried, because an interrupted POST may be ambiguous.
_original_get_json = common.get_json

def get_json_with_transient_retry(url: str, *, headers: dict | None = None) -> dict:
    for attempt in range(4):
        try:
            return _original_get_json(url, headers=headers)
        except common.SafeFailure as exc:
            message = str(exc)
            transient = any(f"HTTP {status}" in message for status in (500, 502, 503, 504))
            if not transient or attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise common.SafeFailure("Transient ORKG GET retry attempts were exhausted.")

common.get_json = get_json_with_transient_retry

BASE = "https://vocab.danielberanek.cz/mappings/rag-pipeline/#"
MAPPING_URI = "https://vocab.danielberanek.cz/mappings/rag-pipeline/"
MAPPING_LABEL = "Application Mapping: DIO Reconstruction Failure Modes × RAG Pipeline"
MAPPING_DESCRIPTION = (
    "A derived, non-normative application mapping of selected RAG pipeline stages "
    "to DIO/ODI reconstruction failure modes. Its 26 stage-to-failure assertions use "
    "a deliberately non-deterministic may-contribute-to relation: a stage can take "
    "part in circumstances in which a failure becomes possible or more likely, but "
    "is not asserted to be a necessary or sufficient cause. A DIO failure mode is "
    "defined by the resulting reconstruction, not by the pipeline stage at which "
    "an upstream condition occurs. This mapping does not redefine the canonical "
    "DIO/ODI vocabulary or RAG architecture."
)
RELATION_LABEL = "may contribute to"
RELATION_DEFINITION = (
    "A non-deterministic analytical relation indicating that a source condition "
    "can participate in circumstances under which a target reconstruction consequence "
    "becomes possible or more likely, without asserting that the source condition is "
    "necessary or sufficient to produce that consequence. It must not be interpreted "
    "as causes, entails, implies, necessarily produces, or is equivalent to."
)

HAS_PART = "P17"
IS_PART_OF = "P49028"
CITES = "P121000"
AUTHOR = "wikidata:P50"
DESCRIPTION = "P14"
HAS_SUBJECT = "hasSubject"
CONCEPT_CLASS = "C139003"
PROCESS_CLASS = "C21020"
CREATIVE_WORK_CLASS = "CreativeWork"

STAGES = {
    "SourceCorpusFormation": {
        "label": "Source / corpus formation",
        "definition": "Formation and selection of the source corpus available to downstream retrieval-augmented generation processes.",
    },
    "SegmentationIndexing": {
        "label": "Segmentation and indexing",
        "definition": "Segmentation, representation, indexing, and related preparation of source material for retrieval.",
    },
    "QueryInterpretationEntityLinking": {
        "label": "Query interpretation and entity linking",
        "definition": "Interpretation of the request and resolution or linking of mentioned entities before or during retrieval.",
    },
    "Retrieval": {
        "label": "Retrieval",
        "definition": "Selection of candidate source representations or passages from the available indexed corpus.",
    },
    "RerankingContextAssembly": {
        "label": "Reranking and context assembly",
        "definition": "Ordering, filtering, and assembly of retrieved evidence into the effective context used for reconstruction.",
    },
    "GenerationSynthesis": {
        "label": "Generation and synthesis",
        "definition": "Generation or synthesis of an output reconstruction from the effective context and model state.",
    },
    "OutputValidationCitation": {
        "label": "Output validation and citation",
        "definition": "Post-generation checking, attribution, citation, or validation of a produced reconstruction.",
    },
}

FAILURES = {
    "EntitySubstitution": {"id": "R2000531", "label": "Entity Substitution"},
    "MergeFailure": {"id": "R2000504", "label": "Merge Failure"},
    "SplitFailure": {"id": "R2000505", "label": "Split Failure"},
    "EntityOmission": {"id": "R2000532", "label": "Entity Omission"},
    "SemanticFragmentation": {"id": "R2000506", "label": "Semantic Fragmentation"},
    "TemporalDiscontinuity": {"id": "R2000507", "label": "Temporal Discontinuity"},
    "TemporalMisalignment": {"id": "R2000508", "label": "Temporal Misalignment"},
    "ContextualDisplacement": {"id": "R2000509", "label": "Contextual Displacement"},
}

# Exact assertions from mappings/rag-pipeline-mapping.ttl.
ASSERTIONS = [
    ("QueryInterpretationEntityLinking", "EntitySubstitution", "Query interpretation and entity linking may contribute to Entity Substitution when the request or available evidence is anchored to a distinct but confusable referent."),
    ("Retrieval", "EntitySubstitution", "Retrieval may contribute to Entity Substitution when evidence associated with a distinct but confusable referent is selected and subsequently dominates reconstruction."),
    ("GenerationSynthesis", "EntitySubstitution", "Generation and synthesis may contribute to Entity Substitution when selected evidence is integrated into a coherent reconstruction of the wrong referent."),
    ("SegmentationIndexing", "MergeFailure", "Segmentation and indexing may contribute to Merge Failure when representations of distinct referents are indexed or clustered without preserving identity-separating distinctions."),
    ("QueryInterpretationEntityLinking", "MergeFailure", "Query interpretation and entity linking may contribute to Merge Failure when distinct referents are resolved to one working entity representation."),
    ("Retrieval", "MergeFailure", "Retrieval may contribute to Merge Failure when evidence belonging to distinct referents is selected into the same candidate set without adequate separation."),
    ("RerankingContextAssembly", "MergeFailure", "Reranking and context assembly may contribute to Merge Failure when evidence for distinct referents is combined into one effective reconstruction context."),
    ("GenerationSynthesis", "MergeFailure", "Generation and synthesis may contribute to Merge Failure when mixed evidence for distinct referents is integrated into one apparent identity."),
    ("SegmentationIndexing", "SplitFailure", "Segmentation and indexing may contribute to Split Failure when aliases, identifiers, historical states, or other representations of one referent are indexed as disconnected identity clusters."),
    ("QueryInterpretationEntityLinking", "SplitFailure", "Query interpretation and entity linking may contribute to Split Failure when multiple representations of one referent are resolved as separate entities."),
    ("Retrieval", "SplitFailure", "Retrieval may contribute to Split Failure when only one disconnected representation cluster is retrieved and evidence preserving referential unity is omitted from the effective evidence set."),
    ("GenerationSynthesis", "SplitFailure", "Generation and synthesis may contribute to Split Failure when evidence for one referent is presented as two or more independent identities."),
    ("RerankingContextAssembly", "EntityOmission", "Reranking and context assembly may contribute to Entity Omission when sufficient evidence for an entity is present in the effective observation domain but is suppressed or underweighted in the context used for generation."),
    ("GenerationSynthesis", "EntityOmission", "Generation and synthesis may contribute to Entity Omission when sufficient representational grounds are available in the effective context but no relevant entity reconstruction is produced."),
    ("RerankingContextAssembly", "SemanticFragmentation", "Reranking and context assembly may contribute to Semantic Fragmentation when compatible representations of one referent are separated, imbalanced, or juxtaposed without preserving their semantic coherence."),
    ("GenerationSynthesis", "SemanticFragmentation", "Generation and synthesis may contribute to Semantic Fragmentation when evidence recognized as belonging to one referent is not integrated into a coherent identity reconstruction."),
    ("SegmentationIndexing", "TemporalDiscontinuity", "Segmentation and indexing may contribute to Temporal Discontinuity when successive legitimate states of one referent are indexed without links preserving identity continuity across transformation."),
    ("Retrieval", "TemporalDiscontinuity", "Retrieval may contribute to Temporal Discontinuity when evidence connecting legitimate successive states of one referent is not selected into the effective evidence set."),
    ("RerankingContextAssembly", "TemporalDiscontinuity", "Reranking and context assembly may contribute to Temporal Discontinuity when temporally successive states are separated or presented without continuity-preserving context."),
    ("GenerationSynthesis", "TemporalDiscontinuity", "Generation and synthesis may contribute to Temporal Discontinuity when legitimate transformations of one referent are reconstructed as unrelated identities."),
    ("Retrieval", "TemporalMisalignment", "Retrieval may contribute to Temporal Misalignment when temporally inappropriate but otherwise valid representations are selected for a query requiring another temporal state."),
    ("RerankingContextAssembly", "TemporalMisalignment", "Reranking and context assembly may contribute to Temporal Misalignment when older or otherwise temporally inappropriate representations dominate the effective context."),
    ("GenerationSynthesis", "TemporalMisalignment", "Generation and synthesis may contribute to Temporal Misalignment when the correct referent is reconstructed using a temporal state inappropriate to the observation situation."),
    ("QueryInterpretationEntityLinking", "ContextualDisplacement", "Query interpretation and entity linking may contribute to Contextual Displacement when the request is anchored to a legitimate but contextually secondary identity aspect."),
    ("RerankingContextAssembly", "ContextualDisplacement", "Reranking and context assembly may contribute to Contextual Displacement when evidence for a legitimate but secondary identity aspect outweighs evidence relevant to the current observation context."),
    ("GenerationSynthesis", "ContextualDisplacement", "Generation and synthesis may contribute to Contextual Displacement when a true but contextually secondary identity aspect becomes the dominant reconstruction."),
]

SOURCE_PUBLICATIONS = {
    "R2000482": "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity",
    "R2000524": "From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)",
    "R2001008": "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution",
}
RAG_METHOD = {"id": "R729081", "label": "retrieval-augmented generation"}
FAILURE_ROOT = {"id": "R2000526", "label": "Reconstruction Failure Mode"}
AUTHOR_RESOURCE = {"id": "R2000438", "label": "Daniel Beránek"}

def find_exact_predicates(token: str, label: str) -> list[dict]:
    params = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    payload = common.get_json(
        f"{common.ORKG_BASE}/api/predicates?{params}",
        headers=common.api_headers(token),
    )
    return [
        item for item in common.page_content(payload, "ORKG predicate lookup")
        if item.get("label") == label
    ]

def verify_class_by_search(token: str, class_id: str, label: str, expected_uri: str | None = None) -> dict:
    """Verify a class through the searchable collection endpoint, not the flaky detail endpoint."""
    params = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    payload = common.get_json(
        f"{common.ORKG_BASE}/api/classes?{params}",
        headers=common.api_headers(token),
    )
    matches = [
        item for item in common.page_content(payload, "ORKG class search")
        if item.get("id") == class_id and item.get("label") == label
    ]
    if len(matches) != 1:
        raise common.SafeFailure(
            f"Expected exactly one searchable ORKG class {class_id!r} labelled {label!r}; found {len(matches)}."
        )
    if expected_uri and matches[0].get("uri") != expected_uri:
        raise common.SafeFailure(
            f"ORKG class {class_id} has a different URI from the reviewed class."
        )
    return matches[0]


def ensure_uri_resource(token: str, label: str, uri: str, class_id: str, class_label: str) -> tuple[str, bool]:
    matches = common.find_resources_by_uri(token, uri)
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple ORKG resources use canonical URI {uri}.")
    if matches:
        item = matches[0]
        if item.get("label") != label or class_id not in (item.get("classes") or []):
            raise common.SafeFailure(
                f"Canonical resource {uri} has conflicting label or class."
            )
        return item["id"], False

    rid = common.post_entity(
        token,
        "resources",
        common.resource_payload(label, class_id, uri),
        "R",
        f"Create URI-identified RAG mapping entity {label!r}",
    )
    item = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{rid}",
        headers=common.api_headers(token),
    )
    if (
        item.get("id") != rid
        or item.get("label") != label
        or item.get("uri") != uri
        or class_id not in (item.get("classes") or [])
    ):
        raise common.SafeFailure(f"New URI resource {label!r} failed read-back.")
    return rid, True

def statement_ids(rows: list[dict]) -> set[str]:
    return {row.get("id") for row in rows if row.get("id")}

def main() -> int:
    write_started = False
    try:
        if len(ASSERTIONS) != 26:
            raise common.SafeFailure("The reviewed RAG mapping assertion inventory is not exactly 26.")
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        verify_class_by_search(
            token, PROCESS_CLASS, "process",
            "http://purl.obolibrary.org/obo/BFO_0000015",
        )
        verify_class_by_search(token, CONCEPT_CLASS, "concept")
        # CreativeWork is already used and read-back verified by the existing
        # Agentic ER mapping resource; validate that concrete typed instance.
        common.verify_entity(
            token, "resources", "R2001010",
            "DIO/ODI-Informed Agentic Entity Resolution: Commit-Boundary Architecture Mapping",
            expected_class=CREATIVE_WORK_CLASS,
        )
        common.verify_entity(token, "predicates", HAS_PART, "has part")
        common.verify_entity(token, "predicates", IS_PART_OF, "is part of")
        common.verify_entity(token, "predicates", CITES, "Cites")
        common.verify_entity(token, "predicates", DESCRIPTION, "description")
        common.verify_entity(token, "predicates", HAS_SUBJECT, "has subject")
        common.verify_entity(token, "predicates", AUTHOR, "author")

        common.verify_entity(token, "resources", RAG_METHOD["id"], RAG_METHOD["label"], expected_class="Method")
        common.verify_entity(token, "resources", FAILURE_ROOT["id"], FAILURE_ROOT["label"], expected_class=CONCEPT_CLASS)
        common.verify_entity(token, "resources", AUTHOR_RESOURCE["id"], AUTHOR_RESOURCE["label"])

        for rid, label in SOURCE_PUBLICATIONS.items():
            common.verify_entity(token, "resources", rid, label)

        for item in FAILURES.values():
            common.verify_entity(token, "resources", item["id"], item["label"], expected_class=CONCEPT_CLASS)

        # Protect the existing DIO/ODI bibliography and taxonomy hierarchy.
        dio_cites_before = exact_object_ids(get_all_statements(
            token, subject_id="R2000437", predicate_id=CITES
        ))
        dio_contributions_before = exact_object_ids(get_all_statements(
            token, subject_id="R2000437", predicate_id="P31"
        ))
        thesis_cites_before = exact_object_ids(get_all_statements(
            token, subject_id="R2005069", predicate_id=CITES
        ))
        taxonomy_edges_before = {
            parent: exact_object_ids(get_all_statements(
                token, subject_id=parent, predicate_id="P231048"
            ))
            for parent in ["R2000526", "R2000527", "R2000528", "R2000529", "R2000530"]
        }
        if len(dio_cites_before) != 16 or len(dio_contributions_before) != 5:
            raise common.SafeFailure("DIO Paper protected citation/contribution counts do not match.")
        if len(thesis_cites_before) != 19:
            raise common.SafeFailure("Thesis Cites count is not the verified current value of 19.")
        if sum(len(x) for x in taxonomy_edges_before.values()) != 12:
            raise common.SafeFailure("The protected 1→4→8 failure taxonomy is not the expected 12 edges.")

        mapping_uri_matches = common.find_resources_by_uri(token, MAPPING_URI)
        if len(mapping_uri_matches) > 1:
            raise common.SafeFailure("Multiple ORKG resources use the RAG mapping canonical URI.")
        if mapping_uri_matches:
            mapping_item = mapping_uri_matches[0]
            if mapping_item.get("label") != MAPPING_LABEL or CREATIVE_WORK_CLASS not in (mapping_item.get("classes") or []):
                raise common.SafeFailure("Existing RAG mapping URI has conflicting identity.")
            mapping_id = mapping_item["id"]
            mapping_created = False
        else:
            mapping_id = None
            mapping_created = True

        stage_before = {}
        for local_id, spec in STAGES.items():
            uri = BASE + local_id
            matches = common.find_resources_by_uri(token, uri)
            if len(matches) > 1:
                raise common.SafeFailure(f"Multiple resources use RAG stage URI {uri}.")
            if matches:
                if matches[0].get("label") != spec["label"] or PROCESS_CLASS not in (matches[0].get("classes") or []):
                    raise common.SafeFailure(f"RAG stage URI {uri} has conflicting identity.")
                stage_before[local_id] = matches[0]["id"]
            else:
                stage_before[local_id] = None

        predicate_matches = find_exact_predicates(token, RELATION_LABEL)
        if len(predicate_matches) > 1:
            raise common.SafeFailure("Multiple exact ORKG predicates labelled 'may contribute to' exist.")
        if predicate_matches:
            may_contribute_id = predicate_matches[0].get("id")
            predicate_created = False
        else:
            may_contribute_id = None
            predicate_created = True

        write_started = True
        if mapping_id is None:
            mapping_id, _ = ensure_uri_resource(
                token, MAPPING_LABEL, MAPPING_URI,
                CREATIVE_WORK_CLASS, "CreativeWork",
            )

        stage_ids = {}
        stage_created = {}
        for local_id, spec in STAGES.items():
            rid, created = ensure_uri_resource(
                token, spec["label"], BASE + local_id,
                PROCESS_CLASS, "process",
            )
            stage_ids[local_id] = rid
            stage_created[local_id] = created

        if may_contribute_id is None:
            may_contribute_id = common.post_entity(
                token,
                "predicates",
                {"label": RELATION_LABEL},
                "P",
                "Create the non-deterministic RAG may-contribute-to predicate",
            )
            predicate_record = common.get_json(
                f"{common.ORKG_BASE}/api/predicates/{may_contribute_id}",
                headers=common.api_headers(token),
            )
            if predicate_record.get("id") != may_contribute_id or predicate_record.get("label") != RELATION_LABEL:
                raise common.SafeFailure("The may-contribute-to predicate failed read-back.")
        else:
            predicate_record = common.get_json(
                f"{common.ORKG_BASE}/api/predicates/{may_contribute_id}",
                headers=common.api_headers(token),
            )
            if predicate_record.get("label") != RELATION_LABEL:
                raise common.SafeFailure("The existing may-contribute-to predicate failed identity check.")

        edges = []
        # The mapping artifact's structure consists of the seven stages.
        for local_id, rid in stage_ids.items():
            edges.append(ensure_edge(
                token, mapping_id, HAS_PART, rid,
                f"RAG pipeline mapping includes stage {STAGES[local_id]['label']}",
            ))
            edges.append(ensure_edge(
                token, rid, IS_PART_OF, mapping_id,
                f"RAG pipeline stage {STAGES[local_id]['label']} is part of the application mapping",
            ))

        # Add source provenance, authorship, and the two mapping domains.
        for source_id in SOURCE_PUBLICATIONS:
            edges.append(ensure_edge(
                token, mapping_id, CITES, source_id,
                f"RAG application mapping cites source artifact {source_id}",
            ))
        edges.append(ensure_edge(
            token, mapping_id, AUTHOR, AUTHOR_RESOURCE["id"],
            "Authorship of the DIO/ODI RAG application mapping",
        ))
        for subject_id in [RAG_METHOD["id"], FAILURE_ROOT["id"]]:
            edges.append(ensure_edge(
                token, mapping_id, HAS_SUBJECT, subject_id,
                f"RAG application mapping has subject {subject_id}",
            ))

        # Record the exact non-deterministic relation semantics at artifact level.
        edges.append(ensure_description(token, mapping_id, MAPPING_DESCRIPTION))
        edges.append(ensure_description(token, mapping_id, "Relation semantics: " + RELATION_DEFINITION))

        # Each of the 26 detailed source assertions is represented both as a
        # directed process→failure edge and as an explanatory statement on the
        # mapping artifact, preserving the conditional rationale.
        assertion_pairs = set()
        for source_local, failure_local, definition in ASSERTIONS:
            source_id = stage_ids[source_local]
            failure_id = FAILURES[failure_local]["id"]
            pair = (source_id, failure_id)
            if pair in assertion_pairs:
                raise common.SafeFailure("Duplicate source→failure pair in the RAG assertion inventory.")
            assertion_pairs.add(pair)
            edges.append(ensure_edge(
                token, source_id, may_contribute_id, failure_id,
                f"Non-deterministic RAG mapping: {source_local} may contribute to {failure_local}",
            ))
            note = (
                f"Mapping assertion {source_local} → {failure_local} "
                f"(may contribute to; not deterministic causation): {definition}"
            )
            edges.append(ensure_description(token, mapping_id, note))

        # Read-back: all mapping stages, sources, subject domains and 26
        # non-deterministic directed assertions must be present.
        mapping_parts_after = exact_object_ids(get_all_statements(
            token, subject_id=mapping_id, predicate_id=HAS_PART
        ))
        if not set(stage_ids.values()).issubset(mapping_parts_after):
            raise common.SafeFailure("RAG mapping partonomy failed read-back.")

        for local_id, rid in stage_ids.items():
            if mapping_id not in exact_object_ids(get_all_statements(
                token, subject_id=rid, predicate_id=IS_PART_OF
            )):
                raise common.SafeFailure(f"Inverse stage-to-mapping relation failed for {local_id}.")

        verified_assertions = []
        for source_local, failure_local, definition in ASSERTIONS:
            source_id = stage_ids[source_local]
            failure_id = FAILURES[failure_local]["id"]
            actual = exact_object_ids(get_all_statements(
                token, subject_id=source_id, predicate_id=may_contribute_id
            ))
            if failure_id not in actual:
                raise common.SafeFailure(
                    f"RAG may-contribute-to edge failed read-back for {source_local} → {failure_local}."
                )
            verified_assertions.append({
                "source": source_id,
                "stage": STAGES[source_local]["label"],
                "failure": failure_id,
                "failure_label": FAILURES[failure_local]["label"],
            })

        mapping_cites_after = exact_object_ids(get_all_statements(
            token, subject_id=mapping_id, predicate_id=CITES
        ))
        if not set(SOURCE_PUBLICATIONS).issubset(mapping_cites_after):
            raise common.SafeFailure("RAG mapping source citations failed read-back.")
        mapping_subjects_after = exact_object_ids(get_all_statements(
            token, subject_id=mapping_id, predicate_id=HAS_SUBJECT
        ))
        if not {RAG_METHOD["id"], FAILURE_ROOT["id"]}.issubset(mapping_subjects_after):
            raise common.SafeFailure("RAG mapping subject links failed read-back.")

        # Immutable source graph guards.
        if exact_object_ids(get_all_statements(
            token, subject_id="R2000437", predicate_id=CITES
        )) != dio_cites_before:
            raise common.SafeFailure("DIO Paper Cites changed during RAG mapping creation.")
        if exact_object_ids(get_all_statements(
            token, subject_id="R2000437", predicate_id="P31"
        )) != dio_contributions_before:
            raise common.SafeFailure("DIO Paper Contributions changed during RAG mapping creation.")
        if exact_object_ids(get_all_statements(
            token, subject_id="R2005069", predicate_id=CITES
        )) != thesis_cites_before:
            raise common.SafeFailure("Thesis Cites changed during RAG mapping creation.")
        taxonomy_edges_after = {
            parent: exact_object_ids(get_all_statements(
                token, subject_id=parent, predicate_id="P231048"
            ))
            for parent in taxonomy_edges_before
        }
        if taxonomy_edges_after != taxonomy_edges_before:
            raise common.SafeFailure("Canonical Reconstruction Failure Mode taxonomy changed.")

        print("ORKG_RAG_PIPELINE_MAPPING_RESULT: SUCCESS")
        print(json.dumps({
            "mapping": {
                "id": mapping_id,
                "label": MAPPING_LABEL,
                "uri": MAPPING_URI,
                "created": mapping_created,
                "class": CREATIVE_WORK_CLASS,
            },
            "predicate": {
                "id": may_contribute_id,
                "label": RELATION_LABEL,
                "definition_documented_in_source": RELATION_DEFINITION,
                "created": predicate_created,
            },
            "stage_resources": [
                {"id": stage_ids[key], "local_id": key, "label": spec["label"], "uri": BASE + key, "created": stage_created[key]}
                for key, spec in STAGES.items()
            ],
            "failure_targets": [
                {"id": item["id"], "label": item["label"]}
                for item in FAILURES.values()
            ],
            "assertion_count": len(verified_assertions),
            "verified_assertions": verified_assertions,
            "mapping_citations": sorted(mapping_cites_after),
            "mapping_subjects": sorted(mapping_subjects_after),
            "dio_paper_cites_unchanged": len(dio_cites_before),
            "dio_paper_contributions_unchanged": len(dio_contributions_before),
            "thesis_cites_unchanged": len(thesis_cites_before),
            "failure_taxonomy_12_edges_unchanged": True,
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ORKG_RAG_PIPELINE_MAPPING_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact mapping resources, predicate and edges before any retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_RAG_PIPELINE_MAPPING_RESULT: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print("PRODUCTION_WRITE_STARTED: inspect exact mapping resources, predicate and edges before any retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# Previous pre-write attempts exposed transient resource and class detail-endpoint HTTP 500 responses.
# They both failed before production writes; use collection search for the BFO process class.
# [ORKG_WRITE] Mirror the reviewed 7-stage RAG pipeline and 26 non-deterministic may-contribute-to links to eight DIO reconstruction failure modes; preserve the canonical failure taxonomy and protected DIO/Thesis bibliography.
