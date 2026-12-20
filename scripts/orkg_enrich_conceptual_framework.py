#!/usr/bin/env python3
"""Add the verified bibliography of the DIO Conceptual Framework to ORKG.

The Paper R2000437 is the only citation subject. The SEO/AIO/DIO comparison
R2004571 is deliberately untouched. All source identities are resolved by
exact DOI/URI before any write. The script is idempotent, reads back every
created resource/statement, and never retries an ambiguous POST.
"""
from __future__ import annotations

import json
import sys
import time
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE
PAPER_ID = "R2000437"
PAPER_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)
PAPER_DOI = "10.5281/zenodo.23305929"
PAPER_URL = "https://zenodo.org/records/23305929"
MANIFEST_ID = "R2000442"
MANIFEST_TITLE = (
    "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital "
    "Identity (ODI): Canonical Multilingual Edition"
)

CITES_PREDICATE_ID = "P121000"
DOI_PREDICATE_ID = "P26"

# This list is transcribed from the published v1.1 References section.
# DOI URLs are canonicalized through doi.org; non-DOI sources retain a
# publisher/maintainer URL. The Manifest uses its existing Dataset identity.
REFERENCES = [
    {
        "key": "aggarwal-etal-2024",
        "label": "Aggarwal et al. (2024) — GEO: Generative Engine Optimization",
        "uri": "https://doi.org/10.48550/arXiv.2311.09735",
        "doi": "10.48550/arXiv.2311.09735",
    },
    {
        "key": "manifest",
        "label": MANIFEST_TITLE,
        "resource_id": MANIFEST_ID,
        "uri": "https://doi.org/10.5281/zenodo.21610934",
        "doi": "10.5281/zenodo.21610934",
    },
    {
        "key": "chaffey-ellis-chadwick-2019",
        "label": "Chaffey & Ellis-Chadwick (2019) — Digital Marketing: Strategy, Implementation and Practice",
        "uri": "https://www.pearson.com/en-gb/subject-catalog/p/digital-marketing/P200000003911/9781292241579",
    },
    {
        "key": "dixon-jones-2020",
        "label": "Dixon Jones (2020) — Entity SEO: Moving from Strings to Things",
        "uri": "https://majestic.com/blog/entity-seo-moving-from-strings-to-things",
    },
    {
        "key": "enge-etal-2015",
        "label": "Enge et al. (2015) — The Art of SEO (3rd edition)",
        "uri": "https://www.oreilly.com/library/view/the-art-of/9781491903629/",
    },
    {
        "key": "fishkin-hoigaard-2012",
        "label": "Fishkin & Høigaard (2012) — The Beginner's Guide to SEO",
        "uri": "https://moz.com/beginners-guide-to-seo",
    },
    {
        "key": "google-2023-rater-guidelines",
        "label": "Google (2023) — Search Quality Rater Guidelines",
        "uri": "https://static.googleusercontent.com/media/guidelines.raterhub.com/en//searchqualityevaluatorguidelines.pdf",
    },
    {
        "key": "google-search-central-2024",
        "label": "Google Search Central (2024) — How Google Search Works",
        "uri": "https://developers.google.com/search/docs/fundamentals/how-search-works",
    },
    {
        "key": "hogan-etal-2021",
        "label": "Hogan et al. (2021) — Knowledge Graphs",
        "uri": "https://doi.org/10.1145/3447772",
        "doi": "10.1145/3447772",
    },
    {
        "key": "labrecque-etal-2011",
        "label": "Labrecque et al. (2011) — Online Personal Branding: Processes, Challenges, and Implications",
        "uri": "https://doi.org/10.1016/j.intmar.2010.09.002",
        "doi": "10.1016/j.intmar.2010.09.002",
    },
    {
        "key": "nadeau-sekine-2007",
        "label": "Nadeau & Sekine (2007) — A Survey of Named Entity Recognition and Classification",
        "uri": "https://doi.org/10.1075/li.30.1.03nad",
        "doi": "10.1075/li.30.1.03nad",
    },
    {
        "key": "noy-etal-2019",
        "label": "Noy et al. (2019) — Industry-Scale Knowledge Graphs: Lessons and Challenges",
        "uri": "https://doi.org/10.1145/3329781.3332266",
        "doi": "10.1145/3329781.3332266",
    },
    {
        "key": "shepherd-2005",
        "label": "Shepherd (2005) — From Cattle and Coke to Charlie: Meeting the Challenge of Self Marketing and Personal Branding",
        "uri": "https://doi.org/10.1362/0267257054307381",
        "doi": "10.1362/0267257054307381",
    },
    {
        "key": "singhal-2012",
        "label": "Singhal (2012) — Introducing the Knowledge Graph: Things, Not Strings",
        "uri": "https://blog.google/products/search/introducing-knowledge-graph-things-not-strings/",
    },
    {
        "key": "stacey-1996",
        "label": "Stacey (1996) — Complexity and Creativity in Organizations",
        "uri": "https://eric.ed.gov/?id=ED397519",
    },
    {
        "key": "zhao-etal-2023",
        "label": "Zhao et al. (2023) — A Survey of Large Language Models",
        "uri": "https://doi.org/10.48550/arXiv.2303.18223",
        "doi": "10.48550/arXiv.2303.18223",
    },
]

