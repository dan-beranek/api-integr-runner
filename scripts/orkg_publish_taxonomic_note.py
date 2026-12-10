#!/usr/bin/env python3
"""Publish and verify the existing Taxonomic Note Paper and its ORKG graph."""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common

DATACITE_URL = "https://api.datacite.org/dois/10.5281/zenodo.23269323"
TIB_ONTOLOGY_URL = "https://api.terminology.tib.eu/api/ontologies/dioodi"
TIB_TERMS_URL = (
    "https://api.terminology.tib.eu/api/ontologies/dioodi/terms"
    "?page=0&size=100&lang=en"
)

PAPER_ID = "R2000524"
PAPER_TITLE = (
    "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
    "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
)
PAPER_DOI = "10.5281/zenodo.23269323"
PUBLICATION_DATE = "2026-10-09"
AUTHOR_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"

MANIFEST_ID = "R2000442"
MANIFEST_TITLE = (
    "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital "
    "Identity (ODI): Canonical Multilingual Edition"
)
CRISIS_ID = "R2000463"
CRISIS_TITLE = (
    "The Crisis of Entity Resolution in Heterogeneous AI Environments: "
    "Data, Financial, and Semantic Dimensions"
)
MVDIO_ID = "R2000482"
MVDIO_TITLE = (
    "Minimum Viable Digital Identity Optimization (DIO): From Adversarial "
    "Reduction to the Semantic Field Dynamics of Digital Identity"
)

DOI_PREDICATE = "P26"
URL_PREDICATE = "url"
AUTHOR_PREDICATE = "wikidata:P50"
DATE_PREDICATE = "wikidata:P577"
FIELD_PREDICATE = "P30"
CITES_PREDICATE = "P121000"
BASED_ON_PREDICATE = "wikidata:P144"
HAS_SUBJECT_PREDICATE = "hasSubject"
LEGACY_ADDRESSES_PREDICATE = "P0"
IS_PART_OF_PREDICATE = "P49028"

REQUIRED_PREDICATES = [
    (DOI_PREDICATE, "doi"),
    (URL_PREDICATE, "url"),
    (AUTHOR_PREDICATE, "author"),
    (DATE_PREDICATE, "publication date"),
    (FIELD_PREDICATE, "research field"),
    (CITES_PREDICATE, "Cites"),
    (BASED_ON_PREDICATE, "based on"),
    (HAS_SUBJECT_PREDICATE, "has subject"),
    (LEGACY_ADDRESSES_PREDICATE, "addresses"),
]

RESEARCH_FIELDS = [
    ("R278", "Information Science"),
    ("R141823", "Semantic Web"),
]

REFERENCES = [
    {"id": MANIFEST_ID, "label": MANIFEST_TITLE, "doi": "10.5281/zenodo.21610934"},
    {"id": CRISIS_ID, "label": CRISIS_TITLE, "doi": "10.5281/zenodo.22257503"},
    {"id": MVDIO_ID, "label": MVDIO_TITLE, "doi": "10.5281/zenodo.23226205"},
]
DERIVED_FROM = [
    {"id": CRISIS_ID, "label": CRISIS_TITLE, "doi": "10.5281/zenodo.22257503"},
    {"id": MVDIO_ID, "label": MVDIO_TITLE, "doi": "10.5281/zenodo.23226205"},
]

VOCAB_NAMESPACE = "https://vocab.danielberanek.cz/dio-odi/#"
VOCAB_SCHEME_URI = f"{VOCAB_NAMESPACE}ReferenceVocabulary"

