#!/usr/bin/env python3
"""Strict read-only release gate for the SEO/AIO/DIO ORKG Comparison."""
from __future__ import annotations

import json
import re
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    get_all_statements,
)

COMPARISON = "R2004571"
COMPARISON_TITLE = "SEO, AIO, and DIO as Characterized in Beránek (2026), Chapter 2"
SOURCE_PAPER = "R2000437"
SOURCE_DOI = "10.5281/zenodo.23305929"
AUTHOR = "R2000438"
AUTHOR_ORCID = "0009-0004-0050-0264"
PROFILES = [
    {
        "id": "R2004568",
        "label": "SEO as characterized in Beránek (2026), Chapter 2",
        "concept_id": "R2004566",
    },
    {
        "id": "R2004569",
        "label": "AIO as characterized in Beránek (2026), Chapter 2",
        "concept_id": "R2004567",
    },
    {
        "id": "R2004570",
        "label": "DIO as characterized in Beránek (2026), Chapter 2",
        "concept_id": "R2000483",
    },
]
DIMENSIONS = [
    ("P233014", "Primary optimization object"),
    ("P233015", "Where visibility or representation manifests"),
    ("P228003", "Optimization objective"),
    ("P33", "approach"),
    ("P233016", "Boundedness of the optimization target"),
    ("P233017", "Transparency of relevant system behavior"),
    ("P233018", "Measurability as described in the source"),
    ("P233019", "Scope of intervention"),
    ("P233020", "Correction of the failure described"),
    ("P233021", "Skill requirements"),
]
PREDICATE_IDS = [x[0] for x in DIMENSIONS]
HAS_SUBJECT = "hasSubject"
COMPARES = "compareContribution"
BASED_ON = "wikidata:P144"
INCLUDES = "P35070"
RELATED_TO = "P15001"
EXPECTED_SUBJECTS = {
    "R2004566", "R2004567", "R2000483", "R2004579", "R2004580"
}
EXPECTED_PAPER_CITES = 16
EXPECTED_PAPER_CONTRIBUTIONS = {
    "R2000440", "R2004568", "R2004569", "R2004570", "R2005055"
}
EXPECTED_PAPER_DOI = "10.5281/zenodo.23305929"
CELL_EVIDENCE_PATTERN = re.compile(
    r"\[(?:§§?)[^\]]+; (?:P|I)(?:/I|/P)?\]$"
)

def api_headers(token: str, media: str | None = None) -> dict:
    headers = {"Authorization": f"Bearer {token}"}
    if media:
        headers["Accept"] = media
    return headers

def read_literal(token: str, literal_id: str) -> str:
    item = common.get_json(
        f"{common.ORKG_BASE}/api/literals/{literal_id}",
        headers=common.api_headers(token),
    )
    label = item.get("label")
    if not isinstance(label, str):
        raise common.SafeFailure(f"Literal {literal_id} has no string label.")
    return label