# These are deliberately narrow, paper-level subject anchors supported by
# the paper's title/abstract. Add them only if ORKG already exposes the exact
# predicate "has subject"; do not mint a broad or improvised predicate.
SUBJECT_ANCHORS = [
    ("R2000483", "Digital Identity Optimization"),
    ("R2000487", "Entity"),
    ("R2000488", "Representation"),
    ("R2000489", "Interpretation"),
    ("R2000492", "Reconstruction"),
]

def get_all_statements(
    token: str,
    *,
    subject_id: str | None = None,
    predicate_id: str | None = None,
    object_id: str | None = None,
) -> list[dict]:
    found: list[dict] = []
    page = 0
    while True:
        params: dict[str, object] = {"page": page, "size": 100}
        if subject_id:
            params["subject_id"] = subject_id
        if predicate_id:
            params["predicate_id"] = predicate_id
        if object_id:
            params["object_id"] = object_id
        payload = common.get_json(
            f"{ORKG_BASE}/api/statements?{urlencode(params)}",
            headers=common.api_headers(token),
        )
        items = common.page_content(payload, "ORKG statement lookup")
        found.extend(items)
        page_info = payload.get("page") or payload.get("pageable") or {}
        total_pages = payload.get("totalPages")
        if total_pages is None and isinstance(page_info, dict):
            total_pages = page_info.get("totalPages")
        if total_pages is None:
            if len(items) < 100:
                break
        elif page + 1 >= int(total_pages):
            break
        page += 1
        if page > 1000:
            raise common.SafeFailure("ORKG statement pagination safety limit exceeded.")
    return found


def unique_ids(items: list[dict], field: str = "id") -> list[str]:
    values = []
    for item in items:
        value = item.get(field)
        if isinstance(value, str) and value:
            values.append(value)
    return sorted(set(values))


def lookup_doi_subjects(token: str, doi: str) -> set[str]:
    literals = common.find_literals_by_exact_label(token, doi, "xsd:string")
    subjects: set[str] = set()
    for literal_id in unique_ids(literals):
        statements = get_all_statements(
            token, predicate_id=DOI_PREDICATE_ID, object_id=literal_id
        )
        for statement in statements:
            subject = (statement.get("subject") or {}).get("id")
            if isinstance(subject, str) and subject.startswith("R"):
                subjects.add(subject)
    return subjects


def verify_resource(token: str, resource_id: str, expected_label: str | None = None) -> dict:
    resource = common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if resource.get("id") != resource_id:
        raise common.SafeFailure(f"ORKG resource read-back failed for {resource_id}.")
    if expected_label and resource.get("label") != expected_label:
        raise common.SafeFailure(
            f"ORKG resource {resource_id} has an unexpected label; identity conflict."
        )
    return resource


def resolve_reference(token: str, reference: dict) -> tuple[str, bool]:
    """Resolve existing citation target by ORKG ID, exact URI, or exact DOI."""
    if reference.get("resource_id"):
        entity = common.verify_entity(
            token,
            "resources",
            reference["resource_id"],
            reference["label"],
            expected_class="Dataset",
        )
        if entity.get("uri") not in (None, reference["uri"]):
            raise common.SafeFailure("Manifest Dataset URI conflicts with the configured DOI.")
        return reference["resource_id"], False

    uri_matches = common.find_resources_by_uri(token, reference["uri"])
    if len(uri_matches) > 1:
        raise common.SafeFailure(
            f"Multiple ORKG resources use exact source URI {reference['uri']!r}."
        )
    uri_id = uri_matches[0].get("id") if uri_matches else None

    doi_subjects: set[str] = set()
    if reference.get("doi"):
        doi_subjects = lookup_doi_subjects(token, reference["doi"])
        if len(doi_subjects) > 1:
            raise common.SafeFailure(
                f"DOI {reference['doi']} is attached to multiple ORKG resources."
            )

    doi_id = next(iter(doi_subjects), None)
    if uri_id and doi_id and uri_id != doi_id:
        raise common.SafeFailure(
            f"URI and DOI resolve to different ORKG resources for {reference['key']}."
        )

    existing_id = uri_id or doi_id
    if existing_id:
        verify_resource(token, existing_id)
        return existing_id, False

    label_matches = common.find_resources_by_exact_label(token, reference["label"])
    if label_matches:
        raise common.SafeFailure(
            f"An ORKG resource already uses the exact citation label for "
            f"{reference['key']}, but its canonical identity could not be verified."
        )
    return "", True


