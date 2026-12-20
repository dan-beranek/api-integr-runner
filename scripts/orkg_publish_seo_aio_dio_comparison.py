#!/usr/bin/env python3
"""Create source-scoped SEO/AIO/DIO profiles and an unpublished ORKG Comparison draft.

Default mode is read-only. Production writes require the explicit --write flag.
The publisher is idempotent, verifies every created object, and never retries
an ambiguous POST automatically.
"""
from __future__ import annotations

import argparse
import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

PAPER_ID = "R2000437"
PAPER_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)
SOURCE_DOI = "10.5281/zenodo.23305929"
SOURCE_URL = "https://doi.org/10.5281/zenodo.23305929"
SOURCE_VERSION = "v1.1.0"
DIO_ID = "R2000483"
DIO_LABEL = "Digital Identity Optimization"
DIO_URI = "https://vocab.danielberanek.cz/dio-odi/#DIO"
CONCEPT_CLASS = "C139003"
PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
CONTRIBUTION_MEDIA = "application/vnd.orkg.contribution.v2+json"
COMPARISON_MEDIA = "application/vnd.orkg.comparison.v3+json"
COMPARISON_TITLE = "SEO, AIO, and DIO as Characterized in Beránek (2026), Chapter 2"
RESEARCH_FIELD_ID = "R278"
AUTHOR_ID = "R2000438"
AUTHOR_NAME = "Daniel Beránek"
AUTHOR_ORCID = "0009-0004-0050-0264"
AUTHOR_HOMEPAGE = "https://danielberanek.cz/"

FIXED_PREDICATES = {
    "approach": ("P33", "approach"),
    "objective": ("P228003", "Optimization objective"),
    "description": ("P14", "description"),
    "related_to": ("P15001", "related to"),
}

CUSTOM_PREDICATES = {
    "primary_object": "Primary optimization object",
    "visibility_locus": "Where visibility or representation manifests",
    "boundedness": "Boundedness of the optimization target",
    "transparency": "Transparency of relevant system behavior",
    "measurability": "Measurability as described in the source",
    "intervention_scope": "Scope of intervention",
    "failure_correction": "Correction of the failure described",
    "skills": "Skill requirements",
}

DIMENSION_ORDER = [
    "primary_object",
    "visibility_locus",
    "objective",
    "approach",
    "boundedness",
    "transparency",
    "measurability",
    "intervention_scope",
    "failure_correction",
    "skills",
]

