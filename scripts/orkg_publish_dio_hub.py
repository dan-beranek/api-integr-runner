#!/usr/bin/env python3
"""Enrich the canonical DIO concept node and connect the DIO/ODI corpus.

The publisher reuses the existing theoretical-framework resource R2000441.
It does not create a duplicate DIO identity, change resource classes or alter
existing publication/version/taxonomy relations. All production writes are
manual-workflow-only, preflighted, idempotent and verified by read-back.
"""
from __future__ import annotations

import json
import sys

import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE
WRITE_STARTED = False

DIO_ID = "R2000441"
DIO_LABEL = "Digital Identity Optimization (DIO)"
DIO_URI = "https://doi.org/10.5281/zenodo.21839422"
DIO_CLASS_ID = "C123080"
DIO_CLASS_LABEL = "theoretical framework"

AUTHOR_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"

DESCRIPTION = (
    "Digital Identity Optimization (DIO) is an author-developed framework for "
    "improving how digital entities are represented, recognized, connected, and "
    "interpreted across people, search engines, AI systems, and data systems. "
    "It treats the entity rather than an individual page as the object of "
    "optimization and addresses consistency, attribution, relationships, "
    "provenance, and reconstructability across distributed representations. "
    "DIO is the applied optimization framework within the broader DIO/ODI body "
    "of work; the Ontology of Digital Identity (ODI) provides the related "
    "theoretical, research, and knowledge-infrastructure layer."
)

# The vocabulary portal is the canonical scholarly and machine-readable
# reference entry point for the central DIO concept.
DIO_URLS = ("https://vocab.danielberanek.cz/",)

# These two earlier hub links are intentionally retired. Their ORKG statements
# are deleted only after the canonical URL statement has been ensured.
RETIRED_DIO_URLS = (
    "https://concept.danielberanek.cz/",
    "https://danielberanek.cz/manifest-dio/",
)

DESCRIPTION_PREDICATE = ("description", "description")
URL_PREDICATE = ("url", "url")
AUTHOR_PREDICATE = ("wikidata:P50", "author")
RELATED_TO_PREDICATE = ("P15001", "related to")