def create_reference_resource(token: str, reference: dict) -> str:
    resource_id = common.post_entity(
        token,
        "resources",
        {"label": reference["label"], "classes": [], "uri": reference["uri"]},
        "R",
        f"ORKG citation resource creation for {reference['key']}",
    )
    resource = verify_resource(token, resource_id, reference["label"])
    if resource.get("uri") != reference["uri"]:
        raise common.SafeFailure(
            f"New citation resource {resource_id} did not preserve its canonical URI."
        )
    return resource_id


def find_predicate(token: str, label: str) -> str | None:
    query = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    payload = common.get_json(
        f"{ORKG_BASE}/api/predicates?{query}",
        headers=common.api_headers(token),
    )
    matches = [
        item for item in common.page_content(payload, "ORKG predicate lookup")
        if (item.get("label") or "").casefold() == label.casefold()
    ]
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple exact ORKG predicates named {label!r}.")
    if not matches:
        return None
    predicate_id = matches[0].get("id")
    # ORKG supports both local P-identifiers and externally namespaced IDs
    # such as wikidata:P144 or dcterms:subject. Preserve the exact returned ID.
    if not isinstance(predicate_id, str) or not predicate_id.strip():
        raise common.SafeFailure(f"ORKG predicate {label!r} has no usable ID.")
    common.verify_entity(token, "predicates", predicate_id, label)
    print(f"VERIFIED_SUBJECT_PREDICATE: {predicate_id} — {label}")
    return predicate_id


def ensure_verified_edge(token: str, subject: str, predicate: str, object_id: str) -> dict:
    matches = [
        item for item in get_all_statements(
            token, subject_id=subject, predicate_id=predicate
        )
        if (item.get("object") or {}).get("id") == object_id
    ]
    if len(matches) > 1:
        raise common.SafeFailure(
            f"Duplicate ORKG statement already exists for {subject} --{predicate}--> {object_id}."
        )
    if matches:
        sid = matches[0].get("id")
        if not isinstance(sid, str) or not sid.startswith("S"):
            raise common.SafeFailure("Existing ORKG statement has no valid ID.")
        created = False
    else:
        sid = common.post_entity(
            token,
            "statements",
            common.statement_payload(subject, predicate, object_id),
            "S",
            "ORKG Conceptual Framework statement creation",
        )
        created = True
    common.verify_statement(token, sid, subject, predicate, object_id)
    return {"statement_id": sid, "created": created, "subject": subject,
            "predicate": predicate, "object": object_id}