PROFILES = [
    {
        "key": "SEO",
        "concept_label": "Search Engine Optimization (SEO)",
        "contribution_label": "SEO as characterized in Beránek (2026), Chapter 2",
        "description": (
            "Source-scoped profile of Search Engine Optimization (SEO) as characterized "
            "in Beránek (2026), Chapter 2, version 1.1.0, DOI "
            "10.5281/zenodo.23305929. This is not a universal definition of SEO. "
            "Each comparison value carries its own section/page locator and evidence status."
        ),
        "values": {
            "primary_object": "Web documents/pages. [§2.1, pp. 4–5; P]",
            "visibility_locus": "Document URLs in search indexes; search-result ranking is discussed separately as the visibility objective. [§2.1, pp. 4–5; P/I]",
            "objective": "Improve document ranking in search results. [§2.1, pp. 4–5; P]",
            "approach": "Keyword relevance, inbound link authority, crawlability, and on-page quality. [§2.1, pp. 4–5; P]",
            "boundedness": "The target is described as discrete, bounded, and largely publisher-controllable. [§2.2.1, p. 5; I]",
            "transparency": "General ranking logic is relatively understood, while detailed ranking factors remain opaque. [§2.2.2, p. 5; P]",
            "measurability": "The source names Search Console, rank tracking, and A/B testing; these are different tools/practices, not equivalent measurement constructs. [§2.2.3, p. 6; P/I]",
            "intervention_scope": "Primarily the website and its technical infrastructure, including link outreach. [§2.2.4, p. 6; P]",
            "failure_correction": "For ranking drops and penalties, the source proposes recovery over weeks to months; it reports no comparative recovery data. [§2.2.5, p. 6; P/I]",
            "skills": "Technical optimization, content strategy, and link acquisition are described as coherent areas of specialization. [§2.2.6, p. 7; P]",
        },
    },
    {
        "key": "AIO",
        "concept_label": "AI Optimization (AIO)",
        "contribution_label": "AIO as characterized in Beránek (2026), Chapter 2",
        "description": (
            "Source-scoped profile of AI Optimization (AIO) as characterized in Beránek "
            "(2026), Chapter 2, version 1.1.0, DOI 10.5281/zenodo.23305929. In this "
            "comparison only, AIO is an editorial umbrella covering GEO and AEO as "
            "distinct related terms, not synonyms. This is not a universal definition of AIO. "
            "Each comparison value carries its own section/page locator and evidence status."
        ),
        "values": {
            "primary_object": "Information, especially content chunks; passages, snippets, and embeddings are discussed as content and machine representations. [§2.1–2.2.1, pp. 4–5; P/I]",
            "visibility_locus": "Passages in AI retrieval-and-generation pipelines; retrieval into a pipeline is not identical to a visible citation in the generated answer. [§2.1, pp. 4–5; I]",
            "objective": "Increase the likelihood that a source is cited, quoted, or referenced in AI-generated responses. [§2.1, pp. 4–5; P]",
            "approach": "Content authority, factual accuracy, source trustworthiness, and alignment with AI training data and retrieval patterns; these are distinct considerations, not a single controllable mechanism. [§2.1, pp. 4–5; P/I]",
            "boundedness": "The target is described as less sharply bounded, with information assembled across pages, domains, and formats. [§2.2.1, p. 5; P/I]",
            "transparency": "Citation criteria are described as less transparent and variable. [§2.2.2, p. 5; P/I]",
            "measurability": "Measurement is described as limited and fragmented; the source mentions citation tracking and partial AI Overview reporting. [§2.2.3, p. 6; P/I]",
            "intervention_scope": "Owned and off-site content and authority signals; external signals or corpora may be influenced but are not necessarily controlled by practitioners. [§2.2.4, p. 6; P/I]",
            "failure_correction": "The source proposes timeframes similar to SEO, conditional on indexing or ingestion; it does not establish a typical recovery duration. [§2.2.5, p. 6; P/I]",
            "skills": "The source names AI behavior, E-E-A-T, and structured data as relevant skill areas. [§2.2.6, p. 7; P]",
        },
    },
    {
        "key": "DIO",
        "concept_label": DIO_LABEL,
        "concept_id": DIO_ID,
        "contribution_label": "DIO as characterized in Beránek (2026), Chapter 2",
        "description": (
            "Source-scoped profile of Digital Identity Optimization (DIO) as characterized "
            "in Beránek (2026), Chapter 2, version 1.1.0, DOI 10.5281/zenodo.23305929. "
            "The optimization object is an entity's digital identity, not the entity itself. "
            "This is not a universal definition of DIO. Each comparison value carries its "
            "own section/page locator and evidence status."
        ),
        "values": {
            "primary_object": "An entity’s digital identity—the entity’s distributed digital representation, not the entity itself. [§2.1, pp. 4–5; P]",
            "visibility_locus": "Entity representations across human interpretation, web/data structures, and AI models. [§2.1, pp. 4–5; P/I]",
            "objective": "Support correct, consistent, and authoritative representation of an entity across digital surfaces. [§2.1, pp. 4–5; P/I]",
            "approach": "Entity resolution, structured data, knowledge-graph schemas, and alignment/coherence across representations; this is a synthesis across multiple sections. [§2.1, §§2.2.4, 2.2.6, pp. 4–7; I]",
            "boundedness": "The target identity is distributed across surfaces, with incomplete control by the entity or its representative. [§2.2.1, p. 5; P/I]",
            "transparency": "Multiple external systems contribute to representation; the source states there is no single DIO algorithm. [§2.2.2, p. 5; P/I]",
            "measurability": "Measurement is described as challenging and proxy-based; examples include Wikidata coverage, mentions, sentiment, and recommendation frequency, which measure different constructs and do not form a validated identity score. [§2.2.3, p. 6; P/I]",
            "intervention_scope": "Multiple digital identity surfaces, including structured data, profiles, media, review sites, and databases; this does not establish complete coverage or control of every surface. [§2.2.4, p. 6; P/I]",
            "failure_correction": "The source describes identity conflation and misattribution and the need for slower, cross-platform correction; it provides no measured recovery probability. [§2.2.5, pp. 6–7; P/I]",
            "skills": "The source identifies human-facing interpretation, pre-AI technical representation, and AI-mediated reconstruction. [§2.2.6, p. 7; P]",
        },
    },
]

