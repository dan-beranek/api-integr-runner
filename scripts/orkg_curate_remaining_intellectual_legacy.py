#!/usr/bin/env python3
"""Add the four remaining Manifest intellectual-legacy works as further reading."""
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

DIO_CONTRIBUTION_ID = "R2004570"
DIO_CONTRIBUTION_LABEL = "DIO as characterized in Beránek (2026), Chapter 2"
MULTILATERAL_CONTRIBUTION_ID = "R2005055"
MULTILATERAL_CONTRIBUTION_LABEL = (
    "Multilateral digital identity structures for multi-product entities"
)

PAPER_CONTRIBUTION_PREDICATE = "P31"
CITES_PREDICATE = "P121000"
FURTHER_READING_PREDICATE = "P234000"
AUTHOR_PREDICATE = "wikidata:P50"
DESCRIPTION_PREDICATE = "description"
PERSON_CLASS = "C11003"

AUTHORS = {
    "gramsci": {
        "label": "Antonio Gramsci",
        "uri": "http://www.wikidata.org/entity/Q83003",
    },
    "althusser": {
        "label": "Louis Althusser",
        "uri": "http://www.wikidata.org/entity/Q184169",
    },
    "foucault": {
        "label": "Michel Foucault",
        "uri": "http://www.wikidata.org/entity/Q44272",
    },
    "baudrillard": {
        "label": "Jean Baudrillard",
        "uri": "http://www.wikidata.org/entity/Q182847",
    },
}

READING = [
    {
        "key": "gramsci-prison-notebooks-volume-3",
        "label": "Gramsci (2007) — Prison Notebooks, Volume 3",
        "uri": "https://cup.columbia.edu/book/prison-notebooks/9780231139441/",
        "author": "gramsci",
        "rationale": (
            "Contribution-scoped further reading, not a citation or claim of direct influence. "
            "The Manifest explicitly names Gramsci's concept of hegemony and applies it as a "
            "theoretical lens to struggles for position within search engines and users' minds. "
            "Volume 3 of the Columbia critical edition develops hegemony, civil society, and the "
            "state. The recommendation invites comparison with digital visibility and the "
            "contestation of meaning; it does not equate political hegemony with search ranking."
        ),
    },
    {
        "key": "althusser-lenin-and-philosophy",
        "label": (
            "Althusser (1970/1971; 2001 edition) — Lenin and Philosophy and Other Essays"
        ),
        "uri": "https://monthlyreview.org/9781583670392/",
        "author": "althusser",
        "rationale": (
            "Contribution-scoped further reading, not a citation or claim of direct influence. "
            "The collection includes 'Ideology and Ideological State Apparatuses', first "
            "published in La Pensée in 1970 and translated in the 1971 English collection. "
            "The Manifest explicitly names interpellation. The work offers a critical lens for "
            "examining how systems address and position subjects; this does not assert that "
            "search engines are literally ideological state apparatuses."
        ),
    },
    {
        "key": "foucault-power-knowledge",
        "label": (
            "Foucault (1980) — Power/Knowledge: Selected Interviews and Other Writings, "
            "1972–1977"
        ),
        "uri": (
            "https://www.penguinrandomhouse.com/books/55032/powerknowledge-by-michel-foucault/"
            "9780394739540/"
        ),
        "author": "foucault",
        "rationale": (
            "Contribution-scoped further reading, not a citation or claim of direct influence. "
            "The Manifest explicitly identifies Foucault's power/knowledge perspective as part "
            "of its theoretical background. This collection offers a critical lens for examining "
            "how knowledge production, truth claims, authority, and power condition which "
            "representations become legible or credible. It is not empirical evidence about any "
            "specific search or AI system."
        ),
    },
    {
        "key": "baudrillard-simulacra-simulation",
        "label": (
            "Baudrillard (1981; English translation 1994) — Simulacra and Simulation"
        ),
        "uri": "https://doi.org/10.3998/mpub.9904",
        "author": "baudrillard",
        "rationale": (
            "Contribution-scoped further reading, not a citation or claim of direct influence. "
            "The Manifest explicitly names Baudrillard's simulacra and connects this theoretical "
            "line to digital identity as an emergent object that may precede its physical reality. "
            "The work provides a critical lens for examining autonomous and referentially unstable "
            "representations; it does not imply that every digital identity is a simulacrum."
        ),
    },
]

