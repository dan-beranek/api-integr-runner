#!/usr/bin/env python3
"""Add a small, editorially curated further-reading path to ORKG Paper R2000437.

These works are NOT part of the Conceptual Framework's cited bibliography.
The script labels the links explicitly as "recommended further reading" and
stores a short rationale on each bibliographic resource. It does not touch the
SEO/AIO/DIO Comparison R2004571 or modify the Paper's 16 Cites statements.
All resource identities are resolved by exact canonical URI before writes.
"""
from __future__ import annotations

import json
import sys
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
COMPARISON_ID = "R2004571"

PREDICATE_LABEL = "recommended further reading"
AUTHOR_PREDICATE_ID = "wikidata:P50"
DESCRIPTION_PREDICATE_ID = "description"
PERSON_CLASS_ID = "C11003"

# Existing Manifest author resources (already verified in the 2026-12-18
# ORKG graph audit) and one additional author identity for David A. Aaker.
AUTHORS = {
    "laclau": {
        "id": "R2000443",
        "label": "Ernesto Laclau",
        "uri": "http://www.wikidata.org/entity/Q454802",
    },
    "mouffe": {
        "id": "R2000444",
        "label": "Chantal Mouffe",
        "uri": "http://www.wikidata.org/entity/Q236173",
    },
    "hall": {
        "id": "R2000447",
        "label": "Stuart Hall",
        "uri": "http://www.wikidata.org/entity/Q450741",
    },
    "derrida": {
        "id": "R2000449",
        "label": "Jacques Derrida",
        "uri": "http://www.wikidata.org/entity/Q130631",
    },
    "aaker": {
        "id": None,
        "label": "David Aaker",
        "uri": "http://www.wikidata.org/entity/Q1173491",
    },
}