COMPARISON_DESCRIPTION = (
    "This comparison presents three approaches as characterized in one conceptual preprint. "
    "The structured rows combine four profile elements from §2.1 with the six dimensions "
    "discussed in §§2.2.1–2.2.6. Values are source-attributed qualitative descriptions, "
    "not empirical scores or estimates of comparative effectiveness. The author of the "
    "DIO framework also authored this comparison. The source is Beránek (2026), version "
    "1.1.0, DOI 10.5281/zenodo.23305929, Chapter 2, pp. 4–7. Each cell includes its own "
    "section/page locator and evidence status: P = close paraphrase; I = interpretation "
    "or synthesis.\n\n"
    "This comparison uses first, second, and third generation as editorial labels for "
    "SEO, AIO, and DIO, respectively. They do not denote historical periods, maturity, "
    "or replacement. AIO is used here as a comparison-specific umbrella covering GEO "
    "and AEO as distinct related terms, not as synonyms. This differs from the preprint's "
    "alternative-term wording.\n\n"
    "Section 2.3's complexity argument is summarized separately: SEO is characterized "
    "as complicated, AIO as more complex in connection with non-deterministic outputs, "
    "and DIO in terms of nonlinear interactions, emergence, and feedback across platforms "
    "and timescales. This is an attributed summary argument, not a formally defined or "
    "measured three-level scale. It is not encoded as an ordinal comparison property.\n\n"
    "This is a source-attributed conceptual synthesis, not a systematic literature review, "
    "empirical benchmark, or assessment of comparative superiority."
)

class SafeFailure(RuntimeError):
    """Expected failure with no credentials or access tokens in its message."""

def exact_predicates(token: str, label: str) -> list[dict]:
    q = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    data = common.get_json(
        f"{common.ORKG_BASE}/api/predicates?{q}",
        headers=common.api_headers(token),
    )
    return [
        item for item in common.page_content(data, "Predicate lookup")
        if item.get("label", "").casefold() == label.casefold()
    ]

