#!/usr/bin/env python3
"""Publish the DIO/ODI MCP software work and its archived releases to ORKG.

The Zenodo Concept DOI identifies the persistent software work. Each
version-specific DOI identifies one immutable archived release. The publisher
uses the existing ORKG Software class and predicates, resolves resources by
canonical DOI URI, checks all remote identities before the first write, and
verifies every created or reused statement by read-back.

The workflow is manual-only. This script never retries a write automatically.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE
AUTHOR_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"
AUTHOR_ORCID = "0009-0004-0050-0264"

SOFTWARE_CLASS_ID = "Software"
SOFTWARE_CLASS_LABEL = "Software"
SOFTWARE_CLASS_URI = "https://schema.org/SoftwareApplication"

CONCEPT_DOI = "10.5281/zenodo.24123228"
CONCEPT_DOI_URI = f"https://doi.org/{CONCEPT_DOI}"
PROJECT_LABEL = "DIO/ODI MCP (concept DOI)"
PROJECT_DESCRIPTION = (
    "Public, stateless, read-only MCP server for the DIO/ODI Reference Model, "
    "canonical vocabulary, derived Agentic Entity Resolution guardrail mappings, "
    "and live ORKG discovery. The v0.1.6 service exposes 12 tools, 7 resources "
    "and 1 prompt; it does not perform application-side authorization or mutate "
    "application state."
)

CODE_REPOSITORY_URL = "https://github.com/dan-beranek/dio-odi-mcp"
SERVICE_HOME_URL = "https://mcp.danielberanek.cz/"
MCP_ENDPOINT_URL = "https://mcp.danielberanek.cz/mcp"
API_CATALOG_URL = "https://mcp.danielberanek.cz/.well-known/api-catalog"

ZENODO_TITLE = (
    "DIO/ODI MCP: A Read-only Model Context Protocol Server for the DIO/ODI "
    "Reference Model and Agentic Entity Resolution Guardrail Mappings"
)

RELEASES = (
    {
        "version": "0.1.1",
        "record_id": 24123229,
        "doi": "10.5281/zenodo.24123229",
        "publication_date": "2026-11-11",
    },
    {
        "version": "0.1.5",
        "record_id": 24883911,
        "doi": "10.5281/zenodo.24883911",
        "publication_date": "2026-12-06",
    },
    {
        "version": "0.1.6",
        "record_id": 25073686,
        "doi": "10.5281/zenodo.25073686",
        "publication_date": "2026-12-10",
    },
)

REFERENCE_MODEL_ID = "R2001055"
REFERENCE_MODEL_LABEL = (
    "Daniel Beránek (2026) — DIO/ODI Reference Model "
    "(Version 0.9.0, software release)"
)
REFERENCE_MODEL_DOI_URI = "https://doi.org/10.5281/zenodo.24085589"

REFERENCE_VOCABULARY_ID = "R2001050"
REFERENCE_VOCABULARY_LABEL = "DIO/ODI Reference Vocabulary (SKOS ConceptScheme)"
REFERENCE_VOCABULARY_URI = "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary"

AGENTIC_ER_MAPPING_ID = "R2001010"
AGENTIC_ER_MAPPING_LABEL = (
    "DIO/ODI-Informed Agentic Entity Resolution: Commit-Boundary Architecture Mapping"
)
AGENTIC_ER_MAPPING_URI = (
    "https://vocab.danielberanek.cz/mappings/agentic-er-architecture/"
)

TAXONOMY_NOTE_ID = "R2000524"
TAXONOMY_NOTE_LABEL = (
    "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
    "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
)

COMMIT_BOUNDARY_PAPER_ID = "R2001008"
COMMIT_BOUNDARY_PAPER_LABEL = (
    "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization "
    "Guardrail for Agentic Entity Resolution"
)

# Predicates already present in the public ORKG vocabulary. Their IDs and labels
# are checked at runtime before the publisher is allowed to write.
DOI_PREDICATE = ("P26", "doi")
URL_PREDICATE = ("url", "url")
CODE_REPOSITORY_PREDICATE = ("P49000", "code repository")
DESCRIPTION_PREDICATE = ("description", "description")
VERSION_PREDICATE = ("SCHEMAORG:version", "version")
PUBLICATION_DATE_PREDICATE = ("wikidata:P577", "publication date")
AUTHOR_PREDICATE = ("wikidata:P50", "author")
HAS_PUBLISHED_VERSION_PREDICATE = ("hasPublishedVersion", "has published version")
IS_NEW_VERSION_OF_PREDICATE = ("P184097", "isNewVersionOf")
IS_SUPPLEMENT_TO_PREDICATE = ("P184113", "isSupplementTo")
CITES_PREDICATE = ("P121000", "Cites")
RELATED_TO_PREDICATE = ("P15001", "related to")

WRITE_STARTED = False


class MCPSoftwarePublicationError(common.SafeFailure):
    """The source metadata or target ORKG graph is not in the approved state."""


def fail(message: str) -> None:
    raise MCPSoftwarePublicationError(message)


def release_label(release: dict) -> str:
    version = release.get("version")
    if version not in {item["version"] for item in RELEASES}:
        fail(f"Unapproved MCP software release version: {version!r}.")
    return (
        f"Daniel Beránek (2026) — DIO/ODI MCP "
        f"(Version {version}, software release)"
    )


def validate_zenodo_record(record: dict, release: dict) -> dict:
    """Validate an archived Zenodo version against pinned release identity."""
    metadata = record.get("metadata") or {}
    resource_type = metadata.get("resource_type") or {}
    creators = metadata.get("creators") or []

    expected_id = release["record_id"]
    expected_doi = release["doi"]
    expected_version = release["version"]
    expected_date = release["publication_date"]

    if record.get("id") != expected_id:
        fail(f"Zenodo record ID did not match the pinned v{expected_version} record.")
    if record.get("status") != "published":
        fail(f"Zenodo v{expected_version} record is not published.")
    if record.get("doi") != expected_doi or metadata.get("doi") != expected_doi:
        fail(f"Zenodo DOI did not match the pinned v{expected_version} version DOI.")
    if record.get("conceptdoi") != CONCEPT_DOI:
        fail(f"Zenodo v{expected_version} belongs to a different Concept DOI.")
    if str(record.get("conceptrecid")) != "24123228":
        fail(f"Zenodo v{expected_version} has an unexpected concept record ID.")
    if metadata.get("title") != ZENODO_TITLE:
        fail(f"Zenodo title changed for the v{expected_version} release.")
    if metadata.get("version") != expected_version:
        fail(f"Zenodo version metadata changed for the v{expected_version} release.")
    if metadata.get("publication_date") != expected_date:
        fail(f"Zenodo publication date changed for the v{expected_version} release.")
    if resource_type.get("type") != "software":
        fail(f"Zenodo no longer identifies v{expected_version} as Software.")
    if not any(
        isinstance(creator, dict)
        and (creator.get("orcid") or "").rstrip("/").rsplit("/", 1)[-1] == AUTHOR_ORCID
        for creator in creators
    ):
        fail(f"Expected ORCID was not found in Zenodo v{expected_version} creators.")

    return {
        "record_id": expected_id,
        "version": expected_version,
        "doi": expected_doi,
        "publication_date": expected_date,
        "concept_doi": CONCEPT_DOI,
        "resource_type": resource_type.get("type"),
    }


def verify_zenodo_record(release: dict) -> dict:
    record = common.get_json(
        f"https://zenodo.org/api/records/{release['record_id']}",
        headers={"Accept": "application/json"},
    )
    return validate_zenodo_record(record, release)


def verify_zenodo_releases() -> list[dict]:
    return [verify_zenodo_record(release) for release in RELEASES]


def verify_predicates(token: str) -> None:
    common.verify_entity(
        token,
        "classes",
        SOFTWARE_CLASS_ID,
        SOFTWARE_CLASS_LABEL,
    )
    software_class = common.get_json(
        f"{ORKG_BASE}/api/classes/{SOFTWARE_CLASS_ID}",
        headers=common.api_headers(token),
    )
    if software_class.get("uri") != SOFTWARE_CLASS_URI:
        fail("ORKG Software class URI changed; manual review is required.")

    for predicate_id, label in (
        DOI_PREDICATE,
        URL_PREDICATE,
        CODE_REPOSITORY_PREDICATE,
        DESCRIPTION_PREDICATE,
        VERSION_PREDICATE,
        PUBLICATION_DATE_PREDICATE,
        AUTHOR_PREDICATE,
        HAS_PUBLISHED_VERSION_PREDICATE,
        IS_NEW_VERSION_OF_PREDICATE,
        IS_SUPPLEMENT_TO_PREDICATE,
        CITES_PREDICATE,
        RELATED_TO_PREDICATE,
    ):
        common.verify_entity(token, "predicates", predicate_id, label)


def fetch_resource(token: str, resource_id: str) -> dict:
    return common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )


def verify_target_resources(token: str) -> None:
    # The Reference Model v0.9.0 release record is intentionally classless in
    # ORKG. Do not silently add Software or another class to that existing node.
    common.verify_entity(
        token,
        "resources",
        REFERENCE_MODEL_ID,
        REFERENCE_MODEL_LABEL,
    )
    reference_model = fetch_resource(token, REFERENCE_MODEL_ID)
    if (
        reference_model.get("uri") != REFERENCE_MODEL_DOI_URI
        or reference_model.get("classes") != []
    ):
        fail("Pinned Reference Model v0.9.0 identity or class state changed.")

    common.verify_entity(
        token,
        "resources",
        REFERENCE_VOCABULARY_ID,
        REFERENCE_VOCABULARY_LABEL,
    )
    vocabulary = fetch_resource(token, REFERENCE_VOCABULARY_ID)
    if (
        vocabulary.get("uri") != REFERENCE_VOCABULARY_URI
        or vocabulary.get("classes") != []
    ):
        fail("Pinned Reference Vocabulary identity or class state changed.")

    common.verify_entity(
        token,
        "resources",
        AGENTIC_ER_MAPPING_ID,
        AGENTIC_ER_MAPPING_LABEL,
        expected_class="CreativeWork",
    )
    mapping = fetch_resource(token, AGENTIC_ER_MAPPING_ID)
    if (
        mapping.get("uri") != AGENTIC_ER_MAPPING_URI
        or mapping.get("classes") != ["CreativeWork"]
    ):
        fail("Pinned Agentic ER mapping identity or class state changed.")

    common.verify_entity(
        token,
        "resources",
        TAXONOMY_NOTE_ID,
        TAXONOMY_NOTE_LABEL,
        expected_class="Paper",
    )
    common.verify_entity(
        token,
        "resources",
        COMMIT_BOUNDARY_PAPER_ID,
        COMMIT_BOUNDARY_PAPER_LABEL,
        expected_class="Paper",
    )
    common.verify_entity(
        token,
        "resources",
        AUTHOR_ID,
        AUTHOR_LABEL,
        expected_class="Author",
    )


def check_resource_identity(
    item: dict,
    *,
    label: str,
    uri: str,
    resource_id: str | None = None,
) -> str:
    found_id = item.get("id")
    if not isinstance(found_id, str) or not found_id.startswith("R"):
        fail(f"ORKG resource for {label!r} has no valid resource ID.")
    if resource_id and found_id != resource_id:
        fail(f"Canonical URI for {label!r} resolved to an unexpected ORKG ID.")
    if item.get("label") != label:
        fail(
            f"Canonical URI for {label!r} is already attached to "
            f"conflicting label {item.get('label')!r}."
        )
    if item.get("uri") != uri:
        fail(f"ORKG resource {found_id} has a missing or conflicting canonical URI.")
    if SOFTWARE_CLASS_ID not in (item.get("classes") or []):
        fail(f"ORKG resource {found_id} is not typed as Software.")
    return found_id


def resolve_software_resource(
    token: str,
    *,
    label: str,
    uri: str,
) -> dict | None:
    """Resolve a Software work/release by canonical DOI URI, never by label alone."""
    uri_matches = common.find_resources_by_uri(token, uri)
    if len(uri_matches) > 1:
        fail(f"Multiple ORKG resources carry canonical DOI URI {uri!r}.")

    label_matches = common.find_resources_by_exact_label(token, label)
    if uri_matches:
        resolved_id = check_resource_identity(
            uri_matches[0],
            label=label,
            uri=uri,
        )
        if any(item.get("id") != resolved_id for item in label_matches):
            fail(
                f"Additional ORKG resources use the exact label {label!r}; "
                "manual identity resolution is required."
            )
        return uri_matches[0]

    if label_matches:
        fail(
            f"ORKG resource label {label!r} already exists without the required "
            "canonical DOI URI; manual identity resolution is required."
        )
    return None


def create_software_resource(
    token: str,
    *,
    label: str,
    uri: str,
) -> str:
    global WRITE_STARTED
    WRITE_STARTED = True
    resource_id = common.post_entity(
        token,
        "resources",
        common.resource_payload(label, SOFTWARE_CLASS_ID, uri),
        "R",
        f"ORKG Software resource creation for {label!r}",
    )
    item = fetch_resource(token, resource_id)
    check_resource_identity(item, label=label, uri=uri, resource_id=resource_id)
    return resource_id


def object_key_from_statement(statement: dict) -> tuple:
    obj = statement.get("object") or {}
    object_id = obj.get("id")
    if isinstance(object_id, str) and object_id.startswith("R"):
        return ("resource", object_id)
    return ("literal", obj.get("label"), obj.get("datatype"))


def fetch_property_statements(
    token: str,
    *,
    subject_id: str,
    predicate_id: str,
) -> list[dict]:
    try:
        rows = common.get_statements(
            token,
            subject_id=subject_id,
            predicate_id=predicate_id,
        )
    except common.SafeFailure as exc:
        raise MCPSoftwarePublicationError(
            "ORKG property lookup failed for "
            f"subject_id={subject_id!r}, predicate_id={predicate_id!r}: {exc}"
        ) from None
    if len(rows) >= 100:
        fail(
            f"ORKG property lookup for {subject_id} {predicate_id} reached "
            "the 100-row safety bound; refusing an incomplete preflight."
        )
    return rows


def expected_object_keys(specs: list[dict]) -> set[tuple]:
    result = set()
    for spec in specs:
        if "resource_id" in spec:
            result.add(("resource", spec["resource_id"]))
        else:
            result.add(("literal", spec["label"], spec["datatype"]))
    return result


def assert_property_state(
    token: str,
    *,
    subject_id: str,
    predicate_id: str,
    specs: list[dict],
    allow_multiple: bool = False,
    require_complete: bool = False,
) -> None:
    rows = fetch_property_statements(
        token,
        subject_id=subject_id,
        predicate_id=predicate_id,
    )
    expected = expected_object_keys(specs)
    actual = [object_key_from_statement(row) for row in rows]

    if not allow_multiple and len(actual) > 1:
        fail(
            f"ORKG property {subject_id} {predicate_id} has multiple values; "
            "manual reconciliation is required."
        )
    if len(actual) != len(set(actual)):
        fail(f"ORKG property {subject_id} {predicate_id} contains duplicate values.")
    unexpected = set(actual) - expected
    if unexpected:
        fail(
            f"ORKG property {subject_id} {predicate_id} contains conflicting "
            f"values: {sorted(unexpected)!r}."
        )
    if require_complete and set(actual) != expected:
        missing = expected - set(actual)
        fail(
            f"ORKG property {subject_id} {predicate_id} is incomplete: "
            f"missing {sorted(missing)!r}."
        )


def project_metadata_specs() -> list[dict]:
    return [
        {
            "predicate_id": DOI_PREDICATE[0],
            "objects": [{"label": CONCEPT_DOI, "datatype": "xsd:string"}],
            "allow_multiple": False,
        },
        {
            "predicate_id": CODE_REPOSITORY_PREDICATE[0],
            "objects": [{"label": CODE_REPOSITORY_URL, "datatype": "xsd:anyURI"}],
            "allow_multiple": False,
        },
        {
            "predicate_id": URL_PREDICATE[0],
            "objects": [
                {"label": SERVICE_HOME_URL, "datatype": "xsd:anyURI"},
                {"label": MCP_ENDPOINT_URL, "datatype": "xsd:anyURI"},
                {"label": API_CATALOG_URL, "datatype": "xsd:anyURI"},
            ],
            "allow_multiple": True,
        },
        {
            "predicate_id": DESCRIPTION_PREDICATE[0],
            "objects": [{"label": PROJECT_DESCRIPTION, "datatype": "xsd:string"}],
            "allow_multiple": False,
        },
        {
            "predicate_id": AUTHOR_PREDICATE[0],
            "objects": [{"resource_id": AUTHOR_ID}],
            "allow_multiple": False,
        },
    ]


def release_metadata_specs(release: dict) -> list[dict]:
    return [
        {
            "predicate_id": VERSION_PREDICATE[0],
            "objects": [{"label": release["version"], "datatype": "xsd:string"}],
            "allow_multiple": False,
        },
        {
            "predicate_id": DOI_PREDICATE[0],
            "objects": [{"label": release["doi"], "datatype": "xsd:string"}],
            "allow_multiple": False,
        },
        {
            "predicate_id": URL_PREDICATE[0],
            "objects": [{
                "label": f"https://doi.org/{release['doi']}",
                "datatype": "xsd:anyURI",
            }],
            "allow_multiple": False,
        },
        {
            "predicate_id": PUBLICATION_DATE_PREDICATE[0],
            "objects": [{
                "label": release["publication_date"],
                "datatype": "xsd:date",
            }],
            "allow_multiple": False,
        },
        {
            "predicate_id": AUTHOR_PREDICATE[0],
            "objects": [{"resource_id": AUTHOR_ID}],
            "allow_multiple": False,
        },
    ]


def all_literal_specs() -> list[tuple[str, str]]:
    result: set[tuple[str, str]] = set()
    for spec in project_metadata_specs():
        for obj in spec["objects"]:
            result.add((obj["label"], obj["datatype"]))
    for release in RELEASES:
        for spec in release_metadata_specs(release):
            for obj in spec["objects"]:
                if "label" in obj:
                    result.add((obj["label"], obj["datatype"]))
    return sorted(result)


def preflight_literals(token: str) -> dict[tuple[str, str], str | None]:
    """Resolve all required literals before the first graph write."""
    resolved = {}
    for label, datatype in all_literal_specs():
        matches = common.find_literals_by_exact_label(token, label, datatype)
        if len(matches) > 1:
            fail(f"Multiple ORKG literals already exist for {label!r} ({datatype}).")
        if matches:
            literal_id = matches[0].get("id")
            if not isinstance(literal_id, str) or not literal_id.startswith("L"):
                fail(f"Existing ORKG literal for {label!r} has no valid ID.")
            resolved[(label, datatype)] = literal_id
        else:
            resolved[(label, datatype)] = None
    return resolved


def preflight_metadata_state(
    token: str,
    *,
    project_id: str | None,
    release_ids: dict[str, str | None],
) -> None:
    if project_id:
        for spec in project_metadata_specs():
            assert_property_state(
                token,
                subject_id=project_id,
                predicate_id=spec["predicate_id"],
                specs=spec["objects"],
                allow_multiple=spec["allow_multiple"],
            )
    for release in RELEASES:
        resource_id = release_ids.get(release["version"])
        if not resource_id:
            continue
        for spec in release_metadata_specs(release):
            assert_property_state(
                token,
                subject_id=resource_id,
                predicate_id=spec["predicate_id"],
                specs=spec["objects"],
                allow_multiple=spec["allow_multiple"],
            )


def graph_edges(resource_ids: dict) -> list[tuple[str, str, str]]:
    project_id = resource_ids["project"]
    releases = resource_ids["releases"]
    edges = set()

    for release in RELEASES:
        release_id = releases[release["version"]]
        edges.add((
            project_id,
            HAS_PUBLISHED_VERSION_PREDICATE[0],
            release_id,
        ))
        edges.add((
            release_id,
            IS_SUPPLEMENT_TO_PREDICATE[0],
            REFERENCE_MODEL_ID,
        ))
        # These are the three scholarly works explicitly cited in the
        # versioned Zenodo records; generic MCP protocol/search records are
        # deliberately not adopted as identities for this software server.
        for target_id in (
            REFERENCE_MODEL_ID,
            TAXONOMY_NOTE_ID,
            COMMIT_BOUNDARY_PAPER_ID,
        ):
            edges.add((release_id, CITES_PREDICATE[0], target_id))

    edges.add((
        releases["0.1.5"],
        IS_NEW_VERSION_OF_PREDICATE[0],
        releases["0.1.1"],
    ))
    edges.add((
        releases["0.1.6"],
        IS_NEW_VERSION_OF_PREDICATE[0],
        releases["0.1.5"],
    ))
    # v0.1.6 exposes these two canonical data resources directly through MCP.
    # Earlier archived releases are not retroactively assigned these links.
    for target_id in (REFERENCE_VOCABULARY_ID, AGENTIC_ER_MAPPING_ID):
        edges.add((
            releases["0.1.6"],
            RELATED_TO_PREDICATE[0],
            target_id,
        ))
    return sorted(edges)


def fetch_exact_edge(
    token: str,
    subject_id: str,
    predicate_id: str,
    object_id: str,
) -> list[dict]:
    try:
        rows = common.get_statements(
            token,
            subject_id=subject_id,
            predicate_id=predicate_id,
            object_id=object_id,
        )
    except common.SafeFailure as exc:
        raise MCPSoftwarePublicationError(
            "ORKG statement lookup failed for "
            f"subject_id={subject_id!r}, predicate_id={predicate_id!r}, "
            f"object_id={object_id!r}: {exc}"
        ) from None
    return rows


def preflight_edges(
    token: str,
    edges: list[tuple[str, str, str]],
    resolved_ids: set[str],
) -> None:
    known_targets = {
        AUTHOR_ID,
        REFERENCE_MODEL_ID,
        TAXONOMY_NOTE_ID,
        COMMIT_BOUNDARY_PAPER_ID,
        REFERENCE_VOCABULARY_ID,
        AGENTIC_ER_MAPPING_ID,
    }
    for subject_id, predicate_id, object_id in edges:
        # Only query an edge if both endpoints already exist. A missing
        # project/release will be created after the complete preflight.
        if subject_id not in resolved_ids:
            continue
        if object_id not in resolved_ids and object_id not in known_targets:
            continue
        rows = fetch_exact_edge(token, subject_id, predicate_id, object_id)
        if len(rows) > 1:
            fail(
                f"Duplicate ORKG graph edge exists: "
                f"{subject_id} {predicate_id} {object_id}."
            )


def ensure_literal(
    token: str,
    label: str,
    datatype: str,
) -> tuple[str, bool]:
    global WRITE_STARTED
    matches = common.find_literals_by_exact_label(token, label, datatype)
    if len(matches) > 1:
        fail(f"Multiple ORKG literals already exist for {label!r} ({datatype}).")
    if matches:
        literal_id = matches[0].get("id")
        if not isinstance(literal_id, str) or not literal_id.startswith("L"):
            fail(f"Existing ORKG literal for {label!r} has no valid ID.")
        return literal_id, False

    WRITE_STARTED = True
    literal_id = common.post_entity(
        token,
        "literals",
        common.literal_payload(label, datatype),
        "L",
        f"ORKG literal creation for {label!r}",
    )
    literal = common.get_json(
        f"{ORKG_BASE}/api/literals/{literal_id}",
        headers=common.api_headers(token),
    )
    if (
        literal.get("id") != literal_id
        or literal.get("label") != label
        or literal.get("datatype") != datatype
    ):
        fail(f"New ORKG literal {literal_id} failed read-back.")
    return literal_id, True


def ensure_statement(
    token: str,
    subject_id: str,
    predicate_id: str,
    object_id: str,
) -> tuple[str, bool]:
    global WRITE_STARTED
    rows = fetch_exact_edge(token, subject_id, predicate_id, object_id)
    if len(rows) > 1:
        fail(
            f"Duplicate ORKG edge exists: {subject_id} {predicate_id} {object_id}."
        )
    if rows:
        statement_id = rows[0].get("id")
        if not isinstance(statement_id, str) or not statement_id.startswith("S"):
            fail("Existing ORKG edge has no valid statement ID.")
        return statement_id, False

    WRITE_STARTED = True
    statement_id = common.post_entity(
        token,
        "statements",
        common.statement_payload(subject_id, predicate_id, object_id),
        "S",
        "DIO/ODI MCP software publication graph",
    )
    common.verify_statement(
        token,
        statement_id,
        subject_id,
        predicate_id,
        object_id,
    )
    return statement_id, True


def ensure_metadata(
    token: str,
    *,
    resource_id: str,
    specs: list[dict],
) -> tuple[int, int]:
    created_literals = 0
    created_statements = 0
    for spec in specs:
        predicate_id = spec["predicate_id"]
        for obj in spec["objects"]:
            if "resource_id" in obj:
                object_id = obj["resource_id"]
            else:
                object_id, literal_created = ensure_literal(
                    token,
                    obj["label"],
                    obj["datatype"],
                )
                created_literals += int(literal_created)
            _, statement_created = ensure_statement(
                token,
                resource_id,
                predicate_id,
                object_id,
            )
            created_statements += int(statement_created)
    return created_literals, created_statements


def verify_resource_final(
    token: str,
    *,
    resource_id: str,
    label: str,
    uri: str,
) -> None:
    item = fetch_resource(token, resource_id)
    check_resource_identity(
        item,
        label=label,
        uri=uri,
        resource_id=resource_id,
    )


def verify_final_metadata(
    token: str,
    *,
    resource_id: str,
    specs: list[dict],
) -> None:
    for spec in specs:
        assert_property_state(
            token,
            subject_id=resource_id,
            predicate_id=spec["predicate_id"],
            specs=spec["objects"],
            allow_multiple=spec["allow_multiple"],
            require_complete=True,
        )


def main() -> int:
    global WRITE_STARTED
    WRITE_STARTED = False

    zenodo_records = verify_zenodo_releases()
    token = common.obtain_token()
    verify_predicates(token)
    verify_target_resources(token)

    # Resolve all possible pre-existing software resources before creating
    # anything. DOI URI, title, and class must all agree.
    project = resolve_software_resource(
        token,
        label=PROJECT_LABEL,
        uri=CONCEPT_DOI_URI,
    )
    releases = {}
    for release in RELEASES:
        releases[release["version"]] = resolve_software_resource(
            token,
            label=release_label(release),
            uri=f"https://doi.org/{release['doi']}",
        )

    preflight_literals(token)
    release_ids = {
        version: item.get("id") if item else None
        for version, item in releases.items()
    }
    project_id = project.get("id") if project else None
    preflight_metadata_state(
        token,
        project_id=project_id,
        release_ids=release_ids,
    )

    preflight_resource_ids = {
        resource_id
        for resource_id in [project_id, *release_ids.values()]
        if resource_id
    } | {
        AUTHOR_ID,
        REFERENCE_MODEL_ID,
        TAXONOMY_NOTE_ID,
        COMMIT_BOUNDARY_PAPER_ID,
    }
    provisional_ids = {
        "project": project_id or "R_PENDING_PROJECT",
        "releases": {
            version: release_ids[version] or f"R_PENDING_{version.replace('.', '_')}"
            for version in release_ids
        },
    }
    # Check every relationship that can already be resolved without writes.
    provisional_edges = graph_edges(provisional_ids)
    preflight_edges(token, provisional_edges, preflight_resource_ids)

    print("PREFLIGHT_RESULT: VERIFIED")
    print(f"ZENODO_RELEASES_VERIFIED: {len(zenodo_records)}")
    print(f"EXISTING_PROJECT_RESOURCE: {project_id or 'NONE'}")
    print(f"EXISTING_RELEASE_RESOURCES: {sum(bool(value) for value in release_ids.values())}/3")

    # All source records, predicates, graph targets, existing software identities,
    # literal identities, and existing property states have now been checked.
    if project:
        project_id = project["id"]
    else:
        project_id = create_software_resource(
            token,
            label=PROJECT_LABEL,
            uri=CONCEPT_DOI_URI,
        )

    release_resource_ids = {}
    created_release_resources = []
    for release in RELEASES:
        version = release["version"]
        existing = releases[version]
        if existing:
            resource_id = existing["id"]
        else:
            resource_id = create_software_resource(
                token,
                label=release_label(release),
                uri=f"https://doi.org/{release['doi']}",
            )
            created_release_resources.append(resource_id)
        release_resource_ids[version] = resource_id

    project_literal_count, project_statement_count = ensure_metadata(
        token,
        resource_id=project_id,
        specs=project_metadata_specs(),
    )

    release_literal_count = 0
    release_statement_count = 0
    for release in RELEASES:
        literals_created, statements_created = ensure_metadata(
            token,
            resource_id=release_resource_ids[release["version"]],
            specs=release_metadata_specs(release),
        )
        release_literal_count += literals_created
        release_statement_count += statements_created

    resource_ids = {
        "project": project_id,
        "releases": release_resource_ids,
    }
    edges = graph_edges(resource_ids)
    created_edges = []
    reused_edges = []
    for subject_id, predicate_id, object_id in edges:
        statement_id, created = ensure_statement(
            token,
            subject_id,
            predicate_id,
            object_id,
        )
        edge = {
            "statement_id": statement_id,
            "subject_id": subject_id,
            "predicate_id": predicate_id,
            "object_id": object_id,
        }
        (created_edges if created else reused_edges).append(edge)

    verify_resource_final(
        token,
        resource_id=project_id,
        label=PROJECT_LABEL,
        uri=CONCEPT_DOI_URI,
    )
    verify_final_metadata(
        token,
        resource_id=project_id,
        specs=project_metadata_specs(),
    )
    for release in RELEASES:
        resource_id = release_resource_ids[release["version"]]
        verify_resource_final(
            token,
            resource_id=resource_id,
            label=release_label(release),
            uri=f"https://doi.org/{release['doi']}",
        )
        verify_final_metadata(
            token,
            resource_id=resource_id,
            specs=release_metadata_specs(release),
        )

    for subject_id, predicate_id, object_id in edges:
        rows = fetch_exact_edge(token, subject_id, predicate_id, object_id)
        if len(rows) != 1:
            fail(
                f"Final graph edge did not verify uniquely: "
                f"{subject_id} {predicate_id} {object_id}."
            )

    print("PUBLICATION_RESULT: SUCCESS")
    print(f"MCP_SOFTWARE_PROJECT_ID: {project_id}")
    print(f"MCP_SOFTWARE_CONCEPT_DOI: {CONCEPT_DOI}")
    for release in RELEASES:
        version = release["version"]
        print(f"MCP_SOFTWARE_V{version.replace('.', '')}_ID: {release_resource_ids[version]}")
        print(f"MCP_SOFTWARE_V{version.replace('.', '')}_DOI: {release['doi']}")
    print(f"CREATED_RELEASE_RESOURCES: {len(created_release_resources)}")
    print(f"CREATED_PROJECT_LITERALS: {project_literal_count}")
    print(f"CREATED_PROJECT_METADATA_STATEMENTS: {project_statement_count}")
    print(f"CREATED_RELEASE_LITERALS: {release_literal_count}")
    print(f"CREATED_RELEASE_METADATA_STATEMENTS: {release_statement_count}")
    print(f"CREATED_GRAPH_STATEMENTS: {len(created_edges)}")
    print(f"REUSED_GRAPH_STATEMENTS: {len(reused_edges)}")
    print(f"CREATED_STATEMENT_IDS: {[item['statement_id'] for item in created_edges]}")
    print(f"REUSED_STATEMENT_IDS: {[item['statement_id'] for item in reused_edges]}")
    print("GRAPH_EDGE_COUNT_EXPECTED: 19")
    print("VERIFICATION: VERIFIED")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if WRITE_STARTED:
            print(
                "IMPORTANT: A write may have reached ORKG. Inspect the software "
                "work and release nodes before retrying. The publisher is "
                "idempotent and does not retry writes automatically.",
                file=sys.stderr,
            )
        raise SystemExit(1)
    except Exception as exc:
        print(
            "PUBLICATION_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted.",
            file=sys.stderr,
        )
        if WRITE_STARTED:
            print(
                "IMPORTANT: A write may have reached ORKG. Inspect the software "
                "work and release nodes before retrying.",
                file=sys.stderr,
            )
        raise SystemExit(1)