# Deliberately limited to four works. The rationales are editorial annotations:
# none of these works is represented as a citation in the Conceptual Framework.
READING = [
    {
        "key": "laclau-mouffe-1985",
        "label": "Laclau & Mouffe (1985) — Hegemony and Socialist Strategy: Towards a Radical Democratic Politics",
        "uri": "https://www.versobooks.com/en-gb/products/1158-hegemony-and-socialist-strategy",
        "authors": ["laclau", "mouffe"],
        "rationale": (
            "Editorially recommended further reading; not cited in the Conceptual Framework. "
            "Provides theoretical background for articulation, floating signifiers, nodal points, "
            "and the temporary fixation of meaning. Most directly relevant to the Manifest's "
            "account of DIO's bottom-up conceptual articulation and latent discursive space."
        ),
    },
    {
        "key": "hall-1973",
        "label": "Hall (1973) — Encoding and Decoding in the Television Discourse",
        "uri": "https://epapers.bham.ac.uk/id/eprint/2962/1/Hall%2C_1973%2C_Encoding_and_Decoding_in_the_Television_Discourse.pdf",
        "authors": ["hall"],
        "rationale": (
            "Editorially recommended further reading; not cited in the Conceptual Framework. "
            "Offers a model of encoded messages and audience decoding that is useful for thinking "
            "about human-facing interpretation and differing stakeholder readings. The original "
            "television-discourse setting is a source of analogy, not a claim of direct equivalence "
            "with digital identity."
        ),
    },
    {
        "key": "aaker-2004",
        "label": "Aaker (2004) — Brand Portfolio Strategy: Creating Relevance, Differentiation, Energy, Leverage, and Clarity",
        "uri": "https://search.worldcat.org/title/53097170",
        "authors": ["aaker"],
        "rationale": (
            "Editorially recommended further reading; not cited in the Conceptual Framework and "
            "not a source of the DIO brand–category/segment–product model. Provides established "
            "brand-portfolio architecture, including master brands, subbrands, endorser brands, "
            "and brand extensions, as a comparative background for the paper's multilateral "
            "digital identity structures."
        ),
    },
    {
        "key": "derrida-1967-1976",
        "label": "Derrida (1967; English translation 1976) — Of Grammatology",
        "uri": "https://press.jhu.edu/books/title/54347/grammatology",
        "authors": ["derrida"],
        "rationale": (
            "Editorially recommended further reading; not cited in the Conceptual Framework. "
            "Provides a deeper theoretical route into deconstruction and the instability of "
            "meaning, relevant to the Manifest's semiotic-deconstruction method. It is an "
            "advanced theoretical extension, not a technical method for entity resolution."
        ),
    },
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


def lookup_predicate(token: str, label: str) -> str | None:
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
        raise common.SafeFailure(
            f"Multiple exact predicates named {label!r}; manual reconciliation required."
        )
    if not matches:
        return None
    predicate_id = matches[0].get("id")
    if not isinstance(predicate_id, str) or not predicate_id:
        raise common.SafeFailure(f"Existing predicate {label!r} has no usable ID.")
    common.verify_entity(token, "predicates", predicate_id, label)
    return predicate_id


def resolve_person(token: str, key: str) -> str | None:
    """Read-only identity resolution; never creates a Person during preflight."""
    author = AUTHORS[key]
    if author.get("id"):
        entity = common.verify_entity(
            token,
            "resources",
            author["id"],
            author["label"],
            expected_class=PERSON_CLASS_ID,
        )
        if entity.get("uri") != author["uri"]:
            raise common.SafeFailure(
                f"Existing author {author['label']!r} has a different canonical URI."
            )
        return author["id"]

    matches = common.find_resources_by_uri(token, author["uri"])
    if len(matches) > 1:
        raise common.SafeFailure(
            f"Multiple person resources use {author['uri']!r}."
        )
    if matches:
        item = matches[0]
        if PERSON_CLASS_ID not in (item.get("classes") or []):
            raise common.SafeFailure("David Aaker's URI is attached to a non-Person resource.")
        person_id = item.get("id")
        if not isinstance(person_id, str) or not person_id.startswith("R"):
            raise common.SafeFailure("David Aaker identity has no valid ORKG ID.")
        entity = common.verify_entity(
            token, "resources", person_id, item.get("label") or author["label"],
            expected_class=PERSON_CLASS_ID,
        )
        if entity.get("uri") != author["uri"]:
            raise common.SafeFailure("David Aaker's live Person URI did not verify.")
        return person_id

    label_matches = common.find_resources_by_exact_label(token, author["label"])
    if label_matches:
        raise common.SafeFailure(
            f"A resource labelled {author['label']!r} exists but has no verified matching URI."
        )
    return None


def create_person(token: str, key: str) -> str:
    author = AUTHORS[key]
    person_id = common.post_entity(
        token,
        "resources",
        {
            "label": author["label"],
            "classes": [PERSON_CLASS_ID],
            "uri": author["uri"],
        },
        "R",
        f"Create Wikidata-identified author resource for {author['label']}",
    )
    entity = common.get_json(
        f"{ORKG_BASE}/api/resources/{person_id}",
        headers=common.api_headers(token),
    )
    if (
        entity.get("id") != person_id
        or entity.get("uri") != author["uri"]
        or PERSON_CLASS_ID not in (entity.get("classes") or [])
    ):
        raise common.SafeFailure(
            f"New {author['label']} Person failed identity read-back."
        )
    return person_id


def resolve_work(token: str, item: dict) -> tuple[str, bool]:
    matches = common.find_resources_by_uri(token, item["uri"])
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple ORKG resources use {item['uri']!r}.")
    if matches:
        entity_id = matches[0].get("id")
        if not isinstance(entity_id, str) or not entity_id.startswith("R"):
            raise common.SafeFailure("Existing reading resource has no valid ORKG ID.")
        entity = common.get_json(
            f"{ORKG_BASE}/api/resources/{entity_id}",
            headers=common.api_headers(token),
        )
        if entity.get("id") != entity_id or entity.get("uri") != item["uri"]:
            raise common.SafeFailure("Existing reading resource failed exact URI read-back.")
        return entity_id, False

    label_matches = common.find_resources_by_exact_label(token, item["label"])
    if label_matches:
        raise common.SafeFailure(
            f"An ORKG resource already uses the reading label {item['label']!r} "
            "but its URI could not be verified."
        )
    return "", True


def ensure_edge(
    token: str, subject_id: str, predicate_id: str, object_id: str
) -> dict:
    matches = [
        item for item in get_all_statements(
            token, subject_id=subject_id, predicate_id=predicate_id
        )
        if (item.get("object") or {}).get("id") == object_id
    ]
    if len(matches) > 1:
        raise common.SafeFailure(
            f"Duplicate statement already exists: {subject_id} --{predicate_id}--> {object_id}."
        )
    if matches:
        statement_id = matches[0].get("id")
        if not isinstance(statement_id, str) or not statement_id.startswith("S"):
            raise common.SafeFailure("Existing statement has no valid ID.")
        created = False
    else:
        statement_id = common.post_entity(
            token,
            "statements",
            common.statement_payload(subject_id, predicate_id, object_id),
            "S",
            "Create editorially labelled ORKG further-reading statement",
        )
        created = True
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, object_id
    )
    return {
        "statement_id": statement_id,
        "created": created,
        "subject": subject_id,
        "predicate": predicate_id,
        "object": object_id,
    }


