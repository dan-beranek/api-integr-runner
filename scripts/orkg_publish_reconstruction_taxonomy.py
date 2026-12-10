#!/usr/bin/env python3
"""Publish only the canonical Reconstruction Failure Modes taxonomy graph to ORKG."""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

# The Taxonomic Note is the documentary source of the taxonomy, not the ORKG
# publication target. Its metadata is verified as provenance; no ORKG Paper,
# DOI, author or research-field record is created by this workflow.
SOURCE_ARTIFACT_ZENODO_URL = "https://zenodo.org/api/records/23269323"
SOURCE_ARTIFACT_TITLE = (
    "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
    "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
)
SOURCE_ARTIFACT_DOI = "10.5281/zenodo.23269323"
SOURCE_ARTIFACT_ROLE = "provenance_only"

TAXONOMY_KEY = "reconstruction-failure-modes"
TAXONOMY_TITLE = "Reconstruction Failure Modes"
TAXONOMY_ROOT = "Reconstruction Failure Mode"
VOCAB_NAMESPACE = "https://vocab.danielberanek.cz/dio-odi/#"
SUBCATEGORY_LABEL = "has subcategory"

# Non-exclusive hierarchy: 1 root, 4 branches and 8 leaf failure modes.
BRANCHES = {
    "Referential Reconstruction Failure": [
        "Entity Substitution", "Merge Failure", "Split Failure", "Entity Omission"
    ],
    "Semantic Coherence Failure": ["Semantic Fragmentation"],
    "Temporal Reconstruction Failure": [
        "Temporal Discontinuity", "Temporal Misalignment"
    ],
    "Contextual Adequacy Failure": ["Contextual Displacement"],
}

CONCEPT_LOCAL_IDS = {
    "Reconstruction Failure Mode": "ReconstructionFailureMode",
    "Referential Reconstruction Failure": "ReferentialReconstructionFailure",
    "Semantic Coherence Failure": "SemanticCoherenceFailure",
    "Temporal Reconstruction Failure": "TemporalReconstructionFailure",
    "Contextual Adequacy Failure": "ContextualAdequacyFailure",
    "Entity Substitution": "EntitySubstitution",
    "Merge Failure": "MergeFailure",
    "Split Failure": "SplitFailure",
    "Entity Omission": "EntityOmission",
    "Semantic Fragmentation": "SemanticFragmentation",
    "Temporal Discontinuity": "TemporalDiscontinuity",
    "Temporal Misalignment": "TemporalMisalignment",
    "Contextual Displacement": "ContextualDisplacement",
}
CONCEPT_URIS = {
    label: f"{VOCAB_NAMESPACE}{local_id}"
    for label, local_id in CONCEPT_LOCAL_IDS.items()
}
TAXONOMY_CONCEPT_LABELS = [
    TAXONOMY_ROOT,
    *BRANCHES.keys(),
    *(leaf for leaves in BRANCHES.values() for leaf in leaves),
]
HIERARCHY_EDGE_COUNT = sum(len(children) for children in [list(BRANCHES.keys()), *BRANCHES.values()])


def get(url, headers=None):
    status, _, body = common.request_bytes(url, headers=headers)
    if status != 200:
        raise common.SafeFailure(f"GET failed with HTTP {status} for {url.split('?')[0]}.")
    return common.parse_json(body, "Remote API")


def predicate_by_label(token, label, *, allow_missing=False):
    query = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    result = get(
        f"{common.ORKG_BASE}/api/predicates?{query}",
        common.api_headers(token),
    )
    matches = [
        item for item in common.page_content(result, "ORKG predicate lookup")
        if item.get("label", "").casefold() == label.casefold()
    ]
    if len(matches) > 1 or (not matches and not allow_missing):
        raise common.SafeFailure(
            f"Expected exactly one ORKG predicate named {label!r}; found {len(matches)}."
        )
    return matches[0]["id"] if matches else None


def create_predicate(token, label):
    """Create the required directional predicate and verify its identity by read-back."""
    print(f"CREATE_PREDICATE: {label}")
    predicate_id = common.post_entity(
        token,
        "predicates",
        {"label": label},
        "P",
        f"Create ORKG predicate {label!r}",
    )
    common.verify_entity(token, "predicates", predicate_id, label)
    return predicate_id


def verify_source_artifact():
    """Verify the Taxonomic Note as provenance only; never publish it as an ORKG Paper."""
    record = get(SOURCE_ARTIFACT_ZENODO_URL, {"Accept": "application/json"})
    metadata = record.get("metadata") or {}
    if metadata.get("title") != SOURCE_ARTIFACT_TITLE or record.get("doi") != SOURCE_ARTIFACT_DOI:
        raise common.SafeFailure(
            "Zenodo source-artifact identity changed; refusing stale taxonomy provenance."
        )
    if not any(
        common.creator_matches_author(creator)
        for creator in (metadata.get("creators") or [])
        if isinstance(creator, dict)
    ):
        raise common.SafeFailure("Expected source-artifact author was not found in Zenodo metadata.")
    return {
        "title": SOURCE_ARTIFACT_TITLE,
        "doi": SOURCE_ARTIFACT_DOI,
        "role": SOURCE_ARTIFACT_ROLE,
        "metadata_verified": True,
    }