def main() -> int:
    write_started = False
    try:
        print("ORKG Conceptual Framework citation enrichment — PRODUCTION")
        print(f"TARGET_PAPER: {PAPER_ID}")
        print("COMPARISON_GUARD: R2004571 is excluded and will not be modified.")

        token = common.obtain_token()
        user = common.get_json(f"{ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "resources", PAPER_ID, PAPER_TITLE, expected_class="Paper"
        )
        paper = common.get_json(
            f"{ORKG_BASE}/api/papers/{PAPER_ID}",
            headers={
                "Accept": "application/vnd.orkg.paper.v2+json",
                "Authorization": f"Bearer {token}",
            },
        )
        identifiers = paper.get("identifiers") or {}
        dois = identifiers.get("doi") or []
        if isinstance(dois, str):
            dois = [dois]
        if (
            paper.get("id") != PAPER_ID
            or paper.get("title") != PAPER_TITLE
            or PAPER_DOI not in dois
            or (paper.get("publication_info") or {}).get("url") != PAPER_URL
        ):
            raise common.SafeFailure(
                "Paper DOI/title/canonical URL preflight failed; no write performed."
            )

        common.verify_entity(token, "predicates", CITES_PREDICATE_ID, "Cites")
        common.verify_entity(token, "predicates", DOI_PREDICATE_ID, "doi")

        if len({item["key"] for item in REFERENCES}) != len(REFERENCES):
            raise common.SafeFailure("The reference list contains duplicate keys.")
        if len({item["uri"] for item in REFERENCES}) != len(REFERENCES):
            raise common.SafeFailure("The reference list contains duplicate canonical URIs.")

        # Resolve all citation targets before the first production write.
        resolved: dict[str, str] = {}
        missing: list[dict] = []
        for reference in REFERENCES:
            resource_id, needs_create = resolve_reference(token, reference)
            if needs_create:
                missing.append(reference)
            else:
                resolved[reference["key"]] = resource_id
            print(json.dumps({
                "preflight_reference": reference["key"],
                "resource_id": resource_id or None,
                "will_create_resource": needs_create,
                "uri": reference["uri"],
            }, ensure_ascii=False))

        current_citations = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=CITES_PREDICATE_ID
        )
        current_by_object: dict[str, list[str]] = {}
        for statement in current_citations:
            object_id = (statement.get("object") or {}).get("id")
            statement_id = statement.get("id")
            if isinstance(object_id, str) and isinstance(statement_id, str):
                current_by_object.setdefault(object_id, []).append(statement_id)
        for key, resource_id in resolved.items():
            if len(current_by_object.get(resource_id, [])) > 1:
                raise common.SafeFailure(
                    f"Duplicate existing Cites statements found for {key}."
                )

        # Subject links are optional and only use an already-existing exact predicate.
        subject_predicate_id = find_predicate(token, "has subject")
        subject_plan: list[tuple[str, str]] = []
        if subject_predicate_id:
            for concept_id, expected_label in SUBJECT_ANCHORS:
                common.verify_entity(
                    token, "resources", concept_id, expected_label,
                    expected_class="C139003"
                )
                subject_plan.append((concept_id, expected_label))
            existing_subjects = get_all_statements(
                token, subject_id=PAPER_ID, predicate_id=subject_predicate_id
            )
            counts: dict[str, int] = {}
            for statement in existing_subjects:
                object_id = (statement.get("object") or {}).get("id")
                if isinstance(object_id, str):
                    counts[object_id] = counts.get(object_id, 0) + 1
            if any(counts.get(concept_id, 0) > 1 for concept_id, _ in subject_plan):
                raise common.SafeFailure("Duplicate existing subject statements found.")
        else:
            print("SUBJECT_LINKS: skipped; ORKG has no exact existing 'has subject' predicate.")

        # All identity, predicate, and duplicate checks are complete. Writes below
        # are individually idempotent and immediately read back.
        write_started = True
        created_resources: list[dict] = []
        for reference in missing:
            resource_id = create_reference_resource(token, reference)
            resolved[reference["key"]] = resource_id
            created_resources.append({
                "key": reference["key"],
                "resource_id": resource_id,
                "uri": reference["uri"],
            })
            print(f"CREATED_REFERENCE_RESOURCE: {reference['key']} -> {resource_id}")

        citation_edges: list[dict] = []
        for reference in REFERENCES:
            resource_id = resolved[reference["key"]]
            edge = ensure_verified_edge(
                token, PAPER_ID, CITES_PREDICATE_ID, resource_id
            )
            edge["reference_key"] = reference["key"]
            citation_edges.append(edge)

            if reference.get("doi") and not reference.get("resource_id"):
                literal_id, _ = common.ensure_literal(
                    token, reference["doi"], "xsd:string"
                )
                doi_edge = ensure_verified_edge(
                    token, resource_id, DOI_PREDICATE_ID, literal_id
                )
                print(json.dumps({
                    "doi_statement": doi_edge,
                    "doi": reference["doi"],
                }, ensure_ascii=False))

        subject_edges: list[dict] = []
        if subject_predicate_id:
            for concept_id, _ in subject_plan:
                subject_edges.append(ensure_verified_edge(
                    token, PAPER_ID, subject_predicate_id, concept_id
                ))

        final_paper = common.verify_entity(
            token, "resources", PAPER_ID, PAPER_TITLE, expected_class="Paper"
        )
        if final_paper.get("id") != PAPER_ID:
            raise common.SafeFailure("Final Paper identity read-back failed.")

        final_citations = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=CITES_PREDICATE_ID
        )
        final_cited_ids = {
            (statement.get("object") or {}).get("id")
            for statement in final_citations
        }
        missing_edges = [
            reference["key"] for reference in REFERENCES
            if resolved[reference["key"]] not in final_cited_ids
        ]
        if missing_edges:
            raise common.SafeFailure(
                "Final Cites read-back is missing references: " + ", ".join(missing_edges)
            )

        print("ORKG_ENRICHMENT_RESULT: SUCCESS")
        print(json.dumps({
            "paper_id": PAPER_ID,
            "paper_url": f"{ORKG_BASE}/resource/{PAPER_ID}",
            "comparison_untouched": "R2004571",
            "references_in_published_v1_1_bibliography": len(REFERENCES),
            "citation_edges_verified": len(REFERENCES),
            "citation_edges_created_this_run": sum(
                1 for edge in citation_edges if edge["created"]
            ),
            "reference_resources_created_this_run": len(created_resources),
            "created_resources": created_resources,
            "subject_predicate_id": subject_predicate_id,
            "subject_edges_verified": len(subject_edges),
            "citation_edges": citation_edges,
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"ORKG_ENRICHMENT_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: at least one idempotent write may have "
                "completed. Check exact DOI/URI and statement identities before any retry.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            "ORKG_ENRICHMENT_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: at least one idempotent write may have "
                "completed. Check exact DOI/URI and statement identities before any retry.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
# [ORKG_WRITE] Execute source-verified Conceptual Framework citation enrichment.
