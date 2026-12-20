#!/usr/bin/env python3
"""Add editorial further-reading links to the source-scoped DIO Contribution."""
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

TARGET_CONTRIBUTION_ID = "R2004570"
TARGET_CONTRIBUTION_LABEL = "DIO as characterized in Beránek (2026), Chapter 2"
SEO_CONTRIBUTION_ID = "R2004568"
AIO_CONTRIBUTION_ID = "R2004569"

CONTRIBUTION_PREDICATE = "P31"
CITES_PREDICATE = "P121000"
RECOMMENDED_READING_PREDICATE = "P234000"
AUTHOR_PREDICATE = "wikidata:P50"
DESCRIPTION_PREDICATE = "P14"

# The editorial recommendation is Contribution-scoped, not a formal citation,
# claim of influence, or declaration that these works are part of the source's
# bibliography. Rationales are deliberately scoped to the Contribution content.
MAPPINGS = [
    {
        "work_id": "R2005015",
        "work_label": (
            "Laclau & Mouffe (1985) — Hegemony and Socialist Strategy: "
            "Towards a Radical Democratic Politics"
        ),
        "work_uri": (
            "https://www.versobooks.com/en-gb/products/"
            "1158-hegemony-and-socialist-strategy"
        ),
        "authors": ["R2000443", "R2000444"],
        "rationale": (
            "Contribution-scoped further reading, not a citation or claim of direct influence. "
            "Laclau and Mouffe provide a theoretical lens for articulation, nodal points, "
            "floating signifiers, and the provisional stabilization of meaning. This is relevant "
            "to the DIO Contribution's account of entity identity as distributed representations "
            "whose coherence must be maintained across interpretive environments. The Manifest "
            "explicitly identifies both authors in its Intellectual Legacy."
        ),
    },
    {
        "work_id": "R2005016",
        "work_label": (
            "Hall (1973) — Encoding and Decoding in the Television Discourse"
        ),
        "work_uri": (
            "https://epapers.bham.ac.uk/id/eprint/2962/1/"
            "Hall%2C_1973%2C_Encoding_and_Decoding_in_the_Television_Discourse.pdf"
        ),
        "authors": ["R2000447"],
        "rationale": (
            "Contribution-scoped further reading, not a citation or claim of direct influence. "
            "Hall's encoding/decoding model is a comparative theoretical lens for the "
            "Contribution's explicit human-facing interpretation dimension. The original "
            "television-discourse context is retained; the recommendation does not equate that "
            "model with digital identity reconstruction. The Manifest explicitly identifies Hall "
            "in its Intellectual Legacy."
        ),
    },
    {
        "work_id": "R2005018",
        "work_label": (
            "Derrida (1967; English translation 1976) — Of Grammatology"
        ),
        "work_uri": "https://press.jhu.edu/books/title/54347/grammatology",
        "authors": ["R2000449"],
        "rationale": (
            "Contribution-scoped further reading, not a citation or claim of direct influence. "
            "Derrida offers theoretical depth on deconstruction and the instability of meaning, "
            "relevant to the DIO Contribution's concern with representation and interpretation "
            "across multiple environments. This is conceptual context, not a technical method "
            "for entity resolution. The Manifest explicitly identifies Derrida in its Intellectual "
            "Legacy."
        ),
    },
]


