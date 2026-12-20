#!/usr/bin/env python3
"""Publish the 2011 Rearticulation thesis and its conceptual precursor relation."""
from __future__ import annotations

import json
import sys
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE

THESIS_LABEL = (
    "Beránek (2011) — Reartikulace konceptů ideologie a hegemonie "
    "v rámci mediálních studií"
)
THESIS_URI = "https://is.muni.cz/th/ajfb6/"
THESIS_SECONDARY_URI = "https://theses.cz/id/ii7gdr/"
THESIS_PDF_URI = (
    "https://is.muni.cz/th/ajfb6/"
    "BERANEK-Reartikulace-konceptu-ideologie-a-hegemonie_hz5pu_Archive.pdf"
)

PUBLICATION_CLASS = "C42000"
PUBLICATION_CLASS_LABEL = "Publication"
CONTRIBUTION_CLASS = "Contribution"

AUTHOR_RESOURCE_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"
AUTHOR_PREDICATE = "wikidata:P50"

DESCRIPTION_PREDICATE = "P14"
APPROACH_PREDICATE = "P33"
CONTRIBUTION_PREDICATE = "P31"
URL_PREDICATE = "url"

PRECURSOR_PREDICATE_LABEL = "conceptual precursor of"
PRECURSOR_PREDICATE_DESCRIPTION = (
    "Relates an earlier conceptual work or contribution to a later concept that "
    "the author explicitly identifies as a conceptual antecedent. The relation "
    "records author-attributed intellectual provenance and chronological priority; "
    "it does not by itself assert direct derivation, equivalence, exclusive "
    "causation, or formal bibliographic citation."
)

THESIS_DESCRIPTION = (
    "Official Masaryk University master's thesis (Diploma thesis), Faculty of "
    "Social Studies, Media and Communication Studies / Media Studies and Journalism. "
    "Successfully defended 25 January 2011; the university record gives 2011 as "
    "the bibliographic year and states that the full text was made publicly "
    "available on 21 December 2010. No DOI is assigned in the official record. "
    "Canonical record: https://is.muni.cz/th/ajfb6/ ."
)

CONTRIBUTION_LABEL = (
    "Rearticulation of ideology and hegemony in media studies (Beránek, 2011)"
)
CONTRIBUTION_DESCRIPTION = (
    "A source-scoped summary of the original theoretical contribution in the "
    "2011 thesis. It maps competing conceptualizations of ideology and hegemony "
    "and proposes an author's rearticulation for media analysis: general claims "
    "about ideological functioning are translated into discourse terminology; "
    "ideologically specific conditions are grouped under the concept of "
    "ideological discourse; discourse is distinguished from ideological discourse; "
    "and hegemonic formation is related to discourse through nodal points. "
    "The conclusion explicitly treats the reviewed conceptualizations as "
    "partially valid rather than universally exhaustive. This is the thesis's "
    "own media-studies model, not a DIO/ODI ontology."
)
CONTRIBUTION_APPROACH = (
    "An analytical-historical synthesis of primary theoretical sources, "
    "supplemented by secondary literature, followed by the author's own "
    "rearticulation and a proposed application to media analysis. The thesis "
    "identifies Marx, Mannheim, Althusser, Barthes, Gramsci, Hall, Laclau and "
    "Mouffe as principal theoretical sources, and engages Foucault in its "
    "discussion of discourse."
)

DIO_CONCEPT_ID = "R2000483"
DIO_CONCEPT_LABEL = "Digital Identity Optimization"
PAPER_ID = "R2000437"
PAPER_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)
PAPER_DOI = "10.5281/zenodo.23305929"
PAPER_URL = "https://zenodo.org/records/23305929"
EXPECTED_PAPER_CITES = 16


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


def find_exact_predicate(token: str, label: str) -> str | None:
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
            f"Multiple exact predicates named {label!r}; manual resolution required."
        )
    if not matches:
        return None
    predicate_id = matches[0].get("id")
    if not isinstance(predicate_id, str) or not predicate_id:
        raise common.SafeFailure(f"Existing predicate {label!r} has no valid ID.")
    common.verify_entity(token, "predicates", predicate_id, label)
    return predicate_id


def ensure_literal_statement(
    token: str,
    subject_id: str,
    predicate_id: str,
    value: str,
    datatype: str,
) -> dict:
    literal_id, literal_created = common.ensure_literal(token, value, datatype)
    existing = [
        row for row in get_all_statements(
            token, subject_id=subject_id, predicate_id=predicate_id
        )
        if (row.get("object") or {}).get("id") == literal_id
    ]
    if len(existing) > 1:
        raise common.SafeFailure(
            f"Duplicate literal edge exists: {subject_id} --{predicate_id}--> {literal_id}."
        )
    if existing:
        statement_id = existing[0].get("id")
        created = False
    else:
        statement_id = common.post_entity(
            token,
            "statements",
            common.statement_payload(subject_id, predicate_id, literal_id),
            "S",
            "Attach thesis metadata literal",
        )
        created = True
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, literal_id
    )
    return {
        "statement_id": statement_id,
        "subject_id": subject_id,
        "predicate_id": predicate_id,
        "literal_id": literal_id,
        "literal_created": literal_created,
        "statement_created": created,
    }