# Existing URI-identified ORKG concept resources. This publisher does not
# create concepts; the separate taxonomy workflow owns the taxonomy graph.
SUBJECT_CONCEPTS = [
    {"label": "Reconstruction Failure Mode", "id": "R2000526", "local_id": "ReconstructionFailureMode"},
    {"label": "Referential Reconstruction Failure", "id": "R2000527", "local_id": "ReferentialReconstructionFailure"},
    {"label": "Semantic Coherence Failure", "id": "R2000528", "local_id": "SemanticCoherenceFailure"},
    {"label": "Temporal Reconstruction Failure", "id": "R2000529", "local_id": "TemporalReconstructionFailure"},
    {"label": "Contextual Adequacy Failure", "id": "R2000530", "local_id": "ContextualAdequacyFailure"},
    {"label": "Entity Substitution", "id": "R2000531", "local_id": "EntitySubstitution"},
    {"label": "Merge Failure", "id": "R2000504", "local_id": "MergeFailure"},
    {"label": "Split Failure", "id": "R2000505", "local_id": "SplitFailure"},
    {"label": "Entity Omission", "id": "R2000532", "local_id": "EntityOmission"},
    {"label": "Semantic Fragmentation", "id": "R2000506", "local_id": "SemanticFragmentation"},
    {"label": "Temporal Discontinuity", "id": "R2000507", "local_id": "TemporalDiscontinuity"},
    {"label": "Temporal Misalignment", "id": "R2000508", "local_id": "TemporalMisalignment"},
    {"label": "Contextual Displacement", "id": "R2000509", "local_id": "ContextualDisplacement"},
    {"label": "Entity Resolution Anomaly", "id": "R2000525", "local_id": "EntityResolutionAnomaly"},
    {"label": "Identity Collapse", "id": "R2000510", "local_id": "IdentityCollapse"},
    {"label": "Semantic Vulnerability", "id": "R2000511", "local_id": "SemanticVulnerability"},
    {"label": "Semantic Robustness", "id": "R2000533", "local_id": "SemanticRobustness"},
]
SUBJECT_URIS = {
    item["label"]: f"{VOCAB_NAMESPACE}{item['local_id']}"
    for item in SUBJECT_CONCEPTS
}
SUBJECT_IDS = {item["id"] for item in SUBJECT_CONCEPTS}

TAXONOMY_ROOT = "Reconstruction Failure Mode"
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
TAXONOMY_HIERARCHY = {
    TAXONOMY_ROOT: list(BRANCHES.keys()),
    **BRANCHES,
}
LEGACY_ADDRESS_CONCEPT_IDS = {
    "R2000525",  # Entity Resolution Anomaly
    "R2000510",  # Identity Collapse
    "R2000526",  # Reconstruction Failure Mode
    "R2000511",  # Semantic Vulnerability
    "R2000533",  # Semantic Robustness
}
EXPECTED_DOIS = {
    PAPER_DOI,
    "10.2139/ssrn.7590979",
    "10.13140/RG.2.2.12094.65603",
    "10.6084/m9.figshare.34327851",
}


def get_remote_json(url: str, headers=None) -> dict:
    status, _, body = common.request_bytes(url, headers=headers)
    if status != 200:
        raise common.SafeFailure(
            f"Remote metadata request failed with HTTP {status} for {url.split('?')[0]}."
        )
    payload = common.parse_json(body, "Remote metadata service")
    if not isinstance(payload, dict):
        raise common.SafeFailure("Remote metadata service returned an unexpected JSON object.")
    return payload


def annotation_values(annotation: dict, key: str) -> set[str]:
    value = annotation.get(key) or []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return set()
    return {item for item in value if isinstance(item, str)}