# Resource identity is pinned by ID, label, exact class set and canonical URI.
# Classless resources remain classless; no type repair is attempted here.
RELATED_RESOURCES = (
    {
        "id": "R2000437",
        "label": (
            "Digital Identity Optimization (DIO): A Conceptual Framework for "
            "Entity-Based Visibility in the Age of AI-Mediated Search"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2000442",
        "label": (
            "Manifest of Digital Identity Optimization (DIO) and Ontology of "
            "Digital Identity (ODI): Canonical Multilingual Edition"
        ),
        "classes": ["Dataset"],
        "uri": None,
    },
    {
        "id": "R2000480",
        "label": "Beránek (2026) — DIO and ODI Manifesto: Nodal Point of Language Projections",
        "classes": [],
        "uri": "https://danielberanek.cz/manifest-dio/",
    },
    {
        "id": "R2000463",
        "label": (
            "The Crisis of Entity Resolution in Heterogeneous AI Environments: "
            "Data, Financial, and Semantic Dimensions"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2000482",
        "label": (
            "Minimum Viable Digital Identity Optimization (DIO): From Adversarial "
            "Reduction to the Semantic Field Dynamics of Digital Identity"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2000524",
        "label": (
            "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
            "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2000526",
        "label": "Reconstruction Failure Mode",
        "classes": ["C139003"],
        "uri": "https://vocab.danielberanek.cz/dio-odi/#ReconstructionFailureMode",
    },
    {
        "id": "R2001008",
        "label": (
            "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization "
            "Guardrail for Agentic Entity Resolution"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2001010",
        "label": (
            "DIO/ODI-Informed Agentic Entity Resolution: Commit-Boundary "
            "Architecture Mapping"
        ),
        "classes": ["CreativeWork"],
        "uri": "https://vocab.danielberanek.cz/mappings/agentic-er-architecture/",
    },
    {
        "id": "R2001013",
        "label": "DIO/ODI Reference Model (concept DOI)",
        "classes": [],
        "uri": "https://doi.org/10.5281/zenodo.23272897",
    },
    {
        "id": "R2001014",
        "label": (
            "Beránek (2026) — DIO/ODI Reference Model "
            "(Version 0.5.0, software release)"
        ),
        "classes": [],
        "uri": "https://doi.org/10.5281/zenodo.23643845",
    },
    {
        "id": "R2001050",
        "label": "DIO/ODI Reference Vocabulary (SKOS ConceptScheme)",
        "classes": [],
        "uri": "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary",
    },
    {
        "id": "R2001055",
        "label": (
            "Daniel Beránek (2026) — DIO/ODI Reference Model "
            "(Version 0.9.0, software release)"
        ),
        "classes": [],
        "uri": "https://doi.org/10.5281/zenodo.24085589",
    },
    {
        "id": "R2001062",
        "label": "DIO/ODI MCP (concept DOI)",
        "classes": ["Software"],
        "uri": "https://doi.org/10.5281/zenodo.24123228",
    },
    {
        "id": "R2001063",
        "label": "Daniel Beránek (2026) — DIO/ODI MCP (Version 0.1.1, software release)",
        "classes": ["Software"],
        "uri": "https://doi.org/10.5281/zenodo.24123229",
    },
    {
        "id": "R2001064",
        "label": "Daniel Beránek (2026) — DIO/ODI MCP (Version 0.1.5, software release)",
        "classes": ["Software"],
        "uri": "https://doi.org/10.5281/zenodo.24883911",
    },
    {
        "id": "R2001065",
        "label": "Daniel Beránek (2026) — DIO/ODI MCP (Version 0.1.6, software release)",
        "classes": ["Software"],
        "uri": "https://doi.org/10.5281/zenodo.25073686",
    },
    {
        "id": "R2000440",
        "label": "Digital Identity Optimization (DIO) as an entity-based visibility framework",
        "classes": ["Contribution"],
        "uri": None,
    },
    {
        "id": "R2001066",
        "label": "MVDIO: Adversarial Reduction and Semantic Field Dynamics",
        "classes": ["Contribution"],
        "uri": None,
    },
    {
        "id": "R2001067",
        "label": (
            "How can identity reconstruction mechanisms, optimizable identity problems, "
            "and deliberate identity-optimization interventions be analytically "
            "distinguished in heterogeneous digital environments while preserving "
            "referential continuity?"
        ),
        "classes": ["Problem"],
        "uri": None,
    },
    {
        "id": "R2001068",
        "label": "Entity Resolution Crisis in Heterogeneous AI Environments",
        "classes": ["Contribution"],
        "uri": None,
    },
    {
        "id": "R2001069",
        "label": (
            "How can entities be identified and reconstructed reliably across "
            "heterogeneous data sources, financial contexts, languages, time, and "
            "semantic environments when ambiguity, siloed representations, temporal "
            "change, and incomplete or conflicting context can distort identity?"
        ),
        "classes": ["Problem"],
        "uri": None,
    },
    {
        "id": "R2001070",
        "label": "Reconstruction Failure Modes Taxonomy: Diagnostic Refinement",
        "classes": ["Contribution"],
        "uri": None,
    },
    {
        "id": "R2001071",
        "label": (
            "How can entity-resolution anomalies be organized into a non-exclusive, "
            "multi-level diagnostic taxonomy of referential, semantic, temporal, and "
            "contextual reconstruction failures while distinguishing realized "
            "failures from susceptibility to destabilization?"
        ),
        "classes": ["Problem"],
        "uri": None,
    },
)

# These are software work/release records. The version records already carry
# the author; this publisher verifies rather than duplicates those statements.
# It fills the missing author links on the DIO hub, MCP work and RM concept DOI.
AUTHOR_TARGET_IDS = (
    DIO_ID,
    "R2001013",
    "R2001014",
    "R2001055",
    "R2001062",
    "R2001063",
    "R2001064",
    "R2001065",
)


class DIOHubPublicationError(common.SafeFailure):
    """The existing DIO node or the target ORKG graph is not in approved state."""


def fail(message: str) -> None:
    raise DIOHubPublicationError(message)


def fetch_resource(token: str, resource_id: str) -> dict:
    return common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )


def verify_write_api_access(token: str) -> None:
    """Verify authentication and the protected literal route before any writes.

    The API permits public reads, but POST /api/literals requires login.
    The malformed JSON probe is deliberately non-mutating: it must be rejected
    by request parsing before the literal-creation handler can run.
    """
    user = common.get_json(
        f"{ORKG_BASE}/api/user",
        headers=common.api_headers(token),
    )
    if not isinstance(user.get("id"), str) or not user.get("id"):
        fail("The ORKG access token did not resolve to an authenticated user.")

    status, _, _ = common.request_bytes(
        f"{ORKG_BASE}/api/literals",
        method="POST",
        headers=common.api_headers(token),
        data=b"{",
    )
    if status != 400:
        fail(
            "The authenticated ORKG literal-creation endpoint preflight expected "
            "HTTP 400 for intentionally malformed JSON; "
            f"the endpoint returned HTTP {status}. No literal was submitted."
        )
    print("WRITE_API_ACCESS: VERIFIED")


def verify_hub_and_author(token: str) -> None:
    common.verify_entity(
        token,
        "resources",
        DIO_ID,
        DIO_LABEL,
        expected_class=DIO_CLASS_ID,
    )
    hub = fetch_resource(token, DIO_ID)
    if (
        hub.get("uri") != DIO_URI
        or hub.get("classes") != [DIO_CLASS_ID]
        or hub.get("visibility") != "DEFAULT"
    ):
        fail("The pinned DIO hub identity, class or visibility changed.")

    common.verify_entity(
        token,
        "classes",
        DIO_CLASS_ID,
        DIO_CLASS_LABEL,
    )
    common.verify_entity(
        token,
        "resources",
        AUTHOR_ID,
        AUTHOR_LABEL,
        expected_class="Author",
    )


def verify_predicates(token: str) -> None:
    for predicate_id, label in (
        DESCRIPTION_PREDICATE,
        URL_PREDICATE,
        AUTHOR_PREDICATE,
        RELATED_TO_PREDICATE,
    ):
        common.verify_entity(token, "predicates", predicate_id, label)


def verify_related_resources(token: str) -> None:
    for spec in RELATED_RESOURCES:
        resource = fetch_resource(token, spec["id"])
        if (
            resource.get("id") != spec["id"]
            or resource.get("label") != spec["label"]
            or resource.get("classes") != spec["classes"]
            or resource.get("uri") != spec["uri"]
        ):
            fail(
                f"Pinned ORKG resource {spec['id']} changed identity, class or URI; "
                "no graph writes were made."
            )


def object_key(statement: dict) -> tuple:
    obj = statement.get("object") or {}
    object_id = obj.get("id")
    if isinstance(object_id, str) and object_id.startswith("R"):
        return ("resource", object_id)
    return ("literal", obj.get("label"), obj.get("datatype"))


def expected_object_keys(specs: list[dict]) -> set[tuple]:
    expected = set()
    for spec in specs:
        if "resource_id" in spec:
            expected.add(("resource", spec["resource_id"]))
        else:
            expected.add(("literal", spec["label"], spec["datatype"]))
    return expected


def assert_property_state(
    token: str,
    *,
    subject_id: str,
    predicate_id: str,
    specs: list[dict],
    allow_multiple: bool = False,
) -> list[dict]:
    rows = common.get_statements(
        token,
        subject_id=subject_id,
        predicate_id=predicate_id,
    )
    actual = [object_key(row) for row in rows]
    expected = expected_object_keys(specs)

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
            f"ORKG property {subject_id} {predicate_id} contains unexpected values: "
            f"{sorted(unexpected)!r}."
        )
    return rows


def exact_edge_rows(
    token: str,
    subject_id: str,
    predicate_id: str,
    object_id: str,
) -> list[dict]:
    return common.get_statements(
        token,
        subject_id=subject_id,
        predicate_id=predicate_id,
        object_id=object_id,
    )


def ensure_literal(token: str, label: str, datatype: str) -> tuple[str, bool]:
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
    context: str,
) -> tuple[str, bool]:
    global WRITE_STARTED
    rows = exact_edge_rows(token, subject_id, predicate_id, object_id)
    if len(rows) > 1:
        fail(
            f"Duplicate ORKG edge exists: "
            f"{subject_id} {predicate_id} {object_id}."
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
        context,
    )
    common.verify_statement(
        token,
        statement_id,
        subject_id,
        predicate_id,
        object_id,
    )
    return statement_id, True


def delete_retired_url_statement(
    token: str,
    statement: dict,
    expected_url: str,
) -> None:
    """Delete one explicitly retired URL statement after a strict identity check."""
    global WRITE_STARTED

    statement_id = statement.get("id")
    object_info = statement.get("object") or {}
    object_id = object_info.get("id")
    if not isinstance(statement_id, str) or not statement_id.startswith("S"):
        fail("A retired DIO URL statement has no valid statement ID.")
    if not isinstance(object_id, str) or not object_id.startswith("L"):
        fail("A retired DIO URL statement has no valid literal ID.")

    current = common.get_json(
        f"{ORKG_BASE}/api/statements/{statement_id}",
        headers=common.api_headers(token),
    )
    current_object = current.get("object") or {}
    if (
        current.get("id") != statement_id
        or (current.get("subject") or {}).get("id") != DIO_ID
        or (current.get("predicate") or {}).get("id") != URL_PREDICATE[0]
        or current_object.get("id") != object_id
        or current_object.get("label") != expected_url
        or current_object.get("datatype") != "xsd:anyURI"
    ):
        fail(
            f"Refusing to delete statement {statement_id}: its current "
            "subject, predicate or URL differs from the preflight snapshot."
        )

    WRITE_STARTED = True
    status, _, _ = common.request_bytes(
        f"{ORKG_BASE}/api/statements/{statement_id}",
        method="DELETE",
        headers=common.api_headers(token),
    )
    if status != 204:
        fail(
            f"Deleting retired DIO URL statement {statement_id} "
            f"returned HTTP {status}; no automatic retry was attempted."
        )

    remaining = exact_edge_rows(
        token,
        DIO_ID,
        URL_PREDICATE[0],
        object_id,
    )
    if remaining:
        fail(
            f"Retired DIO URL statement {statement_id} remained after deletion."
        )


def related_edges() -> list[tuple[str, str, str]]:
    return sorted(
        (
            spec["id"],
            RELATED_TO_PREDICATE[0],
            DIO_ID,
        )
        for spec in RELATED_RESOURCES
    )


def preflight(token: str) -> dict:
    verify_hub_and_author(token)
    verify_predicates(token)
    verify_related_resources(token)

    description_specs = [{
        "label": DESCRIPTION,
        "datatype": "xsd:string",
    }]
    url_specs = [
        {"label": url, "datatype": "xsd:anyURI"}
        for url in DIO_URLS
    ]
    retired_url_specs = [
        {"label": url, "datatype": "xsd:anyURI"}
        for url in RETIRED_DIO_URLS
    ]
    author_specs = [{"resource_id": AUTHOR_ID}]

    # Validate current state on every author-bearing work/release. Missing
    # values are accepted for later creation; conflicting or duplicate ones fail.
    for resource_id in AUTHOR_TARGET_IDS:
        assert_property_state(
            token,
            subject_id=resource_id,
            predicate_id=AUTHOR_PREDICATE[0],
            specs=author_specs,
        )

    assert_property_state(
        token,
        subject_id=DIO_ID,
        predicate_id=DESCRIPTION_PREDICATE[0],
        specs=description_specs,
    )
    # Accept only the new canonical URL and the two explicitly retired
    # values during migration. Any other URL causes a no-write failure.
    url_rows = assert_property_state(
        token,
        subject_id=DIO_ID,
        predicate_id=URL_PREDICATE[0],
        specs=url_specs + retired_url_specs,
        allow_multiple=True,
    )
    retired_url_rows = []
    for row in url_rows:
        obj = row.get("object") or {}
        label = obj.get("label")
        if label in RETIRED_DIO_URLS:
            statement_id = row.get("id")
            literal_id = obj.get("id")
            if (
                not isinstance(statement_id, str)
                or not statement_id.startswith("S")
                or not isinstance(literal_id, str)
                or not literal_id.startswith("L")
                or obj.get("datatype") != "xsd:anyURI"
            ):
                fail("A retired DIO URL statement has malformed ORKG identity data.")
            retired_url_rows.append(row)

    # Resolve all expected literal identities before the first write.
    literal_ids = {}
    for label, datatype in (
        (DESCRIPTION, "xsd:string"),
        *((url, "xsd:anyURI") for url in DIO_URLS),
    ):
        matches = common.find_literals_by_exact_label(token, label, datatype)
        if len(matches) > 1:
            fail(f"Multiple ORKG literals already exist for {label!r}.")
        literal_ids[(label, datatype)] = (
            matches[0].get("id") if matches else None
        )
        if literal_ids[(label, datatype)] is not None and not str(
            literal_ids[(label, datatype)]
        ).startswith("L"):
            fail(f"Existing ORKG literal for {label!r} has no valid ID.")

    edges = related_edges()
    for subject_id, predicate_id, object_id in edges:
        rows = exact_edge_rows(token, subject_id, predicate_id, object_id)
        if len(rows) > 1:
            fail(
                f"Duplicate ORKG relationship exists: "
                f"{subject_id} {predicate_id} {object_id}."
            )

    return {
        "description_specs": description_specs,
        "url_specs": url_specs,
        "retired_url_rows": retired_url_rows,
        "author_specs": author_specs,
        "literal_ids": literal_ids,
        "edges": edges,
    }


def verify_final_property(
    token: str,
    *,
    subject_id: str,
    predicate_id: str,
    specs: list[dict],
    allow_multiple: bool = False,
) -> None:
    rows = assert_property_state(
        token,
        subject_id=subject_id,
        predicate_id=predicate_id,
        specs=specs,
        allow_multiple=allow_multiple,
    )
    if {object_key(row) for row in rows} != expected_object_keys(specs):
        fail(
            f"ORKG property {subject_id} {predicate_id} "
            "did not contain the complete expected value set after writing."
        )


def main() -> int:
    global WRITE_STARTED
    WRITE_STARTED = False
    token = common.obtain_token()
    verify_write_api_access(token)
    plan = preflight(token)
    print("PREFLIGHT_RESULT: VERIFIED")
    print(f"DIO_HUB_ID: {DIO_ID}")
    print(f"RELATED_RESOURCE_COUNT: {len(plan['edges'])}")
    print(f"AUTHOR_RESOURCE_COUNT: {len(AUTHOR_TARGET_IDS)}")

    created_literals = 0
    created_statements = 0
    reused_statements = 0

    description_literal, created = ensure_literal(
        token, DESCRIPTION, "xsd:string"
    )
    created_literals += int(created)
    url_literal_ids = {}
    for url in DIO_URLS:
        literal_id, literal_created = ensure_literal(
            token, url, "xsd:anyURI"
        )
        url_literal_ids[url] = literal_id
        created_literals += int(literal_created)

    metadata_edges = [
        (DIO_ID, DESCRIPTION_PREDICATE[0], description_literal),
        *(
            (DIO_ID, URL_PREDICATE[0], url_literal_ids[url])
            for url in DIO_URLS
        ),
    ]

    author_edges = [
        (resource_id, AUTHOR_PREDICATE[0], AUTHOR_ID)
        for resource_id in AUTHOR_TARGET_IDS
    ]
    for subject_id, predicate_id, object_id in (
        metadata_edges + author_edges + plan["edges"]
    ):
        statement_id, was_created = ensure_statement(
            token,
            subject_id,
            predicate_id,
            object_id,
            "DIO central hub and authorship graph publication",
        )
        created_statements += int(was_created)
        reused_statements += int(not was_created)

    # Add/verify the canonical URL first, then remove only the two retired
    # statements captured and identity-checked during preflight.
    deleted_url_statements = 0
    for row in plan["retired_url_rows"]:
        expected_url = (row.get("object") or {}).get("label")
        if expected_url not in RETIRED_DIO_URLS:
            fail("The URL cleanup plan contains a value not explicitly retired.")
        delete_retired_url_statement(token, row, expected_url)
        deleted_url_statements += 1

    verify_final_property(
        token,
        subject_id=DIO_ID,
        predicate_id=DESCRIPTION_PREDICATE[0],
        specs=plan["description_specs"],
    )
    verify_final_property(
        token,
        subject_id=DIO_ID,
        predicate_id=URL_PREDICATE[0],
        specs=plan["url_specs"],
    )
    for resource_id in AUTHOR_TARGET_IDS:
        verify_final_property(
            token,
            subject_id=resource_id,
            predicate_id=AUTHOR_PREDICATE[0],
            specs=plan["author_specs"],
        )
    for subject_id, predicate_id, object_id in plan["edges"]:
        rows = exact_edge_rows(token, subject_id, predicate_id, object_id)
        if len(rows) != 1:
            fail(
                f"Final DIO relationship did not verify uniquely: "
                f"{subject_id} {predicate_id} {object_id}."
            )

    hub_after = fetch_resource(token, DIO_ID)
    if (
        hub_after.get("id") != DIO_ID
        or hub_after.get("label") != DIO_LABEL
        or hub_after.get("uri") != DIO_URI
        or hub_after.get("classes") != [DIO_CLASS_ID]
    ):
        fail("DIO hub identity changed during final read-back.")

    print("PUBLICATION_RESULT: SUCCESS")
    print(f"DIO_HUB_ID: {DIO_ID}")
    print(f"AUTHOR_LINKS_VERIFIED: {len(AUTHOR_TARGET_IDS)}")
    print(f"RELATED_TO_DIO_EDGES_VERIFIED: {len(plan['edges'])}")
    print(f"CREATED_LITERALS: {created_literals}")
    print(f"CREATED_STATEMENTS: {created_statements}")
    print(f"REUSED_STATEMENTS: {reused_statements}")
    print(f"DELETED_RETIRED_URL_STATEMENTS: {deleted_url_statements}")
    print("DIO_HUB_DESCRIPTION: VERIFIED")
    print("DIO_HUB_URLS: VERIFIED")
    print("VERIFICATION: VERIFIED")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if WRITE_STARTED:
            print(
                "IMPORTANT: A production write may have reached ORKG. Inspect "
                "the DIO hub, properties and graph edges before retrying. No "
                "automatic retry was attempted.",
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
                "IMPORTANT: A production write may have reached ORKG. Inspect "
                "the DIO hub, properties and graph edges before retrying.",
                file=sys.stderr,
            )
        raise SystemExit(1)