EXPECTED_PAPER_READING_BEFORE = {
    "R2005015", "R2005016", "R2005017", "R2005018"
}
EXPECTED_DIO_READING_BEFORE = {"R2005015", "R2005016", "R2005018"}
EXPECTED_MULTILATERAL_READING = {"R2005017"}
EXPECTED_CITES = 16


def all_statements(
    token: str,
    *,
    subject_id: str | None = None,
    predicate_id: str | None = None,
) -> list[dict]:
    found: list[dict] = []
    page = 0
    while True:
        params: dict[str, object] = {"page": page, "size": 100}
        if subject_id:
            params["subject_id"] = subject_id
        if predicate_id:
            params["predicate_id"] = predicate_id
        payload = common.get_json(
            f"{ORKG_BASE}/api/statements?{urlencode(params)}",
            headers=common.api_headers(token),
        )
        items = common.page_content(payload, "ORKG statement lookup")
        found.extend(items)
        total_pages = payload.get("totalPages")
        if total_pages is None:
            page_obj = payload.get("page") or payload.get("pageable") or {}
            total_pages = (
                page_obj.get("totalPages") if isinstance(page_obj, dict) else None
            )
        if total_pages is None:
            if len(items) < 100:
                break
        elif page + 1 >= int(total_pages):
            break
        page += 1
        if page > 1000:
            raise common.SafeFailure("ORKG statement pagination safety limit exceeded.")
    return found


def exact_object_ids(rows: list[dict]) -> set[str]:
    return {
        (row.get("object") or {}).get("id")
        for row in rows
        if isinstance((row.get("object") or {}).get("id"), str)
    }


def ensure_edge(
    token: str, subject_id: str, predicate_id: str, object_id: str
) -> dict:
    existing = [
        row for row in all_statements(
            token, subject_id=subject_id, predicate_id=predicate_id
        )
        if (row.get("object") or {}).get("id") == object_id
    ]
    if len(existing) > 1:
        raise common.SafeFailure(
            f"Duplicate edge exists: {subject_id} --{predicate_id}--> {object_id}."
        )
    if existing:
        statement_id = existing[0].get("id")
        created = False
    else:
        statement_id = common.post_entity(
            token,
            "statements",
            common.statement_payload(subject_id, predicate_id, object_id),
            "S",
            "Create Manifest intellectual-legacy further-reading edge",
        )
        created = True
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, object_id
    )
    return {
        "statement_id": statement_id,
        "subject_id": subject_id,
        "predicate_id": predicate_id,
        "object_id": object_id,
        "created": created,
    }


def resolve_existing_author(token: str, key: str) -> str:
    author = AUTHORS[key]
    matches = common.find_resources_by_uri(token, author["uri"])
    if len(matches) != 1:
        raise common.SafeFailure(
            f"Expected exactly one ORKG Person for {author['label']} URI; "
            f"found {len(matches)}."
        )
    author_id = matches[0].get("id")
    if not isinstance(author_id, str) or not author_id.startswith("R"):
        raise common.SafeFailure(f"{author['label']} URI did not resolve to a resource.")
    entity = common.verify_entity(
        token, "resources", author_id, author["label"], expected_class=PERSON_CLASS
    )
    if entity.get("uri") != author["uri"]:
        raise common.SafeFailure(f"{author['label']} URI read-back mismatch.")
    return author_id