def ensure_resource_edge(
    token: str, subject_id: str, predicate_id: str, object_id: str
) -> dict:
    existing = [
        row for row in get_all_statements(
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
            "Create thesis provenance graph edge",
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


def resolve_or_create_resource(
    token: str,
    label: str,
    uri: str | None,
    classes: list[str],
    expected_class_label: str | None = None,
) -> tuple[str, bool]:
    matches = common.find_resources_by_uri(token, uri) if uri else []
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple ORKG resources use canonical URI {uri!r}.")
    if matches:
        resource_id = matches[0].get("id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise common.SafeFailure("Existing resource returned no valid ORKG ID.")
        entity = common.get_json(
            f"{ORKG_BASE}/api/resources/{resource_id}",
            headers=common.api_headers(token),
        )
        if (
            entity.get("id") != resource_id
            or entity.get("label") != label
            or entity.get("uri") != uri
            or not set(classes).issubset(set(entity.get("classes") or []))
        ):
            raise common.SafeFailure(
                f"Existing resource for {label!r} did not match its exact identity and class."
            )
        return resource_id, False

    label_matches = common.find_resources_by_exact_label(token, label)
    if len(label_matches) > 1:
        raise common.SafeFailure(f"Multiple resources use exact label {label!r}.")
    if label_matches:
        candidate_id = label_matches[0].get("id")
        if not uri and isinstance(candidate_id, str) and candidate_id.startswith("R"):
            entity = common.get_json(
                f"{ORKG_BASE}/api/resources/{candidate_id}",
                headers=common.api_headers(token),
            )
            if (
                entity.get("id") == candidate_id
                and entity.get("label") == label
                and set(classes).issubset(set(entity.get("classes") or []))
                and not entity.get("uri")
            ):
                return candidate_id, False
        raise common.SafeFailure(
            f"Resource label {label!r} exists but its URI/class identity is ambiguous."
        )

    resource_id = common.post_entity(
        token,
        "resources",
        {"label": label, "classes": classes, "uri": uri},
        "R",
        f"Create source resource {label!r}",
    )
    entity = common.get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=common.api_headers(token),
    )
    if (
        entity.get("id") != resource_id
        or entity.get("label") != label
        or entity.get("uri") != uri
        or not set(classes).issubset(set(entity.get("classes") or []))
    ):
        raise common.SafeFailure(
            f"New resource {label!r} failed exact ID/label/URI/class read-back."
        )
    return resource_id, True


def main() -> int:
    write_started = False
    try:
        print("ORKG — Publish the 2011 Rearticulation thesis as a conceptual antecedent")
        print(f"THESIS: {THESIS_LABEL}")
        print(f"CANONICAL_URI: {THESIS_URI}")
        print("RELATION: conceptual precursor of (author-attributed provenance)")
        print("FORMAL_CITATION_GUARD: Conceptual Framework Paper's 16 Cites are immutable.")

        token = common.obtain_token()
        user = common.get_json(
            f"{ORKG_BASE}/api/user", headers=common.api_headers(token)
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        # Read and verify all fixed identity anchors before any write.
        common.verify_entity(
            token, "classes", PUBLICATION_CLASS, PUBLICATION_CLASS_LABEL
        )
        common.verify_entity(
            token, "classes", CONTRIBUTION_CLASS, CONTRIBUTION_CLASS
        )
        common.verify_entity(
            token, "resources", AUTHOR_RESOURCE_ID, AUTHOR_LABEL,
            expected_class="Author"
        )
        common.verify_entity(
            token, "resources", DIO_CONCEPT_ID, DIO_CONCEPT_LABEL,
            expected_class="C139003"
        )
        common.verify_entity(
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
            raise common.SafeFailure("Later DIO Paper DOI/URL verification failed.")

        for predicate_id, label in [
            (AUTHOR_PREDICATE, "author"),
            (DESCRIPTION_PREDICATE, "description"),
            (APPROACH_PREDICATE, "approach"),
            (CONTRIBUTION_PREDICATE, "contribution"),
            (URL_PREDICATE, "url"),
            ("P121000", "Cites"),
        ]:
            common.verify_entity(token, "predicates", predicate_id, label)

        # Guard that the later Paper's bibliography and contribution structure
        # are not modified by the thesis publisher.
        paper_citations_before = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id="P121000"
        )
        paper_cited_ids_before = {
            (row.get("object") or {}).get("id") for row in paper_citations_before
        }
        if len(paper_cited_ids_before) != EXPECTED_PAPER_CITES:
            raise common.SafeFailure(
                f"Expected {EXPECTED_PAPER_CITES} citations on the DIO Paper; "
                f"found {len(paper_cited_ids_before)}."
            )
        paper_contributions_before = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=CONTRIBUTION_PREDICATE
        )
        paper_contribution_ids_before = {
            (row.get("object") or {}).get("id") for row in paper_contributions_before
        }

        # Preflight the new thesis and its contribution. No writes in this phase.
        thesis_matches = common.find_resources_by_uri(token, THESIS_URI)
        if len(thesis_matches) > 1:
            raise common.SafeFailure("Multiple resources use the MUNI thesis URI.")
        if thesis_matches:
            thesis_id_candidate = thesis_matches[0].get("id")
            if not isinstance(thesis_id_candidate, str):
                raise common.SafeFailure("Existing MUNI thesis URI has no ORKG ID.")
            thesis_candidate = common.get_json(
                f"{ORKG_BASE}/api/resources/{thesis_id_candidate}",
                headers=common.api_headers(token),
            )
            if (
                thesis_candidate.get("label") != THESIS_LABEL
                or PUBLICATION_CLASS not in (thesis_candidate.get("classes") or [])
            ):
                raise common.SafeFailure(
                    "Existing MUNI URI is already used by a resource with different identity/class."
                )

        thesis_label_matches = common.find_resources_by_exact_label(token, THESIS_LABEL)
        if thesis_label_matches and not thesis_matches:
            raise common.SafeFailure(
                "Exact thesis label already exists without the canonical MUNI URI."
            )

        contribution_matches = common.find_resources_by_exact_label(
            token, CONTRIBUTION_LABEL
        )
        if len(contribution_matches) > 1:
            raise common.SafeFailure("Multiple resources use the thesis Contribution label.")
        if contribution_matches:
            candidate_id = contribution_matches[0].get("id")
            existing_contribution = common.verify_entity(
                token, "resources", candidate_id, CONTRIBUTION_LABEL,
                expected_class=CONTRIBUTION_CLASS
            )
            existing_statements = get_all_statements(
                token, subject_id=candidate_id
            )
            expected_literals = {
                DESCRIPTION_PREDICATE: CONTRIBUTION_DESCRIPTION,
                APPROACH_PREDICATE: CONTRIBUTION_APPROACH,
            }
            for predicate_id, expected_value in expected_literals.items():
                values = [
                    (row.get("object") or {}).get("id")
                    for row in existing_statements
                    if (row.get("predicate") or {}).get("id") == predicate_id
                ]
                if len(values) != 1 or not isinstance(values[0], str):
                    raise common.SafeFailure(
                        "Existing thesis Contribution lacks one unique expected text field."
                    )
                literal = common.get_json(
                    f"{ORKG_BASE}/api/literals/{values[0]}",
                    headers=common.api_headers(token),
                )
                if literal.get("label") != expected_value:
                    raise common.SafeFailure(
                        "Existing thesis Contribution has conflicting source-scoped content."
                    )

        precursor_predicate_id = find_exact_predicate(
            token, PRECURSOR_PREDICATE_LABEL
        )

        write_started = True

        # Create or reuse the thesis Publication resource.
        thesis_id, thesis_created = resolve_or_create_resource(
            token,
            THESIS_LABEL,
            THESIS_URI,
            [PUBLICATION_CLASS],
        )

        # Create the exact conceptual-precursor predicate only when no exact
        # existing predicate is present. The definition prevents it being read as
        # a citation, direct derivation, or universal causal claim.
        precursor_predicate_created = False
        if precursor_predicate_id is None:
            precursor_predicate_id = common.post_entity(
                token,
                "predicates",
                {"label": PRECURSOR_PREDICATE_LABEL},
                "P",
                "Create precise author-attributed conceptual provenance relation",
            )
            common.verify_entity(
                token, "predicates", precursor_predicate_id,
                PRECURSOR_PREDICATE_LABEL
            )
            precursor_predicate_created = True

        # Create or reuse the conceptual output Contribution.
        contribution_id, contribution_created = resolve_or_create_resource(
            token,
            CONTRIBUTION_LABEL,
            None,
            [CONTRIBUTION_CLASS],
        )
        thesis_id_verified = common.verify_entity(
            token, "resources", thesis_id, THESIS_LABEL,
            expected_class=PUBLICATION_CLASS
        )
        contribution_verified = common.verify_entity(
            token, "resources", contribution_id, CONTRIBUTION_LABEL,
            expected_class=CONTRIBUTION_CLASS
        )

        # The source record states 2011 as the bibliographic year and records the
        # public-release and defence dates. No DOI or publication day is inferred.
        metadata_edges = [
            ensure_literal_statement(
                token, thesis_id, DESCRIPTION_PREDICATE,
                THESIS_DESCRIPTION, "xsd:string"
            ),
            ensure_literal_statement(
                token, thesis_id, URL_PREDICATE,
                THESIS_PDF_URI, "xsd:anyURI"
            ),
            ensure_literal_statement(
                token, thesis_id, URL_PREDICATE,
                THESIS_SECONDARY_URI, "xsd:anyURI"
            ),
        ]
        author_edge = ensure_resource_edge(
            token, thesis_id, AUTHOR_PREDICATE, AUTHOR_RESOURCE_ID
        )
        thesis_contribution_edge = ensure_resource_edge(
            token, thesis_id, CONTRIBUTION_PREDICATE, contribution_id
        )

        contribution_description_edge = ensure_literal_statement(
            token, contribution_id, DESCRIPTION_PREDICATE,
            CONTRIBUTION_DESCRIPTION, "xsd:string"
        )
        contribution_approach_edge = ensure_literal_statement(
            token, contribution_id, APPROACH_PREDICATE,
            CONTRIBUTION_APPROACH, "xsd:string"
        )
        precursor_edge = ensure_resource_edge(
            token, contribution_id, precursor_predicate_id, DIO_CONCEPT_ID
        )

        # Final identity and graph read-back.
        final_thesis = common.verify_entity(
            token, "resources", thesis_id, THESIS_LABEL,
            expected_class=PUBLICATION_CLASS
        )
        final_contribution = common.verify_entity(
            token, "resources", contribution_id, CONTRIBUTION_LABEL,
            expected_class=CONTRIBUTION_CLASS
        )
        final_citations = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id="P121000"
        )
        paper_cited_ids_after = {
            (row.get("object") or {}).get("id") for row in final_citations
        }
        if paper_cited_ids_after != paper_cited_ids_before:
            raise common.SafeFailure("Later DIO Paper's formal Cites set changed.")
        final_paper_contributions = get_all_statements(
            token, subject_id=PAPER_ID, predicate_id=CONTRIBUTION_PREDICATE
        )
        paper_contribution_ids_after = {
            (row.get("object") or {}).get("id") for row in final_paper_contributions
        }
        if paper_contribution_ids_after != paper_contribution_ids_before:
            raise common.SafeFailure("Later DIO Paper's Contribution structure changed.")

        final_precursor_edges = get_all_statements(
            token, subject_id=contribution_id,
            predicate_id=precursor_predicate_id
        )
        if DIO_CONCEPT_ID not in {
            (row.get("object") or {}).get("id") for row in final_precursor_edges
        }:
            raise common.SafeFailure("Conceptual precursor relation failed read-back.")

        print("ORKG_REARTICULATION_THESIS_RESULT: SUCCESS")
        print(json.dumps({
            "thesis_resource": {
                "id": thesis_id,
                "label": final_thesis.get("label"),
                "class": PUBLICATION_CLASS,
                "canonical_uri": final_thesis.get("uri"),
                "created": thesis_created,
            },
            "contribution": {
                "id": contribution_id,
                "label": final_contribution.get("label"),
                "class": CONTRIBUTION_CLASS,
                "created": contribution_created,
            },
            "author_edge": author_edge,
            "thesis_contribution_edge": thesis_contribution_edge,
            "thesis_metadata_edges": metadata_edges,
            "contribution_description_edge": contribution_description_edge,
            "contribution_approach_edge": contribution_approach_edge,
            "conceptual_precursor_relation": {
                "predicate_id": precursor_predicate_id,
                "predicate_label": PRECURSOR_PREDICATE_LABEL,
                "predicate_created": precursor_predicate_created,
                "edge": precursor_edge,
                "subject": contribution_id,
                "object": DIO_CONCEPT_ID,
                "provenance": (
                    "Author-identified retrospective conceptual antecedent; "
                    "not a formal citation, direct derivation assertion, or "
                    "exclusive causal claim."
                ),
            },
            "later_paper_cites_unchanged": len(paper_cited_ids_after),
            "later_paper_contributions_unchanged": len(paper_contribution_ids_after),
            "verification": "READ_BACK_VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0

    except common.SafeFailure as exc:
        print(f"ORKG_REARTICULATION_THESIS_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect Thesis and Contribution IDs, "
                "canonical URI and exact statement triples before any retry.",
                file=sys.stderr,
            )
        return 1
    except Exception as exc:
        print(
            "ORKG_REARTICULATION_THESIS_RESULT: FAILED — unexpected "
            f"{type(exc).__name__}; sensitive details omitted.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "PRODUCTION_WRITE_STARTED: inspect Thesis and Contribution IDs, "
                "canonical URI and exact statement triples before any retry.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_WRITE] Publish the 2011 Rearticulation thesis and its DIO conceptual precursor link.