def ensure_concept(token, label):
    if label not in CONCEPT_URIS:
        raise common.SafeFailure(
            f"No canonical Reference Vocabulary URI is configured for {label!r}."
        )
    return common.ensure_uri_resource(token, label, CONCEPT_URIS[label])


def preflight_concept(token, label):
    return common.resolve_uri_resource(token, label, CONCEPT_URIS[label])


def main():
    write_started = False
    predicate_creation_started = False
    predicate_created = False
    subcategory_id = None
    taxonomy_root_id = None

    try:
        print("ORKG Publish Reconstruction Failure Taxonomy — PRODUCTION")
        source_artifact = verify_source_artifact()

        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(token, "classes", common.CONCEPT_CLASS_ID, "concept")

        # Reuse one exact directional predicate; create it only when absent.
        # Similar-looking predicates are not silently substituted.
        subcategory_id = predicate_by_label(
            token, SUBCATEGORY_LABEL, allow_missing=True
        )

        # Every concept must be URI-resolvable before the first production write.
        for label in TAXONOMY_CONCEPT_LABELS:
            preflight_concept(token, label)

        if subcategory_id is None:
            # First production write, if needed. POST is never automatically retried.
            write_started = True
            predicate_creation_started = True
            subcategory_id = create_predicate(token, SUBCATEGORY_LABEL)
            predicate_created = True
            predicate_creation_started = False

        write_started = True
        concepts = {}
        created = []
        for label in TAXONOMY_CONCEPT_LABELS:
            resource_id, made = ensure_concept(token, label)
            concepts[label] = resource_id
            if made:
                created.append(label)
        taxonomy_root_id = concepts[TAXONOMY_ROOT]

        # The published target is the hierarchy graph itself: 12 parent -> child
        # statements. There is intentionally no Paper, DOI, author, citation,
        # addresses or research-field publication record in this workflow.
        statements = []
        hierarchy = [(TAXONOMY_ROOT, list(BRANCHES.keys())), *BRANCHES.items()]
        for parent, children in hierarchy:
            for child in children:
                statement_id, _ = common.ensure_statement(
                    token,
                    concepts[parent],
                    subcategory_id,
                    concepts[child],
                )
                statements.append(
                    (statement_id, concepts[parent], subcategory_id, concepts[child])
                )

        for statement_id, subject_id, predicate_id, object_id in statements:
            common.verify_statement(
                token, statement_id, subject_id, predicate_id, object_id
            )

        branch_result = {
            branch: {
                "resource_id": concepts[branch],
                "leaves": [
                    {"label": leaf, "resource_id": concepts[leaf]}
                    for leaf in leaves
                ],
            }
            for branch, leaves in BRANCHES.items()
        }

        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "taxonomy_key": TAXONOMY_KEY,
            "taxonomy_title": TAXONOMY_TITLE,
            "taxonomy_root": {
                "label": TAXONOMY_ROOT,
                "resource_id": concepts[TAXONOMY_ROOT],
                "resource_uri": f"{common.ORKG_BASE}/resource/{concepts[TAXONOMY_ROOT]}",
            },
            "branches": branch_result,
            "structure": {
                "root_count": 1,
                "branch_count": len(BRANCHES),
                "leaf_count": sum(len(leaves) for leaves in BRANCHES.values()),
                "hierarchy_edge_count": len(statements),
            },
            "hierarchy_predicate": {
                "label": SUBCATEGORY_LABEL,
                "predicate_id": subcategory_id,
                "created_in_this_run": predicate_created,
                "direction": "parent-to-child",
            },
            "created_concepts": created,
            "source_artifact": source_artifact,
            "paper_created_by_this_workflow": False,
            "verified_statement_count": len(statements),
            "verification": "VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            warning = (
                "IMPORTANT: Taxonomy graph writes may have been attempted; "
                f"root resource ID: {taxonomy_root_id or 'unknown'}."
            )
            if predicate_creation_started:
                warning += (
                    f" Creation of ORKG predicate {SUBCATEGORY_LABEL!r} may have succeeded; "
                    "check ORKG predicates before retry."
                )
            elif predicate_created:
                warning += (
                    f" ORKG predicate {SUBCATEGORY_LABEL!r} was created as {subcategory_id}."
                )
            warning += " Check ORKG before retry."
            print(warning, file=sys.stderr)
        return 1

    except Exception as exc:
        print(
            f"PUBLICATION_RESULT: FAILED — unexpected {type(exc).__name__}; "
            "sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            warning = (
                "IMPORTANT: Taxonomy graph writes may have been attempted; "
                f"root resource ID: {taxonomy_root_id or 'unknown'}."
            )
            if predicate_creation_started:
                warning += (
                    f" Creation of ORKG predicate {SUBCATEGORY_LABEL!r} may have succeeded; "
                    "check ORKG predicates before retry."
                )
            elif predicate_created:
                warning += (
                    f" ORKG predicate {SUBCATEGORY_LABEL!r} was created as {subcategory_id}."
                )
            warning += " Check ORKG before retry."
            print(warning, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
