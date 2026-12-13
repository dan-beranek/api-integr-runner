#!/usr/bin/env python3
"""Enrich the published DIO-MF Paper with its source-verified ORKG relations.

This script only adds missing graph nodes and statements to the existing Paper.
It does not replace the Paper, alter its metadata, rewrite its Contribution, or
create a new DIO/ODI vocabulary concept.

Every resource is resolved by exact URI, not by label alone. Every statement is
idempotent and read back after writing. A failed/ambiguous POST is never retried.
"""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

try:
    import orkg_publish_manifest_dataset as common
except ModuleNotFoundError:  # Tests may import this script from the repository root.
    from scripts import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE
PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
CONTRIBUTION_MEDIA = "application/vnd.orkg.contribution.v2+json"

PAPER_ID = "R2003153"
PAPER_TITLE = (
    "From Metric Values to Configurations: A Multi-Metric Methodology for "
    "Observing Digital Identity Representations within Digital Identity "
    "Optimization (DIO)"
)
PAPER_DOI = "10.5281/zenodo.25141904"
PAPER_DOI_URL = f"https://doi.org/{PAPER_DOI}"
AUTHOR_ID = "R2000438"
AUTHOR_ORCID = "0009-0004-0050-0264"
RESEARCH_FIELD_ID = "R278"
RESEARCH_FIELD_LABEL = "Information Science"

CONTRIBUTION_ID = "R2003155"
CONTRIBUTION_LABEL = (
    "Metric configurations as the object of observation and cross-metric "
    "relationships as the subject of analysis"
)
METHOD_RESOURCE_ID = "R2003156"
METHOD_URI = (
    "https://method.danielberanek.cz/publications/"
    "dio-measurement-framework/0.1.0/"
)
METHOD_LABEL = "DIO Measurement Methodology (DIO-MF), version 0.1.0"

# The eight external references are copied from the published Revision 10
# References section. DOI URLs are used as canonical resource identities.
# The ninth bibliographic item is the Reference Model v0.9.0, which is also the
# explicitly declared conceptual/methodological foundation of DIO-MF.
BIBLIOGRAPHY = [
    {
        "key": "brin-page-1998",
        "label": "Brin & Page (1998) — The anatomy of a large-scale hypertextual Web search engine",
        "uri": "https://doi.org/10.1016/S0169-7552(98)00110-X",
    },
    {
        "key": "kane-2001",
        "label": "Kane (2001) — Current concerns in validity theory",
        "uri": "https://doi.org/10.1111/j.1745-3984.2001.tb01130.x",
    },
    {
        "key": "kopcke-thor-rahm-2010",
        "label": "Köpcke, Thor & Rahm (2010) — Evaluation of entity resolution approaches on real-world match problems",
        "uri": "https://doi.org/10.14778/1920841.1920904",
    },
    {
        "key": "messick-1995",
        "label": "Messick (1995) — Validity of psychological assessment",
        "uri": "https://doi.org/10.1037/0003-066X.50.9.741",
    },
    {
        "key": "page-et-al-1999",
        "label": "Page et al. (1999) — The PageRank citation ranking: Bringing order to the Web",
        "uri": "https://ilpubs.stanford.edu:8090/422/",
    },
    {
        "key": "shannon-1948",
        "label": "Shannon (1948) — A mathematical theory of communication",
        "uri": "https://doi.org/10.1002/j.1538-7305.1948.tb01338.x",
    },
    {
        "key": "wilkinson-et-al-2016",
        "label": "Wilkinson et al. (2016) — The FAIR Guiding Principles for scientific data management and stewardship",
        "uri": "https://doi.org/10.1038/sdata.2016.18",
    },
    {
        "key": "zhelezniak-et-al-2019",
        "label": "Zhelezniak et al. (2019) — Correlation coefficients and semantic textual similarity",
        "uri": "https://doi.org/10.18653/v1/N19-1100",
    },
    {
        "key": "reference-model-v0.9.0",
        "label": "Beránek (2026) — DIO/ODI Reference Model (Version 0.9.0)",
        "uri": "https://doi.org/10.5281/zenodo.24085589",
    },
]