def ensure_predicate(token: str, label: str, write: bool) -> str | None:
    matches = exact_predicates(token, label)
    if len(matches) > 1:
        raise SafeFailure(f"Multiple exact predicates already exist for {label!r}.")
    if matches:
        return matches[0]["id"]
    if not write:
        return None

    payload = {"label": label, "extraction_method": "MANUAL"}
    status, headers, body = common.request_bytes(
        f"{common.ORKG_BASE}/api/predicates",
        method="POST",
        headers=common.api_headers(token),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status != 201:
        raise SafeFailure(f"Predicate creation for {label!r} returned HTTP {status}.")
    predicate_id = common.extract_created_id(
        headers, body, "P", f"Predicate creation for {label!r}"
    )
    common.verify_entity(token, "predicates", predicate_id, label)
    return predicate_id

def ensure_concept(token: str, label: str, write: bool) -> str | None:
    matches = common.find_resources_by_exact_label(token, label)
    if len(matches) > 1:
        raise SafeFailure(f"Multiple exact concept resources already exist for {label!r}.")
    if matches:
        item = matches[0]
        if CONCEPT_CLASS not in (item.get("classes") or []):
            raise SafeFailure(
                f"An exact-label resource for {label!r} exists but is not an ORKG concept."
            )
        return item["id"]
    if not write:
        return None

    payload = {
        "label": label,
        "classes": [CONCEPT_CLASS],
        "extraction_method": "MANUAL",
    }
    status, headers, body = common.request_bytes(
        f"{common.ORKG_BASE}/api/resources",
        method="POST",
        headers=common.api_headers(token),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status != 201:
        raise SafeFailure(f"Concept resource creation for {label!r} returned HTTP {status}.")
    resource_id = common.extract_created_id(
        headers, body, "R", f"Concept resource creation for {label!r}"
    )
    common.verify_entity(
        token, "resources", resource_id, label, expected_class=CONCEPT_CLASS
    )
    return resource_id

def make_contribution_payload(profile: dict, concept_id: str, predicate_ids: dict) -> dict:
    literals: dict[str, dict] = {}
    statements: dict[str, list[dict]] = {}

    def add_literal(key: str, predicate_id: str, value: str) -> None:
        literal_key = f"#{key}"
        literals[literal_key] = {"label": value, "data_type": "xsd:string"}
        statements[predicate_id] = [{"id": literal_key}]

    add_literal("profile_description", predicate_ids["description"], profile["description"])
    statements[predicate_ids["related_to"]] = [{"id": concept_id, "statements": None}]

    for dimension in DIMENSION_ORDER:
        predicate_id = predicate_ids.get(dimension)
        if not predicate_id:
            raise SafeFailure(f"Missing predicate mapping for dimension {dimension!r}.")
        add_literal(f"value_{dimension}", predicate_id, profile["values"][dimension])

    return {
        "literals": literals,
        "contribution": {
            "label": profile["contribution_label"],
            "classes": ["Contribution"],
            "statements": statements,
        },
    }

def verify_contribution(
    token: str,
    contribution_id: str,
    profile: dict,
    concept_id: str,
    predicate_ids: dict,
) -> None:
    common.verify_entity(
        token, "resources", contribution_id,
        profile["contribution_label"], expected_class="Contribution",
    )
    statements = common.get_statements(token, subject_id=contribution_id)
    expected_literals = {
        predicate_ids["description"]: profile["description"],
        **{
            predicate_ids[dimension]: profile["values"][dimension]
            for dimension in DIMENSION_ORDER
        },
    }
    observed: dict[str, list[dict]] = {}
    for statement in statements:
        predicate_id = (statement.get("predicate") or {}).get("id")
        if predicate_id in expected_literals or predicate_id == predicate_ids["related_to"]:
            observed.setdefault(predicate_id, []).append(statement.get("object") or {})

    expected_predicates = set(expected_literals) | {predicate_ids["related_to"]}
    if set(observed) != expected_predicates or any(len(v) != 1 for v in observed.values()):
        raise SafeFailure(
            f"Contribution {contribution_id} does not contain exactly the expected profile statements."
        )

    for predicate_id, expected_value in expected_literals.items():
        literal_id = observed[predicate_id][0].get("id")
        if not literal_id:
            raise SafeFailure(f"Contribution {contribution_id} has a missing literal ID.")
        literal = common.get_json(
            f"{common.ORKG_BASE}/api/literals/{literal_id}",
            headers=common.api_headers(token),
        )
        if literal.get("label") != expected_value or literal.get("datatype") != "xsd:string":
            raise SafeFailure(
                f"Contribution {contribution_id} failed literal verification for {predicate_id}."
            )

    relation = observed[predicate_ids["related_to"]][0]
    if relation.get("id") != concept_id:
        raise SafeFailure(f"Contribution {contribution_id} points to the wrong canonical concept.")

def create_contribution(
    token: str, paper_id: str, profile: dict, concept_id: str, predicate_ids: dict
) -> str:
    payload = make_contribution_payload(profile, concept_id, predicate_ids)
    status, headers, body = common.request_bytes(
        f"{common.ORKG_BASE}/api/papers/{paper_id}/contributions",
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": CONTRIBUTION_MEDIA,
            "Content-Type": f"{CONTRIBUTION_MEDIA};charset=UTF-8",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status != 201:
        raise SafeFailure(
            f"Contribution creation for {profile['key']} returned HTTP {status}."
        )
    return common.extract_created_id(
        headers, body, "R", f"Contribution creation for {profile['key']}"
    )

def get_comparison_by_title(token: str) -> list[dict]:
    q = urlencode({"title": COMPARISON_TITLE, "exact": "true", "page": 0, "size": 100})
    result = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons?{q}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": COMPARISON_MEDIA,
        },
    )
    return [
        item for item in common.page_content(result, "Comparison lookup")
        if item.get("title") == COMPARISON_TITLE
    ]

def create_or_reuse_comparison(
    token: str, contribution_ids: list[str], predicate_ids: dict, write: bool
) -> str | None:
    matches = get_comparison_by_title(token)
    if len(matches) > 1:
        raise SafeFailure("Multiple exact-title Comparison records already exist.")
    if matches:
        comparison = matches[0]
        comparison_id = comparison.get("id")
        if not comparison_id:
            raise SafeFailure("Existing Comparison record has no ID.")
        existing_sources = {
            item.get("id")
            for item in (comparison.get("sources") or [])
            if isinstance(item, dict)
        }
        if existing_sources and existing_sources != set(contribution_ids):
            raise SafeFailure(
                "An exact-title Comparison already exists with different sources; "
                "manual reconciliation is required."
            )
        return comparison_id
    if not write:
        return None

    payload = {
        "title": COMPARISON_TITLE,
        "type": "RESOURCE_COMPARISON",
        "description": COMPARISON_DESCRIPTION,
        "research_fields": [RESEARCH_FIELD_ID],
        "sources": [{"id": cid, "type": "THING"} for cid in contribution_ids],
        "sdgs": [],
        "visualizations": [],
        "organizations": [],
        "observatories": [],
        "references": [SOURCE_URL],
        "authors": [{
            "id": AUTHOR_ID,
            "name": AUTHOR_NAME,
            "identifiers": {"orcid": [AUTHOR_ORCID]},
            "homepage": AUTHOR_HOMEPAGE,
        }],
        "is_anonymized": False,
        "extraction_method": "MANUAL",
    }
    status, headers, body = common.request_bytes(
        f"{common.ORKG_BASE}/api/comparisons",
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": COMPARISON_MEDIA,
            "Content-Type": f"{COMPARISON_MEDIA};charset=UTF-8",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if status != 201:
        diagnostic = {}
        try:
            candidate = json.loads(body.decode("utf-8"))
            if isinstance(candidate, dict):
                diagnostic = {
                    key: candidate.get(key)
                    for key in ("type", "title", "detail", "status", "instance")
                    if candidate.get(key) is not None
                }
        except (UnicodeDecodeError, json.JSONDecodeError):
            diagnostic = {"response_bytes": len(body), "response_body": "omitted"}
        raise SafeFailure(
            f"Comparison draft creation returned HTTP {status}: "
            f"{json.dumps(diagnostic, ensure_ascii=False)}"
        )
    comparison_id = common.extract_created_id(
        headers, body, "R", "Comparison draft creation"
    )

    selected_paths = [
        {"id": predicate_ids[dimension], "type": "PREDICATE", "children": []}
        for dimension in DIMENSION_ORDER
    ]
    status, _, _ = common.request_bytes(
        f"{common.ORKG_BASE}/api/comparisons/{comparison_id}/contents",
        method="PUT",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": COMPARISON_MEDIA,
            "Content-Type": f"{COMPARISON_MEDIA};charset=UTF-8",
        },
        data=json.dumps({"selected_paths": selected_paths}).encode("utf-8"),
    )
    if status != 204:
        raise SafeFailure(
            f"Comparison table configuration returned HTTP {status}; "
            "the draft exists but requires manual inspection."
        )
    return comparison_id

def verify_comparison(token: str, comparison_id: str, contribution_ids: list[str], predicate_ids: dict) -> dict:
    comparison = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{comparison_id}",
        headers={"Authorization": f"Bearer {token}", "Accept": COMPARISON_MEDIA},
    )
    if comparison.get("id") != comparison_id or comparison.get("title") != COMPARISON_TITLE:
        raise SafeFailure("Comparison draft failed its ID/title read-back.")
    sources = [
        item.get("id")
        for item in (comparison.get("sources") or [])
        if isinstance(item, dict)
    ]
    if sources and sources != contribution_ids:
        raise SafeFailure("Comparison draft source order differs from the three approved profiles.")

    contents = common.get_json(
        f"{common.ORKG_BASE}/api/comparisons/{comparison_id}/contents",
        headers={"Authorization": f"Bearer {token}", "Accept": COMPARISON_MEDIA},
    )
    selected = contents.get("selected_paths") or []
    selected_ids = [item.get("id") for item in selected if isinstance(item, dict)]
    expected_ids = [predicate_ids[dimension] for dimension in DIMENSION_ORDER]
    if selected_ids != expected_ids:
        raise SafeFailure("Comparison draft selected paths differ from the approved ten dimensions.")

    values = contents.get("values") or {}
    missing = [pid for pid in expected_ids if pid not in values]
    if missing:
        raise SafeFailure(f"Comparison table is missing values for selected predicates: {missing}")
    return {
        "id": comparison_id,
        "title": comparison.get("title"),
        "published": comparison.get("published"),
        "source_ids": sources,
        "selected_path_ids": selected_ids,
        "table_value_keys": sorted(values.keys()),
    }

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="Create ORKG resources, profiles and an unpublished Comparison draft.")
    args = parser.parse_args()
    write = args.write

    token = common.obtain_token()
    paper = common.get_json(
        f"{common.ORKG_BASE}/api/papers/{PAPER_ID}",
        headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA},
    )
    if paper.get("id") != PAPER_ID or paper.get("title") != PAPER_TITLE:
        raise SafeFailure("Existing source Paper ID/title verification failed.")
    if paper.get("modifiable") is not True:
        raise SafeFailure("Existing source Paper is not modifiable.")
    if not any(
        item.get("id") == "R2000440"
        and item.get("label") == "Digital Identity Optimization (DIO) as an entity-based visibility framework"
        for item in (paper.get("contributions") or [])
        if isinstance(item, dict)
    ):
        raise SafeFailure("The existing DIO Contribution R2000440 was not found unchanged.")

    dio = common.get_json(
        f"{common.ORKG_BASE}/api/resources/{DIO_ID}",
        headers=common.api_headers(token),
    )
    if (
        dio.get("id") != DIO_ID
        or dio.get("label") != DIO_LABEL
        or dio.get("uri") != DIO_URI
        or CONCEPT_CLASS not in (dio.get("classes") or [])
    ):
        raise SafeFailure("Canonical DIO concept identity check failed.")

    for predicate_id, expected_label in FIXED_PREDICATES.values():
        common.verify_entity(token, "predicates", predicate_id, expected_label)

    predicate_ids = {
        "approach": FIXED_PREDICATES["approach"][0],
        "objective": FIXED_PREDICATES["objective"][0],
        "description": FIXED_PREDICATES["description"][0],
        "related_to": FIXED_PREDICATES["related_to"][0],
    }
    for key, label in CUSTOM_PREDICATES.items():
        predicate_ids[key] = ensure_predicate(token, label, write)

    concept_ids = {}
    for profile in PROFILES:
        if profile["key"] == "DIO":
            concept_ids["DIO"] = DIO_ID
        else:
            concept_ids[profile["key"]] = ensure_concept(token, profile["concept_label"], write)

    if not write:
        result = {
            "status": "DRY_RUN_PASSED",
            "writes_performed": 0,
            "paper_id": PAPER_ID,
            "existing_dio_contribution": "R2000440",
            "canonical_dio_concept": {
                "id": DIO_ID,
                "label": dio.get("label"),
                "uri": dio.get("uri"),
            },
            "concepts": {
                profile["key"]: {
                    "label": profile["concept_label"],
                    "existing_id": concept_ids[profile["key"]],
                    "would_create": concept_ids[profile["key"]] is None,
                }
                for profile in PROFILES
            },
            "predicates": {
                key: {
                    "label": CUSTOM_PREDICATES[key],
                    "existing_id": predicate_ids[key],
                    "would_create": predicate_ids[key] is None,
                }
                for key in CUSTOM_PREDICATES
            },
            "existing_contributions": [
                {"id": item.get("id"), "label": item.get("label")}
                for item in (paper.get("contributions") or [])
                if isinstance(item, dict)
            ],
            "existing_comparison_matches": [
                {"id": item.get("id"), "title": item.get("title")}
                for item in get_comparison_by_title(token)
            ],
            "fixed_predicates": {
                key: {"id": value[0], "label": value[1]}
                for key, value in FIXED_PREDICATES.items()
            },
            "profile_labels": [profile["contribution_label"] for profile in PROFILES],
            "comparison_title": COMPARISON_TITLE,
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    # Resolve or create all concept resources and predicates before adding Contributions.
    for profile in PROFILES:
        if concept_ids[profile["key"]] is None:
            concept_ids[profile["key"]] = ensure_concept(
                token, profile["concept_label"], True
            )
    for key, label in CUSTOM_PREDICATES.items():
        if predicate_ids[key] is None:
            predicate_ids[key] = ensure_predicate(token, label, True)

    # Re-read the Paper to detect unexpected changes before writing Contributions.
    paper = common.get_json(
        f"{common.ORKG_BASE}/api/papers/{PAPER_ID}",
        headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA},
    )
    existing = {
        item.get("label"): item.get("id")
        for item in (paper.get("contributions") or [])
        if isinstance(item, dict)
    }
    expected_existing = {
        "Digital Identity Optimization (DIO) as an entity-based visibility framework",
        *(profile["contribution_label"] for profile in PROFILES),
    }
    unexpected = set(existing) - expected_existing
    if unexpected:
        raise SafeFailure(
            f"Source Paper has unexpected Contributions; refusing to alter it: {sorted(unexpected)}"
        )

    contribution_ids = []
    for profile in PROFILES:
        concept_id = concept_ids[profile["key"]]
        contribution_id = existing.get(profile["contribution_label"])
        if contribution_id:
            verify_contribution(token, contribution_id, profile, concept_id, predicate_ids)
        else:
            contribution_id = create_contribution(
                token, PAPER_ID, profile, concept_id, predicate_ids
            )
            verify_contribution(token, contribution_id, profile, concept_id, predicate_ids)
        contribution_ids.append(contribution_id)

    # Confirm all three Contributions are attached to the original Paper.
    paper = common.get_json(
        f"{common.ORKG_BASE}/api/papers/{PAPER_ID}",
        headers={"Authorization": f"Bearer {token}", "Accept": PAPER_MEDIA},
    )
    attached = {
        item.get("id")
        for item in (paper.get("contributions") or [])
        if isinstance(item, dict)
    }
    if not set(contribution_ids).issubset(attached):
        raise SafeFailure("One or more new profiles are not attached to the original Paper.")

    comparison_id = create_or_reuse_comparison(
        token, contribution_ids, predicate_ids, True
    )
    comparison_result = verify_comparison(
        token, comparison_id, contribution_ids, predicate_ids
    )

    result = {
        "status": "UNPUBLISHED_COMPARISON_DRAFT_CREATED_AND_VERIFIED",
        "writes_performed": True,
        "paper_id": PAPER_ID,
        "canonical_concepts": concept_ids,
        "predicates": predicate_ids,
        "contributions": {
            profile["key"]: contribution_id
            for profile, contribution_id in zip(PROFILES, contribution_ids)
        },
        "comparison": comparison_result,
        "published": False,
        "note": "No publish endpoint was called. Existing Paper R2000437, Contribution R2000440, and DIO concept R2000483 were preserved.",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (SafeFailure, common.SafeFailure) as error:
        print(f"ORKG SEO/AIO/DIO publisher failed: {error}")
        raise SystemExit(1)

# [ORKG_WRITE] Approved creation of source-scoped SEO/AIO/DIO profiles and an unpublished Comparison draft.

# [ORKG_WRITE] Retry Comparison draft creation with sanitized API error diagnostics; profiles already exist.

# [ORKG_WRITE] Retry Comparison draft creation with the required empty collections.