def main() -> int:
    write_started = False
    try:
        print("ORKG — Editorial further-reading links for the DIO Conceptual Framework")
        print(f"TARGET_PAPER: {PAPER_ID}")
        print(f"COMPARISON_GUARD: {COMPARISON_ID} (excluded)")
        print("BIBLIOGRAPHY_GUARD: recommendations are NOT citations.")

        token = common.obtain_token()
        user = common.get_json(
            f"{ORKG_BASE}/api/user", headers=common.api_headers(token)
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        paper = common.verify_entity(
            token, "resources", PAPER_ID, PAPER_TITLE, expected_class="Paper"
        )
        paper_metadata = common.get_json(
            f"{ORKG_BASE}/api/papers/{PAPER_ID}",
            headers={
                "Accept": "application/vnd.orkg.paper.v2+json",
                "Authorization": f"Bearer {token}",
            },
        )
        dois = (paper_metadata.get("identifiers") or {}).get("doi") or []
        if isinstance(dois, str):
            dois = [dois]
        if (
            paper_metadata.get("id") != PAPER_ID
            or PAPER_DOI not in dois
            or (paper_metadata.get("publication_info") or {}).get("url") != PAPER_URL
        ):
            raise common.SafeFailure("Conceptual Framework DOI/URL preflight failed.")

        if len({item["key"] for item in READING}) != len(READING):
            raise common.SafeFailure("Reading list contains duplicate keys.")
        if len({item["uri"] for item in READING}) != len(READING):
            raise common.SafeFailure("Reading list contains duplicate URIs.")

        # Resolve all identities and predicates before the first write.
        resolved_authors: dict[str, str] = {}
        missing_authors: list[str] = []
        for key in sorted({author for item in READING for author in item["authors"]}):
            author_id = resolve_person(token, key)
            if author_id is None:
                missing_authors.append(key)
            else:
                resolved_authors[key] = author_id
            print(json.dumps({
                "author_preflight": key,
                "resource_id": author_id,
                "will_create": author_id is None,
            }, ensure_ascii=False))

        resolved_works: dict[str, str] = {}
        missing_works: list[dict] = []
        for item in READING:
            work_id, needs_create = resolve_work(token, item)
            if needs_create:
                missing_works.append(item)
            else:
                resolved_works[item["key"]] = work_id
            print(json.dumps({
                "work_preflight": item["key"],
                "resource_id": work_id or None,
                "will_create": needs_create,
                "uri": item["uri"],
            }, ensure_ascii=False))

        citation_predicate = "P121000"
        common.verify_entity(token, "predicates", citation_predicate, "Cites")
        current_citations = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=citation_predicate
        )
        current_cited = {
            (row.get("object") or {}).get("id") for row in current_citations
        }

        # The existing bibliography resources in the live Cites layer are never
        # converted to recommendations, and the new works are never Cites targets.
        predicate_id = lookup_predicate(token, PREDICATE_LABEL)
        existing_recommendations = (
            get_all_statements(token, subject_id=PAPER_ID, predicate_id=predicate_id)
            if predicate_id else []
        )
        existing_objects = [
            (row.get("object") or {}).get("id") for row in existing_recommendations
        ]
        for work_id in resolved_works.values():
            if work_id in current_cited:
                raise common.SafeFailure(
                    "A proposed further-reading work is already in the Paper's formal Cites list; "
                    "manual classification is required."
                )
            if existing_objects.count(work_id) > 1:
                raise common.SafeFailure("Duplicate editorial recommendation already exists.")

        # Verify the existing authorship predicate and description predicate.
        common.verify_entity(token, "predicates", AUTHOR_PREDICATE_ID, "author")
        common.verify_entity(
            token, "predicates", DESCRIPTION_PREDICATE_ID, "description"
        )

        write_started = True
        predicate_created = False
        if predicate_id is None:
            predicate_id = common.post_entity(
                token,
                "predicates",
                {"label": PREDICATE_LABEL},
                "P",
                f"Create explicit editorial relation predicate {PREDICATE_LABEL!r}",
            )
            common.verify_entity(token, "predicates", predicate_id, PREDICATE_LABEL)
            predicate_created = True

        created_people: list[dict] = []
        for key in missing_authors:
            person_id = create_person(token, key)
            resolved_authors[key] = person_id
            created_people.append({
                "key": key, "resource_id": person_id, "created": True
            })

        created_work_resources: list[dict] = []
        for item in missing_works:
            work_id = common.post_entity(
                token,
                "resources",
                {"label": item["label"], "classes": [], "uri": item["uri"]},
                "R",
                f"Create further-reading resource {item['key']}",
            )
            entity = common.get_json(
                f"{ORKG_BASE}/api/resources/{work_id}",
                headers=common.api_headers(token),
            )
            if (
                entity.get("id") != work_id
                or entity.get("label") != item["label"]
                or entity.get("uri") != item["uri"]
            ):
                raise common.SafeFailure(
                    f"New reading resource {item['key']} failed exact identity read-back."
                )
            resolved_works[item["key"]] = work_id
            created_work_resources.append({
                "key": item["key"], "resource_id": work_id, "uri": item["uri"]
            })

        authorship_edges: list[dict] = []
        recommendation_edges: list[dict] = []
        rationale_edges: list[dict] = []
        for item in READING:
            work_id = resolved_works[item["key"]]
            for author_key in item["authors"]:
                author_id = resolved_authors[author_key]
                authorship_edges.append(
                    ensure_edge(token, work_id, AUTHOR_PREDICATE_ID, author_id)
                )
            literal_id, _ = common.ensure_literal(
                token, item["rationale"], "xsd:string"
            )
            rationale_edges.append(
                ensure_edge(token, work_id, DESCRIPTION_PREDICATE_ID, literal_id)
            )
            recommendation_edges.append(
                ensure_edge(token, PAPER_ID, predicate_id, work_id)
            )

        # Verify that every curated recommendation exists and that every formal
        # Cites target remains a separate, unchanged list of resources.
        final_recommendations = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=predicate_id
        )
        final_recommended = {
            (row.get("object") or {}).get("id") for row in final_recommendations
        }
        missing = [
            item["key"] for item in READING
            if resolved_works[item["key"]] not in final_recommended
        ]
        if missing:
            raise common.SafeFailure(
                "Final read-back is missing recommendations: " + ", ".join(missing)
            )

        final_citations = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=citation_predicate
        )
        final_cited = {
            (row.get("object") or {}).get("id") for row in final_citations
        }
        if final_cited != current_cited:
            raise common.SafeFailure(
                "The formal Cites target set changed during further-reading enrichment."
            )

        print("ORKG_READING_ENRICHMENT_RESULT: SUCCESS")
        print(json.dumps({
            "paper_id": PAPER_ID,
            "comparison_untouched": COMPARISON_ID,
            "relation_predicate": predicate_id,
            "relation_predicate_created": predicate_created,
            "recommendations": [
                {"key": item["key"], "resource_id": resolved_works[item["key"]],
                 "uri": item["uri"], "rationale": item["rationale"]}
                for item in READING
            ],
            "new_author_resources": created_people,
            "new_work_resources": created_work_resources,
            "authorship_edges_verified": len(authorship_edges),
            "rationale_descriptions_verified": len(rationale_edges),
            "recommended_reading_edges_verified": len(recommendation_edges),
            "formal_cites_target_count_unchanged": len(final_cited),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"ORKG_READING_ENRICHMENT_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect exact URI/statement identities "
                "before retrying; the script never retries ambiguous writes.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            "ORKG_READING_ENRICHMENT_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect exact URI/statement identities "
                "before retrying; the script never retries ambiguous writes.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Trigger the guarded editorial further-reading enrichment.