WEB_RESOURCES = [
    {
        "key": "project-homepage",
        "label": "DIO Measurement Methodology — project homepage",
        "uri": "https://method.danielberanek.cz/",
        "relation": "is documented by",
    },
    {
        "key": "full-text-html",
        "label": "DIO Measurement Methodology v0.1.0 — full-text HTML",
        "uri": (
            "https://method.danielberanek.cz/publications/"
            "dio-measurement-framework/0.1.0/full-text/"
        ),
        "relation": "is identical to",
    },
    {
        "key": "structured-overview",
        "label": "DIO Measurement Methodology v0.1.0 — structured overview",
        "uri": METHOD_URI,
        "relation": "is supplemented by",
    },
    {
        "key": "source-repository",
        "label": "DIO Measurement Methodology — research software source repository",
        "uri": "https://github.com/dan-beranek/dio-measurement-framework",
        "relation": "is supplemented by",
    },
]

# These IDs already exist in ORKG and are verified by the earlier DIO/ODI
# publishers. The two DataCite-style representation relations are resolved by
# exact label and created only if ORKG does not already contain them.
PINNED_PREDICATES = {
    "based on": ("wikidata:P144", "based on"),
    "is documented by": ("P221074", "is documented by"),
}
DYNAMIC_PREDICATES = (
    "cites",
    "is identical to",
    "is supplemented by",
)

AUTHOR_METADATA = {
    "id": AUTHOR_ID,
    "name": "Daniel Beránek",
    "identifiers": {
        "google_scholar": ["rCv4X9UAAAAJ"],
        "linked_in": ["danielberanek"],
        "research_gate": ["Daniel-Beranek"],
        "orcid": [AUTHOR_ORCID],
    },
    "homepage": "https://danielberanek.cz/",
}


def build_edge_plan(
    resource_ids: dict[str, str],
    predicate_ids: dict[str, str],
) -> list[tuple[str, str, str]]:
    """Return all approved Paper-to-resource triples in deterministic order."""
    edges: list[tuple[str, str, str]] = []

    for reference in BIBLIOGRAPHY:
        edges.append(
            (PAPER_ID, predicate_ids["cites"], resource_ids[reference["key"]])
        )

    edges.append(
        (
            PAPER_ID,
            predicate_ids["based on"],
            resource_ids["reference-model-v0.9.0"],
        )
    )

    for item in WEB_RESOURCES:
        edges.append(
            (PAPER_ID, predicate_ids[item["relation"]], resource_ids[item["key"]])
        )

    if len(edges) != 14:
        raise common.SafeFailure(
            f"Expected exactly 14 approved DIO-MF relation edges; got {len(edges)}."
        )
    if len(set(edges)) != len(edges):
        raise common.SafeFailure("The approved DIO-MF relation plan contains duplicate triples.")
    return edges


def paper_headers(token: str, media_type: str = PAPER_MEDIA) -> dict[str, str]:
    return {
        "Accept": media_type,
        "Authorization": f"Bearer {token}",
    }


def lookup_predicate(token: str, label: str) -> dict | None:
    query = urlencode(
        {"q": label, "exact": "true", "page": 0, "size": 100}
    )
    result = common.get_json(
        f"{ORKG_BASE}/api/predicates?{query}",
        headers=common.api_headers(token),
    )
    matches = [
        item
        for item in common.page_content(result, "ORKG predicate lookup")
        if (item.get("label") or "").casefold() == label.casefold()
    ]
    if len(matches) > 1:
        raise common.SafeFailure(
            f"Multiple exact ORKG predicates named {label!r} exist; manual review is required."
        )
    return matches[0] if matches else None