def resolve_or_create_work(token: str, item: dict) -> tuple[str, bool]:
    matches = common.find_resources_by_uri(token, item["uri"])
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple ORKG resources use {item['uri']!r}.")
    if matches:
        resource_id = matches[0].get("id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise common.SafeFailure("Existing work resource has no valid ID.")
        entity = common.get_json(
            f"{ORKG_BASE}/api/resources/{resource_id}",
            headers=common.api_headers(token),
        )
        if (
            entity.get("id") != resource_id
            or entity.get("label") != item["label"]
            or entity.get("uri") != item["uri"]
        ):
            raise common.SafeFailure(
                f"Existing resource for {item['key']} does not match exact ID/label/URI."
            )
        return resource_id, False

    label_matches = common.find_resources_by_exact_label(token, item["label"])
    if label_matches:
        raise common.SafeFailure(
            f"Exact label {item['label']!r} exists without the expected URI."
        )
    resource_id = common.post_entity(
        token,
        "resources",
        {"label": item["label"], "classes": [], "uri": item["uri"]},
        "R",
        f"Create further-reading resource {item['key']}",
    )
    entity = common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if (
        entity.get("id") != resource_id
        or entity.get("label") != item["label"]
        or entity.get("uri") != item["uri"]
    ):
        raise common.SafeFailure(
            f"New resource for {item['key']} failed exact identity read-back."
        )
    return resource_id, True


def main() -> int:
    write_started = False
    try:
        print("ORKG — Curate remaining Manifest Intellectual Legacy works")
        print(f"PAPER: {PAPER_ID}")
        print(f"DIO_CONTRIBUTION: {DIO_CONTRIBUTION_ID}")
        print("MANIFEST_PROVENANCE: explicit Intellectual Legacy acknowledgement.")
        print("RELATION: recommended further reading; not formal citations.")

        token = common.obtain_token()
        user = common.get_json(
            f"{ORKG_BASE}/api/user", headers=common.api_headers(token)
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        common.verify_entity(
            token, "resources", PAPER_ID, PAPER_TITLE, expected_class="Paper"
        )
        metadata = common.get_json(
            f"{ORKG_BASE}/api/papers/{PAPER_ID}",
            headers={
                "Accept": "application/vnd.orkg.paper.v2+json",
                "Authorization": f"Bearer {token}",
            },
        )
        dois = (metadata.get("identifiers") or {}).get("doi") or []
        if isinstance(dois, str):
            dois = [dois]
        if (
            metadata.get("id") != PAPER_ID
            or PAPER_DOI not in dois
            or (metadata.get("publication_info") or {}).get("url") != PAPER_URL
        ):
            raise common.SafeFailure("Paper DOI/URL preflight failed.")

        common.verify_entity(
            token, "resources", DIO_CONTRIBUTION_ID,
            DIO_CONTRIBUTION_LABEL, expected_class="Contribution"
        )
        common.verify_entity(
            token, "resources", MULTILATERAL_CONTRIBUTION_ID,
            MULTILATERAL_CONTRIBUTION_LABEL, expected_class="Contribution"
        )
        common.verify_entity(
            token, "predicates", PAPER_CONTRIBUTION_PREDICATE, "contribution"
        )
        common.verify_entity(
            token, "predicates", CITES_PREDICATE, "Cites"
        )
        common.verify_entity(
            token, "predicates", FURTHER_READING_PREDICATE,
            "recommended further reading"
        )
        common.verify_entity(token, "predicates", AUTHOR_PREDICATE, "author")
        common.verify_entity(token, "predicates", DESCRIPTION_PREDICATE, "description")

        paper_contributions = all_statements(
            token, subject_id=PAPER_ID, predicate_id=PAPER_CONTRIBUTION_PREDICATE
        )
        if not {
            DIO_CONTRIBUTION_ID, MULTILATERAL_CONTRIBUTION_ID
        }.issubset(exact_object_ids(paper_contributions)):
            raise common.SafeFailure("Expected DIO and multilateral Contributions are not attached.")

        # Resolve all author identities and every existing work URI before writes.
        author_ids = {
            key: resolve_existing_author(token, key) for key in AUTHORS
        }
        print(json.dumps({
            "verified_authors": {
                key: {"id": author_ids[key], "label": AUTHORS[key]["label"],
                      "uri": AUTHORS[key]["uri"]}
                for key in AUTHORS
            }
        }, ensure_ascii=False))

        work_ids: dict[str, str] = {}
        missing_works: list[dict] = []
        for item in READING:
            matches = common.find_resources_by_uri(token, item["uri"])
            if len(matches) > 1:
                raise common.SafeFailure(
                    f"Multiple ORKG resources use {item['uri']!r}."
                )
            if matches:
                resource_id = matches[0].get("id")
                if not isinstance(resource_id, str) or not resource_id.startswith("R"):
                    raise common.SafeFailure(f"{item['key']} resource has no valid ID.")
                entity = common.get_json(
                    f"{ORKG_BASE}/api/resources/{resource_id}",
                    headers=common.api_headers(token),
                )
                if (
                    entity.get("id") != resource_id
                    or entity.get("label") != item["label"]
                    or entity.get("uri") != item["uri"]
                ):
                    raise common.SafeFailure(
                        f"{item['key']} resource failed exact identity preflight."
                    )
                work_ids[item["key"]] = resource_id
            else:
                if common.find_resources_by_exact_label(token, item["label"]):
                    raise common.SafeFailure(
                        f"Exact work label {item['label']!r} exists without matching URI."
                    )
                missing_works.append(item)
            print(json.dumps({
                "work_preflight": item["key"],
                "resource_id": work_ids.get(item["key"]),
                "will_create": item in missing_works,
                "uri": item["uri"],
            }, ensure_ascii=False))

        current_citations = all_statements(
            token, subject_id=PAPER_ID, predicate_id=CITES_PREDICATE
        )
        current_cited = exact_object_ids(current_citations)
        if len(current_cited) != EXPECTED_CITES:
            raise common.SafeFailure(
                f"Expected {EXPECTED_CITES} formal citations; found {len(current_cited)}."
            )

        paper_reading_rows = all_statements(
            token, subject_id=PAPER_ID, predicate_id=FURTHER_READING_PREDICATE
        )
        paper_reading_before = exact_object_ids(paper_reading_rows)
        if paper_reading_before != EXPECTED_PAPER_READING_BEFORE:
            raise common.SafeFailure(
                "Paper-level further-reading set differs from the reviewed four-item baseline."
            )

        dio_reading_rows = all_statements(
            token, subject_id=DIO_CONTRIBUTION_ID,
            predicate_id=FURTHER_READING_PREDICATE
        )
        dio_reading_before = exact_object_ids(dio_reading_rows)
        if dio_reading_before != EXPECTED_DIO_READING_BEFORE:
            raise common.SafeFailure(
                "DIO Contribution-level further-reading set differs from the reviewed baseline."
            )

        multilateral_rows = all_statements(
            token, subject_id=MULTILATERAL_CONTRIBUTION_ID,
            predicate_id=FURTHER_READING_PREDICATE
        )
        multilateral_before = exact_object_ids(multilateral_rows)
        if multilateral_before != EXPECTED_MULTILATERAL_READING:
            raise common.SafeFailure(
                "Multilateral Contribution further-reading baseline differs from expected Aaker link."
            )

        # A recommended title must not be disguised as an existing formal citation.
        for item in READING:
            resolved = work_ids.get(item["key"])
            if resolved and resolved in current_cited:
                raise common.SafeFailure(
                    f"{item['key']} is already a formal citation; manual classification required."
                )

        write_started = True
        created_resources: list[dict] = []
        for item in missing_works:
            resource_id = common.post_entity(
                token,
                "resources",
                {"label": item["label"], "classes": [], "uri": item["uri"]},
                "R",
                f"Create further-reading resource {item['key']}",
            )
            entity = common.get_json(
                f"{ORKG_BASE}/api/resources/{resource_id}",
                headers=common.api_headers(token),
            )
            if (
                entity.get("id") != resource_id
                or entity.get("label") != item["label"]
                or entity.get("uri") != item["uri"]
            ):
                raise common.SafeFailure(
                    f"Created work {item['key']} failed exact identity read-back."
                )
            work_ids[item["key"]] = resource_id
            created_resources.append({
                "key": item["key"], "resource_id": resource_id, "uri": item["uri"]
            })

        author_edges: list[dict] = []
        description_edges: list[dict] = []
        paper_edges: list[dict] = []
        contribution_edges: list[dict] = []
        for item in READING:
            work_id = work_ids[item["key"]]
            author_id = author_ids[item["author"]]
            author_edges.append(
                ensure_edge(token, work_id, AUTHOR_PREDICATE, author_id)
            )
            literal_id, _ = common.ensure_literal(
                token, item["rationale"], "xsd:string"
            )
            description_edges.append(
                ensure_edge(token, work_id, DESCRIPTION_PREDICATE, literal_id)
            )
            paper_edges.append(
                ensure_edge(
                    token, PAPER_ID, FURTHER_READING_PREDICATE, work_id
                )
            )
            contribution_edges.append(
                ensure_edge(
                    token, DIO_CONTRIBUTION_ID, FURTHER_READING_PREDICATE, work_id
                )
            )

        final_citations = all_statements(
            token, subject_id=PAPER_ID, predicate_id=CITES_PREDICATE
        )
        final_cited = exact_object_ids(final_citations)
        if final_cited != current_cited:
            raise common.SafeFailure("Formal Cites set changed during further-reading enrichment.")

        final_paper_reading = exact_object_ids(all_statements(
            token, subject_id=PAPER_ID, predicate_id=FURTHER_READING_PREDICATE
        ))
        expected_final_paper_reading = EXPECTED_PAPER_READING_BEFORE | set(work_ids.values())
        if final_paper_reading != expected_final_paper_reading:
            raise common.SafeFailure("Paper-level further-reading set failed exact read-back.")

        final_dio_reading = exact_object_ids(all_statements(
            token, subject_id=DIO_CONTRIBUTION_ID,
            predicate_id=FURTHER_READING_PREDICATE
        ))
        expected_final_dio_reading = EXPECTED_DIO_READING_BEFORE | set(work_ids.values())
        if final_dio_reading != expected_final_dio_reading:
            raise common.SafeFailure("DIO Contribution further-reading set failed exact read-back.")

        final_multilateral = exact_object_ids(all_statements(
            token, subject_id=MULTILATERAL_CONTRIBUTION_ID,
            predicate_id=FURTHER_READING_PREDICATE
        ))
        if final_multilateral != EXPECTED_MULTILATERAL_READING:
            raise common.SafeFailure("Aaker multilateral Contribution link was changed unexpectedly.")

        print("ORKG_INTELLECTUAL_LEGACY_RESULT: SUCCESS")
        print(json.dumps({
            "paper_id": PAPER_ID,
            "dio_contribution_id": DIO_CONTRIBUTION_ID,
            "new_recommendations": [
                {
                    "key": item["key"],
                    "resource_id": work_ids[item["key"]],
                    "label": item["label"],
                    "author_id": author_ids[item["author"]],
                    "author": AUTHORS[item["author"]]["label"],
                    "uri": item["uri"],
                    "rationale": item["rationale"],
                }
                for item in READING
            ],
            "new_resources_created": created_resources,
            "author_edges_verified": len(author_edges),
            "rationale_descriptions_verified": len(description_edges),
            "paper_recommendation_edges_verified": len(paper_edges),
            "dio_contribution_recommendation_edges_verified": len(contribution_edges),
            "paper_level_further_reading_count": len(final_paper_reading),
            "dio_contribution_further_reading_count": len(final_dio_reading),
            "multilateral_contribution_aaker_link_preserved": True,
            "formal_cites_count_unchanged": len(final_cited),
            "seo_aio_contributions_untouched": True,
            "original_generic_dio_contribution_untouched": True,
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"ORKG_INTELLECTUAL_LEGACY_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect exact resource URIs and statement "
                "triples before retrying.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            "ORKG_INTELLECTUAL_LEGACY_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect exact resource URIs and statement "
                "triples before retrying.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add remaining Manifest intellectual-legacy reading paths.