def validate_tib_terms(terms: list[dict]) -> dict:
    """Validate all 17 Paper subjects and all 12 taxonomy edges in TIB."""
    by_iri = {}
    for term in terms:
        iri = term.get("iri")
        if not isinstance(iri, str) or iri in by_iri:
            raise common.SafeFailure("TIB term list contains a missing or duplicate IRI.")
        by_iri[iri] = term

    if len(terms) < len(SUBJECT_CONCEPTS):
        raise common.SafeFailure("TIB term index returned fewer terms than the Paper subject set.")

    for concept in SUBJECT_CONCEPTS:
        label = concept["label"]
        term = by_iri.get(SUBJECT_URIS[label])
        if term is None:
            raise common.SafeFailure(f"TIB does not index the canonical URI for {label!r}.")
        if term.get("label") != label or term.get("is_obsolete") is not False:
            raise common.SafeFailure(f"TIB label or obsolescence check failed for {label!r}.")
        if term.get("is_defining_ontology") is not True:
            raise common.SafeFailure(f"TIB does not identify the DIO/ODI vocabulary as defining {label!r}.")

        annotation = term.get("annotation") or {}
        if label not in annotation_values(annotation, "preferred label"):
            raise common.SafeFailure(f"TIB preferred label mismatch for {label!r}.")
        if VOCAB_SCHEME_URI not in annotation_values(annotation, "is in scheme"):
            raise common.SafeFailure(f"TIB scheme membership is missing for {label!r}.")
        if not annotation_values(annotation, "Source"):
            raise common.SafeFailure(f"TIB source provenance is missing for {label!r}.")

    # Use explicit hierarchy annotations; TIB's summary booleans are unreliable.
    for parent_label, child_labels in TAXONOMY_HIERARCHY.items():
        parent = by_iri[SUBJECT_URIS[parent_label]]
        actual_children = annotation_values(parent.get("annotation") or {}, "has narrower")
        expected_children = {SUBJECT_URIS[label] for label in child_labels}
        if actual_children != expected_children:
            raise common.SafeFailure(
                f"TIB narrower relationships do not match the approved hierarchy for {parent_label!r}."
            )
        for child_label in child_labels:
            child = by_iri[SUBJECT_URIS[child_label]]
            actual_parents = annotation_values(child.get("annotation") or {}, "has broader")
            if actual_parents != {SUBJECT_URIS[parent_label]}:
                raise common.SafeFailure(
                    f"TIB broader relationship does not match the approved hierarchy for {child_label!r}."
                )

    # The four contextual concepts must not be forced into the taxonomy hierarchy.
    hierarchy_labels = {
        TAXONOMY_ROOT,
        *BRANCHES.keys(),
        *(leaf for leaves in BRANCHES.values() for leaf in leaves),
    }
    for concept in SUBJECT_CONCEPTS:
        if concept["label"] in hierarchy_labels:
            continue
        annotation = by_iri[SUBJECT_URIS[concept["label"]]].get("annotation") or {}
        if (
            annotation_values(annotation, "has broader")
            or annotation_values(annotation, "has narrower")
        ):
            raise common.SafeFailure(
                f"TIB unexpectedly places contextual concept {concept['label']!r} in the failure hierarchy."
            )

    return {
        "indexed_term_count": len(terms),
        "verified_subject_count": len(SUBJECT_CONCEPTS),
        "verified_hierarchy_edge_count": sum(
            len(children) for children in TAXONOMY_HIERARCHY.values()
        ),
    }


def verify_tib_vocabulary() -> dict:
    ontology = get_remote_json(TIB_ONTOLOGY_URL)
    if ontology.get("status") != "LOADED":
        raise common.SafeFailure("TIB has not loaded the DIO/ODI Reference Vocabulary.")
    if VOCAB_NAMESPACE not in (ontology.get("baseUris") or []):
        raise common.SafeFailure("TIB ontology namespace does not match the canonical DIO/ODI namespace.")

    payload = get_remote_json(TIB_TERMS_URL)
    terms = (payload.get("_embedded") or {}).get("terms")
    if not isinstance(terms, list):
        raise common.SafeFailure("TIB term index returned an unexpected collection.")
    total = (payload.get("page") or {}).get("totalElements")
    if isinstance(total, int) and total > len(terms):
        raise common.SafeFailure(
            "TIB term index is paginated beyond the first response; refusing an incomplete preflight."
        )
    return validate_tib_terms(terms)


def verify_datacite_metadata() -> dict:
    """Verify publication identity and the now-correct DataCite relations."""
    response = get_remote_json(DATACITE_URL, {"Accept": "application/vnd.api+json"})
    attributes = ((response.get("data") or {}).get("attributes") or {})
    titles = {
        item.get("title")
        for item in (attributes.get("titles") or [])
        if isinstance(item, dict)
    }
    if attributes.get("doi") != PAPER_DOI or PAPER_TITLE not in titles:
        raise common.SafeFailure("DataCite DOI or title does not match the approved Taxonomic Note.")
    if (attributes.get("types") or {}).get("resourceTypeGeneral") != "Preprint":
        raise common.SafeFailure("DataCite no longer classifies the Taxonomic Note as a Preprint.")
    issued = {
        item.get("date")
        for item in (attributes.get("dates") or [])
        if isinstance(item, dict) and item.get("dateType") == "Issued"
    }
    if PUBLICATION_DATE not in issued:
        raise common.SafeFailure("DataCite publication date differs from the approved Taxonomic Note date.")
    if not any(
        common.creator_matches_author(creator)
        for creator in (attributes.get("creators") or [])
        if isinstance(creator, dict)
    ):
        raise common.SafeFailure("DataCite author metadata does not identify Daniel Beránek.")

    relations = {
        (item.get("relationType"), item.get("relatedIdentifier"))
        for item in (attributes.get("relatedIdentifiers") or [])
        if isinstance(item, dict)
    }
    expected_relations = {
        ("IsDerivedFrom", "10.5281/zenodo.22257503"),
        ("IsDerivedFrom", "10.5281/zenodo.23226205"),
        ("References", "10.5281/zenodo.22257503"),
        ("References", "10.5281/zenodo.23226205"),
        ("References", "10.5281/zenodo.21610934"),
    }
    if expected_relations - relations:
        raise common.SafeFailure(
            "DataCite is missing one or more approved derived-from or reference relations."
        )
    if ("IsPartOf", "10.5281/zenodo.21610934") in relations:
        raise common.SafeFailure("DataCite still incorrectly marks the Manifest as part of the Taxonomic Note.")
    if ("IsDerivedFrom", "10.5281/zenodo.21610934") in relations:
        raise common.SafeFailure("DataCite incorrectly marks the Manifest as a derivation source.")

    return {
        "doi": PAPER_DOI,
        "publication_date": PUBLICATION_DATE,
        "derived_from": [
            "10.5281/zenodo.22257503",
            "10.5281/zenodo.23226205",
        ],
        "references": [
            "10.5281/zenodo.21610934",
            "10.5281/zenodo.22257503",
            "10.5281/zenodo.23226205",
        ],
    }