def resolve_predicate(token: str, label: str, expected_id: str | None = None) -> str | None:
    if expected_id:
        common.verify_entity(token, "predicates", expected_id, label)
        return expected_id

    match = lookup_predicate(token, label)
    if match is None:
        return None

    predicate_id = match.get("id")
    if not isinstance(predicate_id, str) or not predicate_id.startswith("P"):
        raise common.SafeFailure(f"ORKG predicate {label!r} has no valid ID.")
    common.verify_entity(token, "predicates", predicate_id, label)
    return predicate_id


def ensure_predicate(token: str, label: str, expected_id: str | None = None) -> tuple[str, bool]:
    predicate_id = resolve_predicate(token, label, expected_id)
    if predicate_id:
        print(f"EXISTING_PREDICATE: {predicate_id} — {label}")
        return predicate_id, False

    print(f"CREATE_PREDICATE: {label}")
    predicate_id = common.post_entity(
        token,
        "predicates",
        {"label": label},
        "P",
        f"ORKG relation predicate creation for {label!r}",
    )
    common.verify_entity(token, "predicates", predicate_id, label)
    return predicate_id, True


def preflight_uri_resource(token: str, label: str, uri: str) -> dict | None:
    matches = common.find_resources_by_uri(token, uri)
    if len(matches) > 1:
        raise common.SafeFailure(
            f"Multiple ORKG resources use exact URI {uri!r}; manual identity resolution is required."
        )
    if not matches:
        return None

    resource_id = matches[0].get("id")
    if not isinstance(resource_id, str) or not resource_id.startswith("R"):
        raise common.SafeFailure(f"Existing resource for {uri!r} has no valid ORKG ID.")

    resource = common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if resource.get("id") != resource_id or resource.get("uri") != uri:
        raise common.SafeFailure(
            f"Existing ORKG resource for {uri!r} failed exact URI read-back."
        )
    if resource.get("label") != label:
        print(
            "EXISTING_URI_RESOURCE_LABEL_VARIANCE: "
            f"{resource_id} — retaining ORKG label {resource.get('label')!r}; "
            f"source label is {label!r}."
        )
    return resource


def ensure_uri_resource(token: str, label: str, uri: str) -> tuple[str, bool]:
    """Resolve or create a classless URI-identified bibliography/web resource."""
    existing = preflight_uri_resource(token, label, uri)
    if existing is not None:
        return existing["id"], False

    print(f"CREATE_URI_RESOURCE: {label} — {uri}")
    resource_id = common.post_entity(
        token,
        "resources",
        {"label": label, "classes": [], "uri": uri},
        "R",
        f"ORKG URI-identified DIO-MF source resource for {uri!r}",
    )
    resource = common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if (
        resource.get("id") != resource_id
        or resource.get("label") != label
        or resource.get("uri") != uri
    ):
        raise common.SafeFailure(
            f"New ORKG source resource {resource_id} failed exact URI/label read-back."
        )
    return resource_id, True