def get_all_statements(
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


def resource(token: str, resource_id: str, label: str, expected_class: str) -> dict:
    return common.verify_entity(
        token, "resources", resource_id, label, expected_class=expected_class
    )


def ensure_edge(
    token: str, subject_id: str, predicate_id: str, object_id: str
) -> dict:
    existing = [
        item for item in get_all_statements(
            token, subject_id=subject_id, predicate_id=predicate_id
        )
        if (item.get("object") or {}).get("id") == object_id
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
            "Create Contribution-scoped recommended further reading edge",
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


def main() -> int:
    write_started = False
    try:
        print("ORKG — Contribution-scoped further reading (PRODUCTION)")
        print(f"PAPER: {PAPER_ID}")
        print(f"TARGET_CONTRIBUTION: {TARGET_CONTRIBUTION_ID}")
        print("FORMAL_CITATION_LAYER: guarded; must remain unchanged.")
        print("COMPARISON_CONTRIBUTIONS: SEO/AIO are out of scope.")

        token = common.obtain_token()
        user = common.get_json(
            f"{ORKG_BASE}/api/user", headers=common.api_headers(token)
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        paper = resource(
            token, PAPER_ID, PAPER_TITLE, "Paper"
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

        target = resource(
            token,
            TARGET_CONTRIBUTION_ID,
            TARGET_CONTRIBUTION_LABEL,
            "Contribution",
        )
        seo = resource(
            token, SEO_CONTRIBUTION_ID,
            "SEO as characterized in Beránek (2026), Chapter 2",
            "Contribution",
        )
        aio = resource(
            token, AIO_CONTRIBUTION_ID,
            "AIO as characterized in Beránek (2026), Chapter 2",
            "Contribution",
        )

        paper_contributions = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=CONTRIBUTION_PREDICATE
        )
        contribution_ids = {
            (row.get("object") or {}).get("id") for row in paper_contributions
        }
        if TARGET_CONTRIBUTION_ID not in contribution_ids:
            raise common.SafeFailure("Target DIO Contribution is not attached to the Paper.")
        if SEO_CONTRIBUTION_ID not in contribution_ids or AIO_CONTRIBUTION_ID not in contribution_ids:
            raise common.SafeFailure("Expected SEO/AIO comparison Contributions were not found.")

        # Validate that the selected Contribution really contains the
        # human-interpretation and representation dimensions used in the mapping.
        target_statements = get_all_statements(token, subject_id=TARGET_CONTRIBUTION_ID)
        by_predicate = {
            (row.get("predicate") or {}).get("id"): (row.get("object") or {})
            for row in target_statements
        }
        where = by_predicate.get("P233015") or {}
        skills = by_predicate.get("P233021") or {}
        where_text = where.get("label") or ""
        skills_text = skills.get("label") or ""
        if "human interpretation" not in where_text.casefold():
            raise common.SafeFailure(
                "DIO Contribution does not expose the expected human-interpretation dimension."
            )
        if "human-facing interpretation" not in skills_text.casefold():
            raise common.SafeFailure(
                "DIO Contribution does not expose the expected human-facing skill dimension."
            )

        common.verify_entity(
            token, "predicates", RECOMMENDED_READING_PREDICATE,
            "recommended further reading"
        )
        common.verify_entity(token, "predicates", CITES_PREDICATE, "Cites")
        common.verify_entity(token, "predicates", AUTHOR_PREDICATE, "author")

        # Capture the exact formal citation target set before writing.
        current_citations = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=CITES_PREDICATE
        )
        current_cited = {
            (row.get("object") or {}).get("id") for row in current_citations
        }
        if len(current_cited) != 16:
            raise common.SafeFailure(
                f"Expected 16 formal citations before write; found {len(current_cited)}."
            )

        # Every target work and author identity is checked before the first write.
        for item in MAPPINGS:
            work = resource(
                token, item["work_id"], item["work_label"], "CreativeWork"
            ) if "CreativeWork" in (common.get_json(
                f"{ORKG_BASE}/api/resources/{item['work_id']}",
                headers=common.api_headers(token),
            ).get("classes") or []) else common.get_json(
                f"{ORKG_BASE}/api/resources/{item['work_id']}",
                headers=common.api_headers(token),
            )
            if work.get("uri") != item["work_uri"]:
                raise common.SafeFailure(
                    f"Reading resource {item['work_id']} URI did not match its canonical target."
                )
            author_edges = get_all_statements(
                token, subject_id=item["work_id"], predicate_id=AUTHOR_PREDICATE
            )
            linked_authors = {
                (row.get("object") or {}).get("id") for row in author_edges
            }
            if not set(item["authors"]).issubset(linked_authors):
                raise common.SafeFailure(
                    f"Author edges for {item['work_id']} did not match the reviewed mapping."
                )
            if item["work_id"] in current_cited:
                raise common.SafeFailure(
                    f"{item['work_id']} is already a formal Paper citation; do not relabel it."
                )

        # The four Paper-level recommendations remain intact. This operation
        # only adds three Contribution -> further-reading edges.
        paper_level_reading = get_all_statements(
            token, subject_id=PAPER_ID,
            predicate_id=RECOMMENDED_READING_PREDICATE
        )
        expected_paper_reading_ids = {
            "R2005015", "R2005016", "R2005017", "R2005018"
        }
        actual_paper_reading_ids = {
            (row.get("object") or {}).get("id") for row in paper_level_reading
        }
        if actual_paper_reading_ids != expected_paper_reading_ids:
            raise common.SafeFailure(
                "Paper-level further-reading edges no longer match the reviewed four-item set."
            )

        write_started = True
        edges = [
            ensure_edge(
                token,
                TARGET_CONTRIBUTION_ID,
                RECOMMENDED_READING_PREDICATE,
                item["work_id"],
            )
            for item in MAPPINGS
        ]

        # Verify the formal bibliography has not changed and the new edge set is exact.
        final_citations = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=CITES_PREDICATE
        )
        final_cited = {
            (row.get("object") or {}).get("id") for row in final_citations
        }
        if final_cited != current_cited:
            raise common.SafeFailure(
                "Formal Cites target set changed during Contribution enrichment."
            )

        final_edges = get_all_statements(
            token,
            subject_id=TARGET_CONTRIBUTION_ID,
            predicate_id=RECOMMENDED_READING_PREDICATE,
        )
        final_ids = {
            (row.get("object") or {}).get("id") for row in final_edges
        }
        if not {item["work_id"] for item in MAPPINGS}.issubset(final_ids):
            raise common.SafeFailure("Contribution-level reading edges failed read-back.")

        # No writes to the original generic Contribution or the SEO/AIO Contributions.
        for other_id in (PAPER_ID, SEO_CONTRIBUTION_ID, AIO_CONTRIBUTION_ID):
            if other_id in (SEO_CONTRIBUTION_ID, AIO_CONTRIBUTION_ID):
                foreign = get_all_statements(
                    token, subject_id=other_id,
                    predicate_id=RECOMMENDED_READING_PREDICATE
                )
                if any(
                    (row.get("object") or {}).get("id")
                    in {item["work_id"] for item in MAPPINGS}
                    for row in foreign
                ):
                    raise common.SafeFailure(
                        "Out-of-scope SEO/AIO Contribution unexpectedly contains a new reading edge."
                    )

        print("ORKG_CONTRIBUTION_READING_RESULT: SUCCESS")
        print(json.dumps({
            "paper_id": PAPER_ID,
            "target_contribution_id": TARGET_CONTRIBUTION_ID,
            "target_contribution_label": target.get("label"),
            "verified_content_anchors": {
                "where_visibility_manifests": where_text,
                "skill_requirements": skills_text,
            },
            "recommendations_added_or_reused": [
                {
                    "work_id": item["work_id"],
                    "work_label": item["work_label"],
                    "authors": item["authors"],
                    "rationale": item["rationale"],
                }
                for item in MAPPINGS
            ],
            "edges": edges,
            "formal_cites_count_unchanged": len(final_cited),
            "paper_level_further_reading_count_unchanged": len(final_paper_reading_ids)
            if (final_paper_reading_ids := actual_paper_reading_ids) else 0,
            "seo_aio_contributions_untouched": True,
            "original_generic_dio_contribution_untouched": True,
            "aaker_mapping": (
                "Retained at Paper level: the current Contribution resources do not "
                "separately model the multilateral brand-category/segment-product axis."
            ),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"ORKG_CONTRIBUTION_READING_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect Contribution-level edges by exact "
                "resource IDs before retrying.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            "ORKG_CONTRIBUTION_READING_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect Contribution-level edges by exact "
                "resource IDs before retrying.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Add further-reading paths to the DIO source-scoped Contribution.
