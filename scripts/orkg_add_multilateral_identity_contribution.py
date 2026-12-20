#!/usr/bin/env python3
"""Add a source-scoped ORKG Contribution for the paper's third analytical axis."""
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

CONTRIBUTION_LABEL = (
    "Multilateral digital identity structures for multi-product entities"
)
CONTRIBUTION_DESCRIPTION = (
    "This Contribution isolates the paper's third analytical axis: multilateral "
    "digital identity structures. The Zenodo version 1.1 record describes a "
    "brand–category/segment–product model for large multi-product corporations "
    "and notes that other entity types may have analogous but different "
    "structures. This is a source-scoped summary of the paper's stated model, "
    "not a universal ontology, a claim that all entities share a brand hierarchy, "
    "or an empirical validation of the model."
)
CONTRIBUTION_APPROACH = (
    "Brand–category/segment–product model for large multi-product corporations; "
    "other entity types may require analogous but different structures."
)

CONTRIBUTION_CLASS = "Contribution"
PAPER_CONTRIBUTION_PREDICATE = "P31"
DESCRIPTION_PREDICATE = "P14"
APPROACH_PREDICATE = "P33"
FURTHER_READING_PREDICATE = "P234000"
CITES_PREDICATE = "P121000"
AAKER_RESOURCE_ID = "R2005017"
AAKER_LABEL = (
    "Aaker (2004) — Brand Portfolio Strategy: Creating Relevance, "
    "Differentiation, Energy, Leverage, and Clarity"
)
AAKER_URI = "https://search.worldcat.org/title/53097170"
AAKER_PERSON_ID = "R2005014"
AAKER_PERSON_LABEL = "David Aaker"
AUTHOR_PREDICATE = "wikidata:P50"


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
            "Create source-scoped Contribution statement",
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
        print("ORKG — Add multilateral identity structures Contribution")
        print(f"PAPER: {PAPER_ID}")
        print(f"CONTRIBUTION_LABEL: {CONTRIBUTION_LABEL}")
        print("SOURCE_SCOPE: Zenodo version 1.1 metadata description only.")
        print("AAKER_ROLE: comparative further reading, not a source of the DIO model.")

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
            raise common.SafeFailure("Paper DOI/URL preflight failed.")

        # Verify the Aaker resource and identity before any write.
        aaker = common.get_json(
            f"{ORKG_BASE}/api/resources/{AAKER_RESOURCE_ID}",
            headers=common.api_headers(token),
        )
        if (
            aaker.get("id") != AAKER_RESOURCE_ID
            or aaker.get("label") != AAKER_LABEL
            or aaker.get("uri") != AAKER_URI
        ):
            raise common.SafeFailure("Aaker reading resource failed exact identity verification.")
        author_edges = all_statements(
            token, subject_id=AAKER_RESOURCE_ID, predicate_id=AUTHOR_PREDICATE
        )
        if AAKER_PERSON_ID not in {
            (row.get("object") or {}).get("id") for row in author_edges
        }:
            raise common.SafeFailure("Aaker author edge is missing from the reading resource.")
        common.verify_entity(
            token, "resources", AAKER_PERSON_ID, AAKER_PERSON_LABEL,
            expected_class="C11003"
        )

        for predicate_id, expected_label in [
            (PAPER_CONTRIBUTION_PREDICATE, "contribution"),
            (DESCRIPTION_PREDICATE, "description"),
            (APPROACH_PREDICATE, "approach"),
            (FURTHER_READING_PREDICATE, "recommended further reading"),
            (CITES_PREDICATE, "Cites"),
        ]:
            common.verify_entity(token, "predicates", predicate_id, expected_label)

        current_citations = all_statements(
            token, subject_id=PAPER_ID, predicate_id=CITES_PREDICATE
        )
        current_cited = {
            (row.get("object") or {}).get("id") for row in current_citations
        }
        if len(current_cited) != 16:
            raise common.SafeFailure(
                f"Expected 16 formal Paper citations before write; found {len(current_cited)}."
            )
        if AAKER_RESOURCE_ID in current_cited:
            raise common.SafeFailure(
                "Aaker is already a formal citation; further-reading classification is invalid."
            )

        paper_reading = all_statements(
            token, subject_id=PAPER_ID, predicate_id=FURTHER_READING_PREDICATE
        )
        expected_reading_ids = {
            "R2005015", "R2005016", "R2005017", "R2005018"
        }
        existing_reading_ids = {
            (row.get("object") or {}).get("id") for row in paper_reading
        }
        if existing_reading_ids != expected_reading_ids:
            raise common.SafeFailure(
                "The four Paper-level further-reading links do not match the reviewed set."
            )

        contribution_matches = common.find_resources_by_exact_label(
            token, CONTRIBUTION_LABEL
        )
        if len(contribution_matches) > 1:
            raise common.SafeFailure(
                "More than one resource has the exact new Contribution label."
            )
        contribution_id = None
        contribution_created = False
        if contribution_matches:
            candidate = contribution_matches[0]
            candidate_id = candidate.get("id")
            if not isinstance(candidate_id, str) or not candidate_id.startswith("R"):
                raise common.SafeFailure("Existing axis Contribution has no valid resource ID.")
            existing_resource = common.verify_entity(
                token, "resources", candidate_id, CONTRIBUTION_LABEL,
                expected_class=CONTRIBUTION_CLASS
            )
            contribution_id = candidate_id
            existing_statements = all_statements(token, subject_id=contribution_id)
            existing_literals = {
                (row.get("predicate") or {}).get("id"):
                    (row.get("object") or {}).get("label")
                for row in existing_statements
            }
            if (
                existing_literals.get(DESCRIPTION_PREDICATE) != CONTRIBUTION_DESCRIPTION
                or existing_literals.get(APPROACH_PREDICATE) != CONTRIBUTION_APPROACH
            ):
                raise common.SafeFailure(
                    "An exact-label Contribution exists but its source-scoped content differs."
                )

        current_contribution_edges = all_statements(
            token, subject_id=PAPER_ID, predicate_id=PAPER_CONTRIBUTION_PREDICATE
        )
        current_contribution_ids = {
            (row.get("object") or {}).get("id")
            for row in current_contribution_edges
        }
        if contribution_id and contribution_id in current_contribution_ids:
            already_attached = True
        else:
            already_attached = False

        write_started = True
        if contribution_id is None:
            contribution_id = common.post_entity(
                token,
                "resources",
                {"label": CONTRIBUTION_LABEL, "classes": [CONTRIBUTION_CLASS]},
                "R",
                "Create source-scoped multilateral identity structures Contribution",
            )
            contribution_created = True
            created = common.verify_entity(
                token, "resources", contribution_id, CONTRIBUTION_LABEL,
                expected_class=CONTRIBUTION_CLASS
            )
        else:
            created = common.verify_entity(
                token, "resources", contribution_id, CONTRIBUTION_LABEL,
                expected_class=CONTRIBUTION_CLASS
            )

        description_literal_id, _ = common.ensure_literal(
            token, CONTRIBUTION_DESCRIPTION, "xsd:string"
        )
        approach_literal_id, _ = common.ensure_literal(
            token, CONTRIBUTION_APPROACH, "xsd:string"
        )

        content_edges = [
            ensure_edge(
                token, contribution_id, DESCRIPTION_PREDICATE,
                description_literal_id
            ),
            ensure_edge(
                token, contribution_id, APPROACH_PREDICATE,
                approach_literal_id
            ),
        ]
        paper_edge = ensure_edge(
            token, PAPER_ID, PAPER_CONTRIBUTION_PREDICATE, contribution_id
        )
        reading_edge = ensure_edge(
            token, contribution_id, FURTHER_READING_PREDICATE, AAKER_RESOURCE_ID
        )

        final_contributions = all_statements(
            token, subject_id=PAPER_ID, predicate_id=PAPER_CONTRIBUTION_PREDICATE
        )
        final_contribution_ids = {
            (row.get("object") or {}).get("id") for row in final_contributions
        }
        if not current_contribution_ids.issubset(final_contribution_ids):
            raise common.SafeFailure("Existing Paper -> Contribution edges were not preserved.")
        if contribution_id not in final_contribution_ids:
            raise common.SafeFailure("New analytical-axis Contribution was not attached to Paper.")

        final_citations = all_statements(
            token, subject_id=PAPER_ID, predicate_id=CITES_PREDICATE
        )
        final_cited = {
            (row.get("object") or {}).get("id") for row in final_citations
        }
        if final_cited != current_cited:
            raise common.SafeFailure("Formal Cites set changed during Contribution creation.")

        final_paper_reading = all_statements(
            token, subject_id=PAPER_ID, predicate_id=FURTHER_READING_PREDICATE
        )
        if {
            (row.get("object") or {}).get("id") for row in final_paper_reading
        } != existing_reading_ids:
            raise common.SafeFailure("Paper-level further-reading set changed unexpectedly.")

        print("ORKG_MULTILATERAL_CONTRIBUTION_RESULT: SUCCESS")
        print(json.dumps({
            "paper_id": PAPER_ID,
            "contribution_id": contribution_id,
            "contribution_label": created.get("label"),
            "contribution_created_in_this_run": contribution_created,
            "paper_contribution_count_before": len(current_contribution_ids),
            "paper_contribution_count_after": len(final_contribution_ids),
            "paper_contribution_edge": paper_edge,
            "content_edges": content_edges,
            "aaker_further_reading_edge": reading_edge,
            "formal_cites_count_unchanged": len(final_cited),
            "paper_level_further_reading_count_unchanged": len(existing_reading_ids),
            "existing_paper_contributions_preserved": True,
            "source_scope": (
                "Zenodo v1.1 metadata description; brand–category/segment–product "
                "is specified for large multi-product corporations only."
            ),
            "aaker_role": "Comparative further reading; not formal citation or model authorship.",
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"ORKG_MULTILATERAL_CONTRIBUTION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect Contribution, its exact description "
                "and Paper links before retrying.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            "ORKG_MULTILATERAL_CONTRIBUTION_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect Contribution, its exact description "
                "and Paper links before retrying.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Create the source-scoped Contribution for the paper's third analytical axis.