def preflight_paper(token: str) -> dict:
    resource = common.verify_entity(
        token, "resources", PAPER_ID, PAPER_TITLE, expected_class="Paper"
    )
    paper = common.get_json(
        f"{ORKG_BASE}/api/papers/{PAPER_ID}",
        headers=paper_headers(token),
    )
    if paper.get("id") != PAPER_ID or paper.get("title") != PAPER_TITLE:
        raise common.SafeFailure("ORKG Paper identity did not match the approved DIO-MF record.")

    doi_values = (paper.get("identifiers") or {}).get("doi") or []
    if PAPER_DOI not in doi_values:
        raise common.SafeFailure("ORKG Paper no longer carries the DIO-MF v0.1.0 DOI.")

    publication_info = paper.get("publication_info") or {}
    if (
        publication_info.get("url") != PAPER_DOI_URL
        or publication_info.get("published_month") != 12
        or publication_info.get("published_year") != 2026
    ):
        raise common.SafeFailure("ORKG Paper publication metadata differs from the verified release.")

    authors = paper.get("authors") or []
    if not any(
        item.get("id") == AUTHOR_ID
        and (item.get("identifiers") or {}).get("orcid") == [AUTHOR_ORCID]
        for item in authors
        if isinstance(item, dict)
    ):
        raise common.SafeFailure("ORKG Paper author/ORCID metadata did not verify.")

    research_fields = paper.get("research_fields") or []
    if not any(
        item.get("id") == RESEARCH_FIELD_ID
        and item.get("label") == RESEARCH_FIELD_LABEL
        for item in research_fields
        if isinstance(item, dict)
    ):
        raise common.SafeFailure("ORKG Paper research field did not verify.")

    contributions = paper.get("contributions") or []
    if not any(
        item.get("id") == CONTRIBUTION_ID
        for item in contributions
        if isinstance(item, dict)
    ):
        raise common.SafeFailure("The existing DIO-MF Contribution is missing from the Paper.")

    contribution = common.get_json(
        f"{ORKG_BASE}/api/contributions/{CONTRIBUTION_ID}",
        headers=paper_headers(token, CONTRIBUTION_MEDIA),
    )
    if (
        contribution.get("id") != CONTRIBUTION_ID
        or contribution.get("label") != CONTRIBUTION_LABEL
    ):
        raise common.SafeFailure("The existing DIO-MF Contribution failed identity read-back.")

    introduced_ids = (
        (contribution.get("properties") or {}).get("P20115") or []
    )
    if METHOD_RESOURCE_ID not in introduced_ids:
        raise common.SafeFailure(
            "The existing Contribution no longer introduces the verified DIO-MF Methodology resource."
        )

    method = common.get_json(
        f"{ORKG_BASE}/api/resources/{METHOD_RESOURCE_ID}",
        headers=common.api_headers(token),
    )
    if (
        method.get("id") != METHOD_RESOURCE_ID
        or method.get("uri") != METHOD_URI
        or method.get("label") != METHOD_LABEL
    ):
        raise common.SafeFailure("The existing DIO-MF Methodology resource failed identity read-back.")

    return {
        "paper_id": PAPER_ID,
        "paper_title": paper.get("title"),
        "doi": PAPER_DOI,
        "contribution_id": CONTRIBUTION_ID,
        "methodology_resource_id": METHOD_RESOURCE_ID,
        "author_orcid": AUTHOR_ORCID,
    }


def preflight_statement_duplicates(
    token: str,
    paper_id: str,
    predicate_ids: dict[str, str],
    resource_ids: dict[str, str],
) -> None:
    """Fail closed on duplicate target triples before the first graph write."""
    edges = build_edge_plan(resource_ids, predicate_ids)
    for subject_id, predicate_id, object_id in edges:
        rows = [
            item
            for item in common.get_statements(
                token, subject_id=subject_id, predicate_id=predicate_id
            )
            if (item.get("object") or {}).get("id") == object_id
        ]
        if len(rows) > 1:
            raise common.SafeFailure(
                f"Duplicate ORKG relation already exists for {subject_id} / {predicate_id} / {object_id}."
            )