def verify_existing_paper_state(token: str) -> list[dict]:
    """Fail closed unless R2000524 has the approved pre-publication graph."""
    common.verify_entity(token, "resources", PAPER_ID, PAPER_TITLE, expected_class="Paper")
    rows = common.get_statements(token, subject_id=PAPER_ID)
    triples = [
        (
            (row.get("subject") or {}).get("id"),
            (row.get("predicate") or {}).get("id"),
            (row.get("object") or {}).get("id"),
        )
        for row in rows
    ]
    if len(triples) != len(set(triples)):
        raise common.SafeFailure("Taxonomic Note Paper already contains duplicate statements.")

    def for_predicate(predicate_id: str) -> list[dict]:
        return [
            row for row in rows
            if (row.get("predicate") or {}).get("id") == predicate_id
        ]

    doi_rows = for_predicate(DOI_PREDICATE)
    doi_values = {(row.get("object") or {}).get("label") for row in doi_rows}
    if len(doi_rows) != len(EXPECTED_DOIS) or doi_values != EXPECTED_DOIS:
        raise common.SafeFailure("Existing Taxonomic Note DOI statements differ from the approved identifier set.")

    url_rows = for_predicate(URL_PREDICATE)
    if (
        len(url_rows) != 1
        or (url_rows[0].get("object") or {}).get("label") != f"https://doi.org/{PAPER_DOI}"
    ):
        raise common.SafeFailure("Existing Taxonomic Note DOI landing-page URL is missing or unexpected.")

    author_rows = for_predicate(AUTHOR_PREDICATE)
    if len(author_rows) != 1 or (author_rows[0].get("object") or {}).get("id") != AUTHOR_ID:
        raise common.SafeFailure("Existing Taxonomic Note author statement is missing or unexpected.")

    field_rows = for_predicate(FIELD_PREDICATE)
    field_ids = {(row.get("object") or {}).get("id") for row in field_rows}
    if len(field_rows) != len(RESEARCH_FIELDS) or field_ids != {
        field_id for field_id, _ in RESEARCH_FIELDS
    }:
        raise common.SafeFailure("Existing Taxonomic Note research-field statements differ from the approved set.")

    date_rows = for_predicate(DATE_PREDICATE)
    if len(date_rows) > 1 or (
        date_rows and (date_rows[0].get("object") or {}).get("label") != PUBLICATION_DATE
    ):
        raise common.SafeFailure("Existing Taxonomic Note publication date is duplicated or conflicting.")

    legacy_rows = for_predicate(LEGACY_ADDRESSES_PREDICATE)
    legacy_objects = {(row.get("object") or {}).get("id") for row in legacy_rows}
    if (
        not legacy_objects.issubset(LEGACY_ADDRESS_CONCEPT_IDS)
        or len(legacy_rows) != len(legacy_objects)
    ):
        raise common.SafeFailure(
            "Unexpected or duplicated legacy addresses edges exist on the Taxonomic Note Paper."
        )

    subject_rows = for_predicate(HAS_SUBJECT_PREDICATE)
    subject_objects = {(row.get("object") or {}).get("id") for row in subject_rows}
    if (
        not subject_objects.issubset(SUBJECT_IDS)
        or len(subject_rows) != len(subject_objects)
        or subject_objects.intersection(legacy_objects)
    ):
        raise common.SafeFailure(
            "Existing has subject edges contain an unexpected, duplicate, or conflicting concept."
        )

    cites_rows = for_predicate(CITES_PREDICATE)
    cites_objects = {(row.get("object") or {}).get("id") for row in cites_rows}
    reference_ids = {item["id"] for item in REFERENCES}
    if not cites_objects.issubset(reference_ids) or len(cites_rows) != len(cites_objects):
        raise common.SafeFailure("Existing Taxonomic Note citation edges contain unexpected or duplicate targets.")

    based_on_rows = for_predicate(BASED_ON_PREDICATE)
    based_on_objects = {(row.get("object") or {}).get("id") for row in based_on_rows}
    derived_ids = {item["id"] for item in DERIVED_FROM}
    if not based_on_objects.issubset(derived_ids) or len(based_on_rows) != len(based_on_objects):
        raise common.SafeFailure("Existing Taxonomic Note based-on edges contain unexpected or duplicate targets.")

    manifest_part_rows = [
        row for row in for_predicate(IS_PART_OF_PREDICATE)
        if (row.get("object") or {}).get("id") == MANIFEST_ID
    ]
    if manifest_part_rows:
        raise common.SafeFailure(
            "The erroneous Taxonomic Note is-part-of-Manifest edge must be reviewed before publication."
        )

    return legacy_rows


