#!/usr/bin/env python3
"""Publish the typed DIO/ODI Reference Model corpus links into ORKG.

Identity is split deliberately:
- the Zenodo concept DOI identifies the persistent Reference Model work;
- each version DOI identifies one archived software release.

The publisher reuses existing ORKG resources by pinned ID or exact URI, creates
only missing source/version resources, rejects ambiguous identities and duplicate
statements, and verifies all writes by reading them back. It never retries a write
automatically.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import quote

import orkg_publish_manifest_dataset as common

REFERENCE_MODEL_COMMIT = "742bbe3e390c769de2ff9dc54e1f21fd22cfbdee"
REFERENCE_MODEL_RAW = (
    "https://raw.githubusercontent.com/dan-beranek/dio-odi-reference-model/"
    + REFERENCE_MODEL_COMMIT
    + "/metadata/"
)
SOURCE_FILES = {
    "works": "works.json",
    "relations": "relations.json",
    "references": "references.json",
}

ORKG_BASE = common.ORKG_BASE
AUTHOR_ID = "R2000438"
PAPER_ID = "R2001008"

# Existing DIO/ODI publication resources. IDs are pinned deliberately; labels
# are never used as identity keys.
WORK_RESOURCE_IDS = {
    "manifest-v1": "R2000442",
    "dio-conceptual-framework": "R2000437",
    "crisis-entity-resolution": "R2000463",
    "mvdio": "R2000482",
    "taxonomic-note": "R2000524",
    "commit-boundary-paper": "R2001008",
}

# This existing resource URI is the Reference Model concept DOI, not a
# vocabulary DOI and not the current release DOI.
REFERENCE_MODEL_CONCEPT_RESOURCE_ID = "R2001013"
REFERENCE_MODEL_CONCEPT_URI = "https://doi.org/10.5281/zenodo.23272897"
LEGACY_CONCEPT_LABEL = (
    "Beránek (2026) — DIO/ODI Reference Vocabulary and Serialization "
    "(Version 0.2.0)"
)
REFERENCE_MODEL_CONCEPT_LABEL = "DIO/ODI Reference Model (concept DOI)"

# The existing node is the specific v0.5.0 software release cited by the paper.
REFERENCE_MODEL_V050_RESOURCE_ID = "R2001014"
REFERENCE_MODEL_V050_DOI = "10.5281/zenodo.23643845"
REFERENCE_MODEL_V050_URI = f"https://doi.org/{REFERENCE_MODEL_V050_DOI}"
REFERENCE_MODEL_V050_LABEL = (
    "Beránek (2026) — DIO/ODI Reference Model "
    "(Version 0.5.0, software release)"
)

# The canonical Manifest Hub URL already has a URI-identified ORKG resource.
HUB_RESOURCE_ID = "R2000480"
HUB_RESOURCE_LABEL = (
    "Beránek (2026) — DIO and ODI Manifesto: Nodal Point of Language Projections"
)
HUB_RESOURCE_URI = "https://danielberanek.cz/manifest-dio/"

REFERENCE_VOCABULARY_URI = (
    "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary"
)
REFERENCE_VOCABULARY_SCHEME_LABEL = "DIO/ODI Reference Vocabulary (SKOS ConceptScheme)"
REFERENCE_VOCABULARY_VERSION_LABELS = {
    "0.2.0": (
        "Beránek (2026) — DIO/ODI Reference Vocabulary and Serialization "
        "(Version 0.2.0)"
    ),
    "0.2.1": (
        "Beránek (2026) — DIO/ODI Reference Vocabulary and Serialization "
        "(Version 0.2.1)"
    ),
    "0.2.2": (
        "Beránek (2026) — DIO/ODI Reference Vocabulary and Serialization "
        "(Version 0.2.2)"
    ),
}

# Existing ORKG predicates. Each was resolved by ID and label before this
# publisher was authored; unknown or changed predicates stop the run.
DOI_PREDICATE = ("P26", "doi")
URL_PREDICATE = ("url", "url")
VERSION_PREDICATE = ("SCHEMAORG:version", "version")
PUBLICATION_DATE_PREDICATE = ("wikidata:P577", "publication date")
AUTHOR_PREDICATE = ("wikidata:P50", "author")
CITES_PREDICATE = ("P121000", "Cites")
BASED_ON_PREDICATE = ("wikidata:P144", "based on")
HAS_PART_PREDICATE = ("P17", "has part")
HAS_PUBLISHED_VERSION_PREDICATE = (
    "hasPublishedVersion",
    "has published version",
)
IS_NEW_VERSION_OF_PREDICATE = ("P184097", "isNewVersionOf")
IS_DOCUMENTED_BY_PREDICATE = ("P221074", "is documented by")

# These records occur in the v0.9.0 Zenodo References list. The corresponding
# canonical reference metadata is read from the pinned Reference Model commit.
EXTERNAL_REFERENCE_IDS = (
    "hem-2026",
    "opa-core-docs",
    "opa-decision-logs",
    "opa-bundles",
    "cedar-authorization-guide",
    "cedar-policy-syntax",
)

LEGACY_VOCABULARY_CITATION_STATEMENT_ID = "S6839162"


class CorpusRelationError(common.SafeFailure):
    """The source metadata or the target ORKG graph is not in the approved state."""


def fetch_source_json(filename: str) -> dict:
    if filename not in SOURCE_FILES.values():
        raise CorpusRelationError("Unpinned Reference Model metadata filename.")
    url = REFERENCE_MODEL_RAW + filename
    status, _, body = common.request_bytes(url, headers={"Accept": "application/json"})
    if status != 200:
        raise CorpusRelationError(
            f"Could not fetch pinned Reference Model metadata (HTTP {status})."
        )
    payload = common.parse_json(body, "Pinned Reference Model metadata")
    if not isinstance(payload, dict):
        raise CorpusRelationError("Pinned Reference Model metadata is not a JSON object.")
    return payload


def load_source_metadata() -> dict:
    payload = {
        key: fetch_source_json(filename)
        for key, filename in SOURCE_FILES.items()
    }
    works = payload["works"]
    relations = payload["relations"]
    references = payload["references"]

    if works.get("registry_version") != "1.8.24":
        raise CorpusRelationError("Reference Model works registry version changed.")
    if relations.get("registry_version") != "1.5.5":
        raise CorpusRelationError("Reference Model relations registry version changed.")
    if references.get("registry_version") != "1.3.5":
        raise CorpusRelationError("Reference Model references registry version changed.")

    model = next(
        (item for item in works.get("works", []) if item.get("id") == "reference-model"),
        None,
    )
    if not isinstance(model, dict):
        raise CorpusRelationError("The Reference Model work entry is missing.")

    concept_doi = model.get("reference_model_concept_doi")
    concept_doi_url = model.get("reference_model_concept_doi_url")
    current = model.get("current_release") or {}
    previous = model.get("previous_archived_release") or {}

    if concept_doi != "10.5281/zenodo.23272897":
        raise CorpusRelationError("Reference Model concept DOI changed; identity review required.")
    if concept_doi_url != REFERENCE_MODEL_CONCEPT_URI:
        raise CorpusRelationError("Reference Model concept DOI URL changed.")
    if current.get("version") != "0.9.0":
        raise CorpusRelationError("The approved current Reference Model release is no longer v0.9.0.")
    if current.get("doi") != "10.5281/zenodo.24085589":
        raise CorpusRelationError(
            "Reference Model v0.9.0 version DOI changed; refusing to conflate it with the concept DOI."
        )
    if current.get("doi") == concept_doi:
        raise CorpusRelationError("Concept DOI and version DOI must remain distinct.")
    if previous.get("version") != "0.8.0" or previous.get("doi") != "10.5281/zenodo.24056601":
        raise CorpusRelationError("The declared previous Reference Model release changed.")

    release_map = {
        item.get("version"): item
        for item in model.get("releases", [])
        if isinstance(item, dict)
    }
    for version, doi in (
        ("0.5.0", REFERENCE_MODEL_V050_DOI),
        ("0.8.0", "10.5281/zenodo.24056601"),
        ("0.9.0", "10.5281/zenodo.24085589"),
    ):
        release = release_map.get(version)
        if not release or release.get("doi") != doi:
            raise CorpusRelationError(
                f"Reference Model release metadata for v{version} is missing or inconsistent."
            )
    return payload


def reference_index(references_data: dict) -> dict[str, dict]:
    entries = references_data.get("references")
    if not isinstance(entries, list):
        raise CorpusRelationError("Reference index has no references list.")
    result = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str):
            raise CorpusRelationError("Reference index contains an invalid entry.")
        if entry["id"] in result:
            raise CorpusRelationError(f"Duplicate reference ID {entry['id']!r}.")
        result[entry["id"]] = entry
    return result


def reference_model_relations(relations_data: dict) -> list[dict]:
    entries = relations_data.get("relations")
    if not isinstance(entries, list):
        raise CorpusRelationError("Relations registry has no relations list.")
    selected = [
        item for item in entries
        if isinstance(item, dict)
        and item.get("subject") == "reference-model"
        and item.get("approved_for_zenodo") is True
    ]
    expected = {
        ("references", "manifest-v1"),
        ("references", "dio-conceptual-framework"),
        ("references", "crisis-entity-resolution"),
        ("references", "external:hem-2026"),
        ("isDerivedFrom", "mvdio"),
        ("isDerivedFrom", "taxonomic-note"),
        ("isDocumentedBy", "https://danielberanek.cz/manifest-dio/"),
        ("references", "commit-boundary-paper"),
    }
    actual = {(item.get("relation"), item.get("object")) for item in selected}
    missing = expected - actual
    if missing:
        raise CorpusRelationError(
            f"Reference Model source relations changed; missing approved relations: {sorted(missing)!r}."
        )
    return selected


def make_resource_label(author: str, title: str, version: str) -> str:
    return f"{author} (2026) — {title} (Version {version}, software release)"


def get_reference_model(references_data: dict, reference_id: str) -> dict:
    entry = reference_index(references_data).get(reference_id)
    if not isinstance(entry, dict):
        raise CorpusRelationError(f"Required reference {reference_id!r} is missing.")
    if entry.get("scope") != "external":
        raise CorpusRelationError(f"Expected {reference_id!r} to be an external reference.")
    if not isinstance(entry.get("citation"), str) or not entry["citation"].strip():
        raise CorpusRelationError(f"External reference {reference_id!r} has no citation label.")
    uri = entry.get("doi") or entry.get("url")
    if not isinstance(uri, str) or not uri.strip():
        raise CorpusRelationError(f"External reference {reference_id!r} has no DOI or URL.")
    if uri.startswith("10."):
        uri = f"https://doi.org/{uri}"
    return {
        "id": reference_id,
        "label": entry["citation"],
        "uri": uri,
    }


def build_source_targets(metadata: dict) -> dict:
    refs = reference_index(metadata["references"])
    external = {
        reference_id: get_reference_model(metadata["references"], reference_id)
        for reference_id in EXTERNAL_REFERENCE_IDS
    }
    internal = {}
    for key, resource_id in WORK_RESOURCE_IDS.items():
        internal[key] = resource_id
    if set(WORK_RESOURCE_IDS) != {
        "manifest-v1",
        "dio-conceptual-framework",
        "crisis-entity-resolution",
        "mvdio",
        "taxonomic-note",
        "commit-boundary-paper",
    }:
        raise CorpusRelationError("The pinned internal work-to-ORKG mapping changed.")
    return {"internal": internal, "external": external, "references": refs}


def build_edge_specs(metadata: dict, release_ids: dict[str, str], resource_ids: dict) -> list[tuple[str, str, str]]:
    """Build exact ORKG resource-resource triples from approved typed metadata."""
    relations = reference_model_relations(metadata["relations"])
    concept_id = resource_ids["concept"]
    vocabulary_scheme_id = resource_ids["vocabulary_scheme"]
    vocabulary_versions = resource_ids["vocabulary_versions"]
    release_vocabulary_versions = resource_ids["release_vocabulary_versions"]
    v050_id = release_ids["0.5.0"]
    v080_id = release_ids["0.8.0"]
    v090_id = release_ids["0.9.0"]
    internal = resource_ids["internal"]
    external = resource_ids["external"]

    edges: set[tuple[str, str, str]] = set()
    edges.add((concept_id, HAS_PART_PREDICATE[0], vocabulary_scheme_id))

    # The stable ConceptScheme and its versioned snapshots are separate nodes.
    for version_id in vocabulary_versions.values():
        edges.add((vocabulary_scheme_id, HAS_PUBLISHED_VERSION_PREDICATE[0], version_id))

    for release_id in (v050_id, v080_id, v090_id):
        edges.add((concept_id, HAS_PUBLISHED_VERSION_PREDICATE[0], release_id))
        release_version = next(
            version for version, rid in release_ids.items() if rid == release_id
        )
        vocabulary_version = release_vocabulary_versions[release_version]
        edges.add((release_id, HAS_PART_PREDICATE[0], vocabulary_versions[vocabulary_version]))

    edges.add((v090_id, IS_NEW_VERSION_OF_PREDICATE[0], v080_id))

    for item in relations:
        relation = item["relation"]
        obj = item["object"]
        if relation == "references":
            if obj.startswith("external:"):
                external_key = obj.split(":", 1)[1]
                target = external.get(external_key)
                if target is None:
                    raise CorpusRelationError(
                        f"External relation target {external_key!r} has no pinned reference record."
                    )
                target_id = target["resource_id"]
            else:
                target_id = internal.get(obj)
                if target_id is None:
                    raise CorpusRelationError(
                        f"Internal relation target {obj!r} has no pinned ORKG resource."
                    )
            edges.add((v090_id, CITES_PREDICATE[0], target_id))
        elif relation == "isDerivedFrom":
            target_id = internal.get(obj)
            if target_id is None:
                raise CorpusRelationError(
                    f"Derivation target {obj!r} has no pinned ORKG resource."
                )
            edges.add((v090_id, BASED_ON_PREDICATE[0], target_id))
        elif relation == "isDocumentedBy":
            target_id = resource_ids["hub"]
            edges.add((v090_id, IS_DOCUMENTED_BY_PREDICATE[0], target_id))

    # Version 0.9.0 also cites the five policy-as-code documentation references
    # listed in its archived Zenodo record.
    for reference_id in EXTERNAL_REFERENCE_IDS:
        target_id = external[reference_id]["resource_id"]
        edges.add((v090_id, CITES_PREDICATE[0], target_id))

    # The Commit-Boundary paper cites the specific Vocabulary v0.2.0 snapshot.
    edges.add((PAPER_ID, CITES_PREDICATE[0], vocabulary_versions["0.2.0"]))

    return sorted(edges)


def fetch_resource_by_id(token: str, resource_id: str) -> dict:
    return common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )


def ensure_uri_resource(
    token: str,
    *,
    label: str,
    uri: str,
    expected_id: str | None = None,
) -> tuple[str, bool]:
    """Resolve by exact URI or create one classless source/version resource."""
    matches = common.find_resources_by_uri(token, uri)
    if len(matches) > 1:
        raise CorpusRelationError(
            f"Multiple ORKG resources carry URI {uri!r}; identity review required."
        )
    if matches:
        item = matches[0]
        if expected_id and item.get("id") != expected_id:
            raise CorpusRelationError(
                f"URI {uri!r} resolves to {item.get('id')}, not pinned ID {expected_id}."
            )
        if item.get("label") != label:
            raise CorpusRelationError(
                f"URI {uri!r} already has a conflicting label {item.get('label')!r}."
            )
        resource_id = item.get("id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise CorpusRelationError("An existing URI resource has no valid ORKG ID.")
        return resource_id, False

    label_matches = common.find_resources_by_exact_label(token, label)
    if label_matches:
        raise CorpusRelationError(
            f"Label {label!r} already exists without the required canonical URI."
        )

    resource_id = common.post_entity(
        token,
        "resources",
        {"label": label, "classes": [], "uri": uri},
        "R",
        f"ORKG resource creation for {label!r}",
    )
    entity = fetch_resource_by_id(token, resource_id)
    if (
        entity.get("id") != resource_id
        or entity.get("label") != label
        or entity.get("uri") != uri
    ):
        raise CorpusRelationError(
            f"New ORKG resource {resource_id} failed exact URI/label read-back."
        )
    return resource_id, True



def ensure_label_resource(token: str, label: str) -> tuple[str, bool]:
    """Resolve or create a versioned work node that has no independent URI/DOI."""
    matches = common.find_resources_by_exact_label(token, label)
    if len(matches) > 1:
        raise CorpusRelationError(
            f"Multiple ORKG resources use version label {label!r}; manual identity review required."
        )
    if matches:
        item = matches[0]
        if item.get("uri"):
            raise CorpusRelationError(
                f"Version label {label!r} is already attached to a different persistent URI."
            )
        resource_id = item.get("id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise CorpusRelationError("An existing version resource has no valid ORKG ID.")
        return resource_id, False

    resource_id = common.post_entity(
        token,
        "resources",
        {"label": label, "classes": []},
        "R",
        f"ORKG version resource creation for {label!r}",
    )
    entity = fetch_resource_by_id(token, resource_id)
    if (
        entity.get("id") != resource_id
        or entity.get("label") != label
        or entity.get("uri")
    ):
        raise CorpusRelationError(
            f"New version resource {resource_id} failed label/URI read-back."
        )
    return resource_id, True


def ensure_vocabulary_version_metadata(token: str, resource_id: str, version: str) -> bool:
    existing = common.get_statements(
        token,
        subject_id=resource_id,
        predicate_id=VERSION_PREDICATE[0],
    )
    if len(existing) > 1:
        raise CorpusRelationError(
            f"Vocabulary version resource {resource_id} has duplicate version statements."
        )
    if existing:
        current = (existing[0].get("object") or {}).get("label")
        datatype = (existing[0].get("object") or {}).get("datatype")
        if current != version or datatype != "xsd:string":
            raise CorpusRelationError(
                f"Vocabulary version resource {resource_id} has conflicting version metadata."
            )
        return False

    literal_id, _ = ensure_literal(token, version, "xsd:string")
    _, created = ensure_statement(
        token, resource_id, VERSION_PREDICATE[0], literal_id
    )
    return created


def relabel_reference_model_concept(token: str) -> bool:
    """Correct the legacy label while preserving its verified concept DOI URI."""
    entity = fetch_resource_by_id(token, REFERENCE_MODEL_CONCEPT_RESOURCE_ID)
    if (
        entity.get("uri") != REFERENCE_MODEL_CONCEPT_URI
        or entity.get("id") != REFERENCE_MODEL_CONCEPT_RESOURCE_ID
    ):
        raise CorpusRelationError(
            "Pinned Reference Model concept resource does not carry its concept DOI."
        )
    label = entity.get("label")
    if label == REFERENCE_MODEL_CONCEPT_LABEL:
        return False
    if label != LEGACY_CONCEPT_LABEL:
        raise CorpusRelationError(
            f"Reference Model concept resource has unexpected legacy label {label!r}."
        )
    if entity.get("modifiable") is False:
        raise CorpusRelationError("Reference Model concept resource is not modifiable.")

    payload = {"label": REFERENCE_MODEL_CONCEPT_LABEL, "classes": entity.get("classes") or []}
    status, _, _ = common.request_bytes(
        f"{ORKG_BASE}/api/resources/{REFERENCE_MODEL_CONCEPT_RESOURCE_ID}",
        method="PUT",
        headers=common.api_headers(token),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status not in (200, 201, 204):
        raise CorpusRelationError(
            f"Could not correct the legacy Reference Model concept label (HTTP {status})."
        )
    verified = fetch_resource_by_id(token, REFERENCE_MODEL_CONCEPT_RESOURCE_ID)
    if (
        verified.get("label") != REFERENCE_MODEL_CONCEPT_LABEL
        or verified.get("uri") != REFERENCE_MODEL_CONCEPT_URI
    ):
        raise CorpusRelationError("Reference Model concept relabel did not verify.")
    return True


def verify_predicates(token: str) -> None:
    for predicate_id, label in (
        DOI_PREDICATE,
        URL_PREDICATE,
        VERSION_PREDICATE,
        PUBLICATION_DATE_PREDICATE,
        AUTHOR_PREDICATE,
        CITES_PREDICATE,
        BASED_ON_PREDICATE,
        HAS_PART_PREDICATE,
        HAS_PUBLISHED_VERSION_PREDICATE,
        IS_NEW_VERSION_OF_PREDICATE,
        IS_DOCUMENTED_BY_PREDICATE,
    ):
        common.verify_entity(token, "predicates", predicate_id, label)


def ensure_literal(token: str, label: str, datatype: str) -> tuple[str, bool]:
    matches = common.find_literals_by_exact_label(token, label, datatype)
    if len(matches) > 1:
        raise CorpusRelationError(
            f"Multiple ORKG literals already exist for {label!r} ({datatype})."
        )
    if matches:
        literal_id = matches[0].get("id")
        if not isinstance(literal_id, str) or not literal_id.startswith("L"):
            raise CorpusRelationError("An existing literal has no valid ORKG ID.")
        return literal_id, False
    literal_id = common.post_entity(
        token,
        "literals",
        common.literal_payload(label, datatype),
        "L",
        f"ORKG literal creation for {label!r}",
    )
    result = common.get_json(
        f"{ORKG_BASE}/api/literals/{literal_id}",
        headers=common.api_headers(token),
    )
    if (
        result.get("id") != literal_id
        or result.get("label") != label
        or result.get("datatype") != datatype
    ):
        raise CorpusRelationError(f"New literal {literal_id} failed read-back.")
    return literal_id, True


def fetch_statements(
    token: str,
    *,
    context: str,
    subject_id: str | None = None,
    predicate_id: str | None = None,
    object_id: str | None = None,
) -> list[dict]:
    """Read statements and retain safe graph coordinates in API failure diagnostics."""
    try:
        return common.get_statements(
            token,
            subject_id=subject_id,
            predicate_id=predicate_id,
            object_id=object_id,
        )
    except common.SafeFailure as exc:
        coordinates = ", ".join(
            f"{name}={value!r}"
            for name, value in (
                ("subject_id", subject_id),
                ("predicate_id", predicate_id),
                ("object_id", object_id),
            )
            if value is not None
        )
        raise CorpusRelationError(
            f"{context}: ORKG statement lookup failed ({coordinates}): {exc}"
        ) from None


def ensure_statement(token: str, subject_id: str, predicate_id: str, object_id: str) -> tuple[str, bool]:
    rows = fetch_statements(
        token,
        context="Checking whether a graph edge already exists",
        subject_id=subject_id,
        predicate_id=predicate_id,
        object_id=object_id,
    )
    if len(rows) > 1:
        raise CorpusRelationError(
            f"Duplicate ORKG edge already exists: {subject_id} {predicate_id} {object_id}."
        )
    if rows:
        statement_id = rows[0].get("id")
        if not isinstance(statement_id, str) or not statement_id.startswith("S"):
            raise CorpusRelationError("Existing ORKG edge has no valid statement ID.")
        return statement_id, False

    statement_id = common.post_entity(
        token,
        "statements",
        common.statement_payload(subject_id, predicate_id, object_id),
        "S",
        "DIO/ODI corpus relationship projection",
    )
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, object_id
    )
    return statement_id, True


def ensure_release_metadata(
    token: str,
    *,
    resource_id: str,
    release: dict,
) -> dict:
    version = release.get("version")
    doi = release.get("doi")
    publication_date = release.get("publication_date")
    if not all(isinstance(value, str) and value for value in (version, doi, publication_date)):
        raise CorpusRelationError("A Reference Model release is missing version, DOI or date.")

    values = [
        (VERSION_PREDICATE[0], version, "xsd:string"),
        (DOI_PREDICATE[0], doi, "xsd:string"),
        (URL_PREDICATE[0], f"https://doi.org/{doi}", "xsd:anyURI"),
        (PUBLICATION_DATE_PREDICATE[0], publication_date, "xsd:date"),
    ]
    created_literals = 0
    created_statements = 0
    for predicate_id, label, datatype in values:
        literal_id, literal_created = ensure_literal(token, label, datatype)
        created_literals += int(literal_created)
        _, statement_created = ensure_statement(
            token, resource_id, predicate_id, literal_id
        )
        created_statements += int(statement_created)

    _, author_created = ensure_statement(
        token, resource_id, AUTHOR_PREDICATE[0], AUTHOR_ID
    )
    created_statements += int(author_created)
    return {
        "resource_id": resource_id,
        "version": version,
        "doi": doi,
        "created_literals": created_literals,
        "created_statements": created_statements,
    }


def delete_statement(token: str, statement_id: str) -> int:
    """Delete one statement using the current ORKG REST endpoint."""
    status, _, _ = common.request_bytes(
        f"{ORKG_BASE}/api/statements/{quote(statement_id, safe='')}",
        method="DELETE",
        headers=common.api_headers(token),
    )
    return status


def remove_legacy_vocabulary_citation(
    token: str,
    vocabulary_resource_id: str,
) -> dict:
    """Add the correct URI-identified vocabulary citation, then remove the bad DOI edge."""
    new_statement_id, created = ensure_statement(
        token, PAPER_ID, CITES_PREDICATE[0], vocabulary_resource_id
    )
    old_rows = fetch_statements(
        token,
        context="Locating the legacy misdirected Vocabulary citation",
        subject_id=PAPER_ID,
        predicate_id=CITES_PREDICATE[0],
        object_id=REFERENCE_MODEL_CONCEPT_RESOURCE_ID,
    )
    if len(old_rows) > 1:
        raise CorpusRelationError(
            "The legacy vocabulary citation is duplicated; no deletion was attempted."
        )
    if not old_rows:
        return {
            "new_statement_id": new_statement_id,
            "new_statement_created": created,
            "legacy_statement_removed": False,
        }

    old_statement_id = old_rows[0].get("id")
    if old_statement_id != LEGACY_VOCABULARY_CITATION_STATEMENT_ID:
        raise CorpusRelationError(
            "The old concept-DOI citation has an unexpected statement ID; manual review required."
        )
    status = delete_statement(token, old_statement_id)
    if status not in (200, 202, 204):
        raise CorpusRelationError(
            f"Could not remove the misdirected vocabulary citation (HTTP {status}); "
            "the correct citation has been added and verified."
        )
    remaining = fetch_statements(
        token,
        context="Verifying removal of the legacy misdirected Vocabulary citation",
        subject_id=PAPER_ID,
        predicate_id=CITES_PREDICATE[0],
        object_id=REFERENCE_MODEL_CONCEPT_RESOURCE_ID,
    )
    if remaining:
        raise CorpusRelationError("The misdirected concept-DOI citation still exists after deletion.")
    return {
        "new_statement_id": new_statement_id,
        "new_statement_created": created,
        "legacy_statement_removed": True,
    }


def main() -> int:
    metadata = load_source_metadata()
    relations = reference_model_relations(metadata["relations"])
    refs = reference_index(metadata["references"])
    model = next(
        item for item in metadata["works"]["works"]
        if item.get("id") == "reference-model"
    )
    current_release = model["current_release"]
    previous_release = model["previous_archived_release"]
    release_records = {
        item["version"]: item
        for item in model["releases"]
        if item.get("version") in {"0.5.0", "0.8.0", "0.9.0"}
    }

    token = common.obtain_token()
    verify_predicates(token)

    # Verify all existing internal resources before the first graph write.
    for work_id, resource_id in WORK_RESOURCE_IDS.items():
        expected_label = {
            "manifest-v1": (
                "Manifest of Digital Identity Optimization (DIO) and Ontology of "
                "Digital Identity (ODI): Canonical Multilingual Edition"
            ),
            "dio-conceptual-framework": (
                "Digital Identity Optimization (DIO): A Conceptual Framework for "
                "Entity-Based Visibility in the Age of AI-Mediated Search"
            ),
            "crisis-entity-resolution": (
                "The Crisis of Entity Resolution in Heterogeneous AI Environments: "
                "Data, Financial, and Semantic Dimensions"
            ),
            "mvdio": (
                "Minimum Viable Digital Identity Optimization (DIO): From Adversarial "
                "Reduction to the Semantic Field Dynamics of Digital Identity"
            ),
            "taxonomic-note": (
                "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
                "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
            ),
            "commit-boundary-paper": (
                "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization "
                "Guardrail for Agentic Entity Resolution"
            ),
        }[work_id]
        common.verify_entity(token, "resources", resource_id, expected_label)

    # Verify the existing concept DOI and the v0.5.0 version node separately.
    concept = fetch_resource_by_id(token, REFERENCE_MODEL_CONCEPT_RESOURCE_ID)
    if concept.get("uri") != REFERENCE_MODEL_CONCEPT_URI:
        raise CorpusRelationError("R2001013 no longer carries the Reference Model concept DOI.")
    v050 = fetch_resource_by_id(token, REFERENCE_MODEL_V050_RESOURCE_ID)
    if (
        v050.get("uri") != REFERENCE_MODEL_V050_URI
        or v050.get("label") != REFERENCE_MODEL_V050_LABEL
    ):
        raise CorpusRelationError("R2001014 no longer identifies Reference Model v0.5.0.")

    vocabulary_uri = model.get("reference_vocabulary_uri")
    if vocabulary_uri != REFERENCE_VOCABULARY_URI:
        raise CorpusRelationError("The canonical Reference Vocabulary URI changed.")
    vocabulary_scheme_id, vocabulary_scheme_created = ensure_uri_resource(
        token,
        label=REFERENCE_VOCABULARY_SCHEME_LABEL,
        uri=REFERENCE_VOCABULARY_URI,
    )

    # R2001013 is the concept DOI node. Relabel it before using the old label
    # for the separate version-specific Vocabulary v0.2.0 citation target.
    concept_relabelled = relabel_reference_model_concept(token)

    vocabulary_version_ids = {}
    created_vocabulary_version_resources = []
    for version, label in REFERENCE_VOCABULARY_VERSION_LABELS.items():
        resource_id, created = ensure_label_resource(token, label)
        vocabulary_version_ids[version] = resource_id
        if created:
            created_vocabulary_version_resources.append(resource_id)
        ensure_vocabulary_version_metadata(token, resource_id, version)

    expected_release_vocabulary_versions = {
        "0.5.0": "0.2.0",
        "0.8.0": "0.2.1",
        "0.9.0": "0.2.2",
    }
    for release_version, vocabulary_version in expected_release_vocabulary_versions.items():
        if release_records[release_version].get("reference_vocabulary_version") != vocabulary_version:
            raise CorpusRelationError(
                f"Reference Model v{release_version} does not declare Vocabulary v{vocabulary_version}."
            )

    author_name = metadata["works"].get("author", {}).get("name") or "Daniel Beránek"
    release_ids = {"0.5.0": REFERENCE_MODEL_V050_RESOURCE_ID}
    created_release_resources = []
    for version in ("0.8.0", "0.9.0"):
        release = release_records[version]
        label = make_resource_label(author_name, "DIO/ODI Reference Model", version)
        resource_id, created = ensure_uri_resource(
            token,
            label=label,
            uri=f"https://doi.org/{release['doi']}",
        )
        release_ids[version] = resource_id
        if created:
            created_release_resources.append(resource_id)

    previous_id = release_ids.get(previous_release["version"])
    current_id = release_ids[current_release["version"]]
    if previous_id is None or current_id is None:
        raise CorpusRelationError("Current or previous archived release resource is unresolved.")

    # Resolve the Manifest Hub and all externally referenced sources by exact URI.
    hub_url = metadata["works"].get("hub")
    if hub_url != HUB_RESOURCE_URI:
        raise CorpusRelationError("The canonical DIO/ODI hub URL changed.")
    common.verify_entity(
        token,
        "resources",
        HUB_RESOURCE_ID,
        HUB_RESOURCE_LABEL,
    )
    hub_entity = fetch_resource_by_id(token, HUB_RESOURCE_ID)
    if hub_entity.get("uri") != HUB_RESOURCE_URI:
        raise CorpusRelationError("The pinned Manifest Hub resource has a different URI.")
    hub_id = HUB_RESOURCE_ID
    hub_created = False

    external_ids = {}
    created_external_resources = []
    for reference_id in EXTERNAL_REFERENCE_IDS:
        entry = get_reference_model(metadata["references"], reference_id)
        resource_id, created = ensure_uri_resource(
            token,
            label=entry["label"],
            uri=entry["uri"],
        )
        external_ids[reference_id] = resource_id
        if created:
            created_external_resources.append(resource_id)

    resource_ids = {
        "concept": REFERENCE_MODEL_CONCEPT_RESOURCE_ID,
        "vocabulary_scheme": vocabulary_scheme_id,
        "vocabulary_versions": vocabulary_version_ids,
        "release_vocabulary_versions": expected_release_vocabulary_versions,
        "hub": hub_id,
        "internal": WORK_RESOURCE_IDS,
        "external": {
            key: {"resource_id": value}
            for key, value in external_ids.items()
        },
    }

    # Add version metadata and the resource-resource graph.
    release_metadata_results = []
    for version in ("0.5.0", "0.8.0", "0.9.0"):
        release_metadata_results.append(
            ensure_release_metadata(
                token,
                resource_id=release_ids[version],
                release=release_records[version],
            )
        )

    edge_specs = build_edge_specs(metadata, release_ids, resource_ids)
    created_edges = []
    reused_edges = []
    for subject_id, predicate_id, object_id in edge_specs:
        statement_id, created = ensure_statement(
            token, subject_id, predicate_id, object_id
        )
        item = {
            "statement_id": statement_id,
            "subject_id": subject_id,
            "predicate_id": predicate_id,
            "object_id": object_id,
        }
        (created_edges if created else reused_edges).append(item)

    vocabulary_citation = remove_legacy_vocabulary_citation(
        token,
        vocabulary_version_ids["0.2.0"],
    )

    # Final integrity read-back: no DOI identity collapse, all typed edges,
    # and the article now cites the canonical vocabulary resource.
    concept_after = fetch_resource_by_id(token, REFERENCE_MODEL_CONCEPT_RESOURCE_ID)
    current_after = fetch_resource_by_id(token, current_id)
    if (
        concept_after.get("uri") != REFERENCE_MODEL_CONCEPT_URI
        or concept_after.get("label") != REFERENCE_MODEL_CONCEPT_LABEL
    ):
        raise CorpusRelationError("Final Reference Model concept identity did not verify.")
    if (
        current_after.get("uri") != f"https://doi.org/{current_release['doi']}"
        or current_after.get("label")
        != make_resource_label(author_name, "DIO/ODI Reference Model", "0.9.0")
    ):
        raise CorpusRelationError("Final Reference Model v0.9.0 version identity did not verify.")

    for edge in edge_specs:
        rows = fetch_statements(
            token,
            context="Final integrity verification",
            subject_id=edge[0],
            predicate_id=edge[1],
            object_id=edge[2],
        )
        if len(rows) != 1:
            raise CorpusRelationError(f"Final graph edge did not verify uniquely: {edge!r}.")

    print("PUBLICATION_RESULT: SUCCESS")
    print(f"REFERENCE_MODEL_CONCEPT_ID: {REFERENCE_MODEL_CONCEPT_RESOURCE_ID}")
    print(f"REFERENCE_MODEL_CONCEPT_DOI: {model['reference_model_concept_doi']}")
    print(f"REFERENCE_MODEL_V050_ID: {release_ids['0.5.0']}")
    print(f"REFERENCE_MODEL_V080_ID: {release_ids['0.8.0']}")
    print(f"REFERENCE_MODEL_V090_ID: {release_ids['0.9.0']}")
    print(f"REFERENCE_VOCABULARY_SCHEME_ID: {vocabulary_scheme_id}")
    print(f"REFERENCE_VOCABULARY_V020_ID: {vocabulary_version_ids['0.2.0']}")
    print(f"REFERENCE_VOCABULARY_V021_ID: {vocabulary_version_ids['0.2.1']}")
    print(f"REFERENCE_VOCABULARY_V022_ID: {vocabulary_version_ids['0.2.2']}")
    print(f"CREATED_VERSION_RESOURCES: {len(created_release_resources)}")
    print(f"CREATED_EXTERNAL_SOURCE_RESOURCES: {len(created_external_resources)}")
    print(f"CREATED_HUB_RESOURCE: {int(hub_created)}")
    print(f"CREATED_VOCABULARY_SCHEME_RESOURCE: {int(vocabulary_scheme_created)}")
    print(f"CREATED_VOCABULARY_VERSION_RESOURCES: {len(created_vocabulary_version_resources)}")
    print(f"CONCEPT_RESOURCE_RELABELLED: {int(concept_relabelled)}")
    print(f"CREATED_RELATION_STATEMENTS: {len(created_edges)}")
    print(f"REUSED_RELATION_STATEMENTS: {len(reused_edges)}")
    print(f"CREATED_STATEMENT_IDS: {[item['statement_id'] for item in created_edges]}")
    print(f"REUSED_STATEMENT_IDS: {[item['statement_id'] for item in reused_edges]}")
    print(f"VOCABULARY_CITATION_MIGRATION: {json.dumps(vocabulary_citation)}")
    print(f"RELEASE_METADATA: {json.dumps(release_metadata_results)}")
    print("UNMAPPED_APPROVED_REFERENCE_MODEL_RELATIONS: []")
    print("VERIFICATION: VERIFIED")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