def main() -> int:
    write_started = False
    created_predicates: list[dict] = []
    created_resources: list[dict] = []
    created_statements: list[str] = []
    reused_statements: list[str] = []

    try:
        print("ORKG DIO-MF relationship enrichment — PRODUCTION")
        token = common.obtain_token()
        user = common.get_json(
            f"{ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        paper = preflight_paper(token)
        print("PAPER_IDENTITY_AND_EXISTING_CONTRIBUTION: VERIFIED")

        for predicate_id, label in PINNED_PREDICATES.values():
            common.verify_entity(token, "predicates", predicate_id, label)

        predicate_ids: dict[str, str] = {}
        for label in DYNAMIC_PREDICATES:
            predicate_ids[label] = resolve_predicate(token, label) or ""

        # Preflight every target URI before any write. The method overview URI
        # must resolve to the already verified R2003156 node.
        all_targets = [
            *BIBLIOGRAPHY,
            *WEB_RESOURCES,
        ]
        preflight_resources: dict[str, dict | None] = {}
        for item in all_targets:
            preflight_resources[item["key"]] = preflight_uri_resource(
                token, item["label"], item["uri"]
            )

        method_target = preflight_resources["structured-overview"]
        if method_target is None or method_target.get("id") != METHOD_RESOURCE_ID:
            raise common.SafeFailure(
                "Structured overview URI no longer resolves to the already verified "
                "ORKG Methodology resource R2003156."
            )

        # Create any missing custom predicates only after all Paper, vocabulary
        # and target-URI preflights have passed.
        write_started = True
        for label in DYNAMIC_PREDICATES:
            if not predicate_ids[label]:
                predicate_id, created = ensure_predicate(token, label)
                predicate_ids[label] = predicate_id
                if created:
                    created_predicates.append({"id": predicate_id, "label": label})

        predicate_ids.update({
            label: predicate_id
            for predicate_id, label in PINNED_PREDICATES.values()
        })
        resource_ids: dict[str, str] = {}

        for item in all_targets:
            resource_id, created = ensure_uri_resource(
                token, item["label"], item["uri"]
            )
            resource_ids[item["key"]] = resource_id
            if created:
                created_resources.append({
                    "id": resource_id,
                    "label": item["label"],
                    "uri": item["uri"],
                })

        if resource_ids["structured-overview"] != METHOD_RESOURCE_ID:
            raise common.SafeFailure(
                "Structured overview resource resolution changed after preflight."
            )

        edges = build_edge_plan(resource_ids, predicate_ids)
        print(f"APPROVED_RELATION_EDGE_COUNT: {len(edges)}")

        for subject_id, predicate_id, object_id in edges:
            statement_id, created = common.ensure_statement(
                token, subject_id, predicate_id, object_id
            )
            common.verify_statement(
                token, statement_id, subject_id, predicate_id, object_id
            )
            if created:
                created_statements.append(statement_id)
            else:
                reused_statements.append(statement_id)

        # Final independent reads: Paper, Contribution and all 14 triples.
        verified_paper = preflight_paper(token)
        for subject_id, predicate_id, object_id in edges:
            rows = [
                item
                for item in common.get_statements(
                    token, subject_id=subject_id, predicate_id=predicate_id
                )
                if (item.get("object") or {}).get("id") == object_id
            ]
            if len(rows) != 1:
                raise common.SafeFailure(
                    f"Final read-back found {len(rows)} matching rows for "
                    f"{subject_id} / {predicate_id} / {object_id}."
                )
            common.verify_statement(
                token, rows[0]["id"], subject_id, predicate_id, object_id
            )

        result = {
            "paper_id": PAPER_ID,
            "paper_url": f"{ORKG_BASE}/paper/{PAPER_ID}",
            "doi": PAPER_DOI,
            "contribution_id": CONTRIBUTION_ID,
            "methodology_resource_id": METHOD_RESOURCE_ID,
            "bibliography_references": len(BIBLIOGRAPHY),
            "web_representation_resources": len(WEB_RESOURCES),
            "verified_relation_edges": len(edges),
            "created_predicates": created_predicates,
            "created_resources": created_resources,
            "created_statements": len(created_statements),
            "reused_statements": len(reused_statements),
            "verified_paper": verified_paper,
            "verification": "VERIFIED",
        }
        print("RELATION_ENRICHMENT_RESULT: SUCCESS")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"RELATION_ENRICHMENT_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "IMPORTANT: Some predicate, resource or statement writes may have been "
                "attempted. Inspect Paper R2003153 and its statements before retry; "
                "the operation is idempotent and never retries a failed POST.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