def one_object(rows: list[dict], subject: str, predicate: str, description: str) -> str:
    targets = [
        (row.get("object") or {}).get("id")
        for row in rows
        if (row.get("predicate") or {}).get("id") == predicate
    ]
    if len(targets) != 1 or not targets[0]:
        raise common.SafeFailure(
            f"{description}: expected exactly one object for {subject} --{predicate}-->; found {len(targets)}."
        )
    return targets[0]

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")

        media = "application/vnd.orkg.comparison.v3+json"
        comparison = common.get_json(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON}",
            headers=api_headers(token, media),
        )
        contents = common.get_json(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON}/contents",
            headers=api_headers(token, media),
        )
        paper = common.get_json(
            f"{common.ORKG_BASE}/api/papers/{SOURCE_PAPER}",
            headers=api_headers(token, "application/vnd.orkg.paper.v2+json"),
        )

        checks: dict[str, bool] = {}
        evidence: dict = {}
        failures: list[str] = []

        def check(name: str, condition: bool, detail: object = None) -> None:
            checks[name] = bool(condition)
            if detail is not None:
                evidence[name] = detail
            if not condition:
                failures.append(name)

        check("comparison_identity", comparison.get("id") == COMPARISON and comparison.get("title") == COMPARISON_TITLE)
        check("comparison_remains_unpublished", comparison.get("published") is False and not (comparison.get("versions", {}).get("published") or []))
        source_ids = [
            x.get("id") for x in (comparison.get("sources") or [])
            if isinstance(x, dict)
        ]
        expected_source_ids = [x["id"] for x in PROFILES]
        check("three_source_profiles_in_order", source_ids == expected_source_ids, source_ids)

        description = comparison.get("description") or ""
        description_guards = {
            "source_attributed_qualitative_not_empirical": "not empirical scores" in description,
            "editorial_generations_not_historical_or_maturity": (
                "editorial labels" in description
                and "not denote historical periods, maturity, or replacement" in description
            ),
            "aio_umbrella_not_synonyms": (
                "umbrella covering GEO and AEO as distinct related terms, not as synonyms" in description
            ),
            "complexity_is_not_ordinal_measure": (
                "not a formally defined or measured three-level scale" in description
                and "not encoded as an ordinal comparison property" in description
            ),
            "not_a_systematic_review_or_benchmark": (
                "not a systematic literature review, empirical benchmark" in description
            ),
            "not_a_superiority_claim": "not a systematic literature review, empirical benchmark, or assessment of comparative superiority" in description,
            "cell_evidence_status_defined": "P = close paraphrase; I = interpretation or synthesis" in description,
        }
        for key, value in description_guards.items():
            check(f"description_{key}", value)

        selected = contents.get("selected_paths") or []
        selected_ids = [
            x.get("id") for x in selected if isinstance(x, dict)
        ]
        check("ten_selected_dimensions_in_order", selected_ids == PREDICATE_IDS, selected_ids)

        values = contents.get("values") or {}
        profile_values: dict[str, dict[str, str]] = {}
        profile_descriptions: dict[str, str] = {}
        for profile in PROFILES:
            pid = profile["id"]
            profile_statements = get_all_statements(token, subject_id=pid)
            row_values = {}
            for dimension_id, dimension_label in DIMENSIONS:
                literal_id = one_object(
                    profile_statements, pid, dimension_id,
                    f"{profile['label']} / {dimension_label}",
                )
                row_values[dimension_id] = read_literal(token, literal_id)
            profile_values[pid] = row_values

            description_literal = one_object(
                profile_statements, pid, "P14", f"{profile['label']} description"
            )
            profile_descriptions[pid] = read_literal(token, description_literal)

            related = exact_object_ids(get_all_statements(
                token, subject_id=pid, predicate_id=RELATED_TO
            ))
            check(f"profile_{pid}_related_to_its_concept", related == {profile["concept_id"]}, sorted(related))
            check(f"profile_{pid}_contains_ten_dimensions", len(row_values) == 10)

        # The source profile descriptions carry the scope limitations that prevent
        # universalizing the values beyond the one cited preprint.
        check("seo_profile_is_source_scoped", "not a universal definition of SEO" in profile_descriptions["R2004568"])
        check(
            "aio_profile_is_source_scoped_and_umbrella_qualified",
            "not a universal definition of AIO" in profile_descriptions["R2004569"]
            and "GEO and AEO as distinct related terms, not synonyms" in profile_descriptions["R2004569"],
        )
        check(
            "dio_profile_distinguishes_identity_from_entity",
            "digital identity, not the entity itself" in profile_descriptions["R2004570"],
        )

        table = {}
        cell_count = 0
        evidence_count = 0
        cell_value_mismatches = []
        for dimension_id, dimension_label in DIMENSIONS:
            rows = values.get(dimension_id)
            if not isinstance(rows, list) or len(rows) != 1:
                failures.append(f"comparison_row_{dimension_id}_missing_or_duplicated")
                continue
            cells = rows[0].get("values") if isinstance(rows[0], dict) else None
            if not isinstance(cells, list) or len(cells) != 3:
                failures.append(f"comparison_row_{dimension_id}_not_three_cells")
                continue
            table[dimension_id] = []
            for index, cell in enumerate(cells):
                cell_count += 1
                value = cell.get("label") if isinstance(cell, dict) else None
                profile_id = PROFILES[index]["id"]
                expected_value = profile_values[profile_id][dimension_id]
                evidence_ok = isinstance(value, str) and bool(CELL_EVIDENCE_PATTERN.search(value))
                evidence_count += int(evidence_ok)
                if value != expected_value:
                    cell_value_mismatches.append({
                        "predicate_id": dimension_id,
                        "profile_id": profile_id,
                    })
                if not evidence_ok:
                    failures.append(f"cell_missing_locator_or_evidence_code:{dimension_id}:{profile_id}")
                table[dimension_id].append({
                    "profile_id": profile_id,
                    "value_matches_profile_contribution": value == expected_value,
                    "locator_and_evidence_code_valid": evidence_ok,
                    "value": value,
                })
        check("all_thirty_cells_present", cell_count == 30, cell_count)
        check("all_thirty_cells_carry_locator_and_P_or_I", evidence_count == 30, evidence_count)
        check("table_cells_exactly_match_profile_contributions", len(cell_value_mismatches) == 0, cell_value_mismatches)

        # Comparison graph links and the study-scoped AIO umbrella.
        comparison_subjects = exact_object_ids(get_all_statements(
            token, subject_id=COMPARISON, predicate_id=HAS_SUBJECT
        ))
        check("comparison_has_all_five_compared_terms", EXPECTED_SUBJECTS.issubset(comparison_subjects), sorted(comparison_subjects))
        dio_technical_subjects = {"R124266", "wikidata:Q33002955"}
        check(
            "comparison_has_entity_resolution_and_knowledge_graph_subjects",
            dio_technical_subjects.issubset(comparison_subjects),
            sorted(comparison_subjects),
        )
        dio_profile_subjects = exact_object_ids(get_all_statements(
            token, subject_id="R2004570", predicate_id=HAS_SUBJECT
        ))
        check(
            "dio_profile_has_entity_resolution_and_knowledge_graph_subjects",
            dio_technical_subjects.issubset(dio_profile_subjects),
            sorted(dio_profile_subjects),
        )
        comparison_sources = exact_object_ids(get_all_statements(
            token, subject_id=COMPARISON, predicate_id=COMPARES
        ))
        check("comparison_compares_exactly_three_profiles", comparison_sources == set(expected_source_ids), sorted(comparison_sources))
        based_on = exact_object_ids(get_all_statements(
            token, subject_id=COMPARISON, predicate_id=BASED_ON
        ))
        check("comparison_based_on_source_paper", based_on == {SOURCE_PAPER}, sorted(based_on))
        aio_includes = exact_object_ids(get_all_statements(
            token, subject_id="R2004569", predicate_id=INCLUDES
        ))
        check("aio_profile_includes_GEO_and_AEO_as_study_scope", aio_includes == {"R2004579", "R2004580"}, sorted(aio_includes))

        # Paper and author immutability / bibliographic provenance.
        paper_cites = exact_object_ids(get_all_statements(
            token, subject_id=SOURCE_PAPER, predicate_id="P121000"
        ))
        paper_contributions = exact_object_ids(get_all_statements(
            token, subject_id=SOURCE_PAPER, predicate_id="P31"
        ))
        check("source_paper_retains_sixteen_citations", len(paper_cites) == EXPECTED_PAPER_CITES, len(paper_cites))
        check("source_paper_retains_original_five_contributions", paper_contributions == EXPECTED_PAPER_CONTRIBUTIONS, sorted(paper_contributions))
        check("source_paper_doi_and_title_match", paper.get("id") == SOURCE_PAPER and SOURCE_DOI in json.dumps(paper, ensure_ascii=False))
        author_metadata = comparison.get("authors") or []
        author_matches = [
            a for a in author_metadata
            if a.get("id") == AUTHOR
            and AUTHOR_ORCID in (a.get("identifiers") or {}).get("orcid", [])
            and a.get("homepage") == "https://danielberanek.cz/"
        ]
        check("comparison_author_ORCID_and_homepage", len(author_matches) == 1)

        # Confirm that the DIO profile still carries its theoretical reading trail.
        dio_recommendations = exact_object_ids(get_all_statements(
            token, subject_id="R2004570", predicate_id="P234000"
        ))
        check("DIO_profile_retains_seven_recommended_readings", len(dio_recommendations) == 7, sorted(dio_recommendations))

        result = {
            "audit": "STRICT_COMPARISON_RELEASE_GATE",
            "comparison_id": COMPARISON,
            "title": COMPARISON_TITLE,
            "published": comparison.get("published"),
            "checks": checks,
            "failed_checks": failures,
            "all_checks_pass": len(failures) == 0 and all(checks.values()),
            "counts": {
                "profiles": len(PROFILES),
                "dimensions": len(DIMENSIONS),
                "comparison_cells": cell_count,
                "cells_with_locator_and_P_or_I": evidence_count,
                "source_paper_citations": len(paper_cites),
                "source_paper_contributions": len(paper_contributions),
                "DIO_profile_recommended_readings": len(dio_recommendations),
            },
            "comparison_table": table,
            "profile_descriptions": profile_descriptions,
            "publication_recommendation": (
                "READY_FOR_HUMAN_FINAL_REVIEW; DO NOT PUBLISH AUTOMATICALLY"
                if len(failures) == 0 and all(checks.values())
                else "NOT_READY; RESOLVE_FAILED_CHECKS"
            ),
            "writes_performed": 0,
        }
        print("ORKG_COMPARISON_STRICT_RELEASE_GATE: " + ("SUCCESS" if result["all_checks_pass"] else "FAILED"))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["all_checks_pass"] else 1
    except common.SafeFailure as exc:
        print(f"ORKG_COMPARISON_STRICT_RELEASE_GATE: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ORKG_COMPARISON_STRICT_RELEASE_GATE: FAILED — unexpected {type(exc).__name__}; details omitted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] Strict release gate for Comparison R2004571: source scope, 30 cell provenance locators, P/I evidence codes, semantics, graph links, author metadata, and immutability of the source Paper.