def update_statement(token: str, statement_id: str, object_id: str) -> None:
    """Convert one known P0 addresses statement to has subject in place."""
    payload = common.statement_payload(PAPER_ID, HAS_SUBJECT_PREDICATE, object_id)
    status, _, _ = common.request_bytes(
        f"{common.ORKG_BASE}/api/statements/{statement_id}",
        method="PUT",
        headers=common.api_headers(token),
        data=json.dumps(payload).encode("utf-8"),
    )
    if status not in (200, 201, 204):
        raise common.SafeFailure(
            f"ORKG statement update failed with HTTP {status} for {statement_id}."
        )
    common.verify_statement(
        token, statement_id, PAPER_ID, HAS_SUBJECT_PREDICATE, object_id
    )


def main() -> int:
    write_started = False
    try:
        print("ORKG Publish Taxonomic Note — PRODUCTION")
        datacite = verify_datacite_metadata()
        tib = verify_tib_vocabulary()

        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(token, "classes", "Paper", "Paper")
        common.verify_entity(token, "resources", AUTHOR_ID, AUTHOR_LABEL, expected_class="Author")
        common.verify_entity(token, "resources", MANIFEST_ID, MANIFEST_TITLE, expected_class="Dataset")
        common.verify_entity(token, "resources", CRISIS_ID, CRISIS_TITLE, expected_class="Paper")
        common.verify_entity(token, "resources", MVDIO_ID, MVDIO_TITLE, expected_class="Paper")

        for field_id, field_label in RESEARCH_FIELDS:
            common.verify_entity(
                token, "resources", field_id, field_label, expected_class="ResearchField"
            )

        for predicate_id, predicate_label in REQUIRED_PREDICATES:
            common.verify_entity(token, "predicates", predicate_id, predicate_label)

        for concept in SUBJECT_CONCEPTS:
            entity = common.verify_entity(
                token,
                "resources",
                concept["id"],
                concept["label"],
                expected_class=common.CONCEPT_CLASS_ID,
            )
            if entity.get("uri") != SUBJECT_URIS[concept["label"]]:
                raise common.SafeFailure(
                    f"ORKG concept {concept['id']} has a non-canonical URI for {concept['label']!r}."
                )

        legacy_rows = verify_existing_paper_state(token)

        write_started = True
        paper_author_sync = common.update_paper_authors(
            token, PAPER_ID, PAPER_TITLE
        )

        # Preserve the five original statement IDs. Partial conversion is
        # accepted by preflight, so an interrupted PUT batch can be resumed.
        converted = []
        for row in legacy_rows:
            statement_id = row.get("id")
            object_id = (row.get("object") or {}).get("id")
            if not isinstance(statement_id, str) or not statement_id.startswith("S"):
                raise common.SafeFailure("A legacy addresses edge has no valid statement ID.")
            update_statement(token, statement_id, object_id)
            converted.append({
                "statement_id": statement_id,
                "object_id": object_id,
                "new_predicate": HAS_SUBJECT_PREDICATE,
            })

        statements = []
        date_literal_id, _ = common.ensure_literal(
            token, PUBLICATION_DATE, "xsd:date"
        )
        statement_id, _ = common.ensure_statement(
            token, PAPER_ID, DATE_PREDICATE, date_literal_id
        )
        statements.append((statement_id, PAPER_ID, DATE_PREDICATE, date_literal_id))

        citation_edges = []
        for reference in REFERENCES:
            statement_id, _ = common.ensure_statement(
                token, PAPER_ID, CITES_PREDICATE, reference["id"]
            )
            statements.append((statement_id, PAPER_ID, CITES_PREDICATE, reference["id"]))
            citation_edges.append({
                "target_id": reference["id"],
                "label": reference["label"],
                "doi": reference["doi"],
                "predicate": "cites",
            })

        derived_edges = []
        for source in DERIVED_FROM:
            statement_id, _ = common.ensure_statement(
                token, PAPER_ID, BASED_ON_PREDICATE, source["id"]
            )
            statements.append((statement_id, PAPER_ID, BASED_ON_PREDICATE, source["id"]))
            derived_edges.append({
                "target_id": source["id"],
                "label": source["label"],
                "doi": source["doi"],
                "predicate": "based on",
            })

        subject_edges = []
        for concept in SUBJECT_CONCEPTS:
            statement_id, _ = common.ensure_statement(
                token, PAPER_ID, HAS_SUBJECT_PREDICATE, concept["id"]
            )
            statements.append((statement_id, PAPER_ID, HAS_SUBJECT_PREDICATE, concept["id"]))
            subject_edges.append({
                "concept_id": concept["id"],
                "label": concept["label"],
                "uri": SUBJECT_URIS[concept["label"]],
            })

        for statement_id, subject_id, predicate_id, object_id in statements:
            common.verify_statement(
                token, statement_id, subject_id, predicate_id, object_id
            )

        final_rows = common.get_statements(token, subject_id=PAPER_ID)

        def final_objects(predicate_id: str) -> set[str]:
            return {
                (row.get("object") or {}).get("id")
                for row in final_rows
                if (row.get("predicate") or {}).get("id") == predicate_id
            }

        if final_objects(LEGACY_ADDRESSES_PREDICATE):
            raise common.SafeFailure("One or more legacy addresses edges remain after migration.")
        if final_objects(HAS_SUBJECT_PREDICATE) != SUBJECT_IDS:
            raise common.SafeFailure("Final has subject graph does not contain exactly the 17 approved concepts.")
        if final_objects(CITES_PREDICATE) != {item["id"] for item in REFERENCES}:
            raise common.SafeFailure("Final citation graph does not match the three approved references.")
        if final_objects(BASED_ON_PREDICATE) != {item["id"] for item in DERIVED_FROM}:
            raise common.SafeFailure("Final based-on graph does not match the two approved source works.")
        if final_objects(IS_PART_OF_PREDICATE).intersection({MANIFEST_ID}):
            raise common.SafeFailure("Final graph unexpectedly marks the Manifest Dataset as a part-of relation.")

        date_final = [
            row for row in final_rows
            if (row.get("predicate") or {}).get("id") == DATE_PREDICATE
        ]
        if (
            len(date_final) != 1
            or (date_final[0].get("object") or {}).get("label") != PUBLICATION_DATE
        ):
            raise common.SafeFailure("Final Taxonomic Note publication date did not verify.")

        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "paper_id": PAPER_ID,
            "paper_url": f"{common.ORKG_BASE}/resource/{PAPER_ID}",
            "title": PAPER_TITLE,
            "doi": PAPER_DOI,
            "publication_date": PUBLICATION_DATE,
            "native_author_metadata": paper_author_sync,
            "resource_created": False,
            "datacite": datacite,
            "tib_preflight": tib,
            "legacy_addresses_edges_converted": len(converted),
            "converted_legacy_edges": converted,
            "citation_count": len(citation_edges),
            "citations": citation_edges,
            "derived_from_count": len(derived_edges),
            "derived_from": derived_edges,
            "subject_count": len(subject_edges),
            "subjects": subject_edges,
            "final_statement_count": len(final_rows),
            "verification": "VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "IMPORTANT: Taxonomic Note Paper writes may have been attempted. "
                f"Paper ID remains {PAPER_ID}; check its statements before retry.",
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
                "IMPORTANT: Taxonomic Note Paper writes may have been attempted. "
                f"Paper ID remains {PAPER_ID}; check its statements before retry.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
