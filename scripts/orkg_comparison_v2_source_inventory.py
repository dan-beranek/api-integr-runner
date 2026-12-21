#!/usr/bin/env python3
"""Read-only inventory of ORKG Paper records for the Comparison v2 source corpus.

This script performs GET requests only. It never creates or modifies Papers,
Contributions, resources, statements, Comparisons, or publication metadata.
"""
from __future__ import annotations

import json
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"

KNOWN_DIO_PAPERS = [
    # Existing ORKG Paper records established by previous graph audits.
    ("R2000437", "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search"),
    ("R2000463", "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions"),
    ("R2000482", "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity"),
    ("R2000524", "From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"),
    ("R2001008", "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution"),
    ("R2003153", "From Metric Values to Configurations: A Multi-Metric Methodology for Observing Digital Identity Representations within Digital Identity Optimization (DIO)"),
]

KNOWN_NON_PAPER_RESOURCES = [
    # These are intentionally not treated as Papers in ORKG.
    ("manifest_dataset", "R2000442", "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition", "Dataset"),
    ("reference_model_concept_doi", "R2001013", "DIO/ODI Reference Model (concept DOI)", "Software/Reference Model"),
    ("reference_model_v0_9_0", "R2001055", "Daniel Beránek (2026) — DIO/ODI Reference Model (Version 0.9.0, software release)", "Software release"),
]

SOURCES = [
    # Primary DIO/ODI publication records located by exact DOI and title.
    ("dio_conceptual_framework_v1_1", "primary_dio_odi", "10.5281/zenodo.23305929",
     "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search"),
    ("dio_conceptual_framework_v1_historical", "historical_version_lineage", "10.5281/zenodo.21839423",
     "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search"),
    ("entity_resolution_crisis_v1_1", "primary_dio_odi", "10.5281/zenodo.22416026",
     "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions"),
    ("entity_resolution_crisis_v1_0_primary_text", "historical_version_lineage", "10.5281/zenodo.22257504",
     "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions"),
    ("minimum_viable_dio", "primary_dio_odi", "10.5281/zenodo.23226205",
     "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity"),
    ("reconstruction_failure_modes", "primary_dio_odi", "10.5281/zenodo.23269323",
     "From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"),
    ("dio_measurement_methodology_concept_doi", "primary_dio_odi_methodology", "10.5281/zenodo.25141903",
     "From Metric Values to Configurations: A Multi-Metric Methodology for Observing Digital Identity Representations within Digital Identity Optimization (DIO)"),
    ("dio_measurement_methodology_v0_1_0", "primary_dio_odi_methodology", "10.5281/zenodo.25141904",
     "From Metric Values to Configurations: A Multi-Metric Methodology for Observing Digital Identity Representations within Digital Identity Optimization (DIO)"),
    ("dio_measurement_methodology_v0_1_1", "primary_dio_odi_methodology", "10.5281/zenodo.25264409",
     "From Metric Values to Configurations: A Multi-Metric Methodology for Observing Digital Identity Representations within Digital Identity Optimization (DIO)"),
    ("agentic_er_commit_boundary_arxiv_v2", "supporting_dio_odi_application", "10.48550/arXiv.2610.37407",
     "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution"),
    ("agentic_er_commit_boundary_zenodo_v1", "supporting_dio_odi_application", "10.5281/zenodo.23580733",
     "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution"),

    # Independent SEO / GEO / AEO / entity-resolution research.
    ("seo_overview_2020", "independent_seo", "10.3390/fi12010006",
     "Search Engine Optimization"),
    ("academic_seo_scoping_review", "independent_seo", "10.1344/bid2024.53.02",
     "Identification of Positioning Factors in Academic SEO (ASEO) through a Scoping Review"),
    ("geo_foundational_kdd_2024", "independent_geo", "10.1145/3637528.3671900",
     "GEO: Generative Engine Optimization"),
    ("geo_foundational_arxiv_preprint", "historical_version_lineage", "10.48550/arXiv.2311.09735",
     "GEO: Generative Engine Optimization"),
    ("seo_ai_web_search_bibliometric_2026", "independent_seo_geo_aeo", "10.3390/fi18110610",
     "Positioning SEO in the Research Field of AI in Web Search: A Bibliometric Analysis and Agenda for Future Research"),
    ("geo_citation_absorption", "independent_geo_measurement_preprint", "10.48550/arXiv.2604.25707",
     "From Citation Selection to Citation Absorption: A Measurement Framework for Generative Engine Optimization Across AI Search Platforms"),
    ("geo_repeat_measurement", "independent_geo_measurement_preprint", "10.48550/arXiv.2604.07585",
     "Don't Measure Once: Measuring Visibility in AI Search (GEO)"),
    ("aeo_field_study", "independent_aeo_preprint", "10.48550/arXiv.2606.04362",
     "Disentangling Answer Engine Optimization from Platform Growth: A Log-Based Natural Experiment on ChatGPT Referral Traffic"),
    ("geo_critical_survey", "independent_geo_review_preprint", "10.48550/arXiv.2607.14035",
     "Optimizing Visibility in Generative Engines: A Critical Survey of Generative Engine Optimization (2023-2026)"),
    ("geo_competitive_citation_sigir_2026", "independent_geo", "10.1145/3805712.3808445",
     "What Gets Cited: Competitive GEO in AI Answer Engines"),
    ("geo_competitive_citation_arxiv_preprint", "historical_version_lineage", "10.48550/arXiv.2605.25517",
     "What Gets Cited: Competitive GEO in AI Answer Engines"),
    ("entity_matching_survey_2026", "independent_entity_resolution", "10.1016/j.datak.2026.102575",
     "Heterogeneity in entity matching: A survey and experimental analysis"),
    ("knowledge_graphs_industry_scale_2019", "independent_knowledge_graph", "10.1145/3329781.3332266",
     "Industry-scale knowledge graphs: Lessons and challenges"),
    ("temporal_entity_alignment_2023", "independent_temporal_kg", "10.1016/j.knosys.2023.110631",
     "Entity alignment for temporal knowledge graphs via adaptive graph networks"),
    ("rag_error_taxonomy_eacl_2026", "independent_rag", "10.18653/v1/2026.eacl-long.147",
     "Classifying and Addressing the Diversity of Errors in Retrieval-Augmented Generation Systems"),
    ("rag_error_taxonomy_arxiv_preprint", "historical_version_lineage", "10.48550/arXiv.2510.13975",
     "Classifying and Addressing the Diversity of Errors in Retrieval-Augmented Generation Systems"),
]

def fetch_papers(token: str, *, doi: str | None = None, title: str | None = None) -> list[dict]:
    params = {"page": 0, "size": 100}
    if doi:
        params["doi"] = doi
    if title:
        params["title"] = title
        params["exact"] = "true"
    query = urlencode(params)
    data = common.get_json(
        f"{common.ORKG_BASE}/api/papers?{query}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": PAPER_MEDIA,
        },
    )
    return common.page_content(data, "ORKG Paper inventory")

def main() -> int:
    token = common.obtain_token()

    known_papers = []
    for paper_id, expected_title in KNOWN_DIO_PAPERS:
        paper = common.get_json(
            f"{common.ORKG_BASE}/api/papers/{paper_id}",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": PAPER_MEDIA,
            },
        )
        identifiers = paper.get("identifiers") or {}
        publication = paper.get("publication_info") or {}
        observed_title = paper.get("title")
        known_papers.append({
            "id": paper_id,
            "expected_title": expected_title,
            "observed_title": observed_title,
            "title_matches": observed_title == expected_title,
            "doi_values": identifiers.get("doi"),
            "published_year": publication.get("published_year"),
            "contribution_count": len(paper.get("contributions") or []),
            "url": f"https://orkg.org/paper/{paper_id}",
        })

    non_paper_resources = []
    for key, resource_id, expected_label, expected_type in KNOWN_NON_PAPER_RESOURCES:
        resource = common.get_json(
            f"{common.ORKG_BASE}/api/resources/{resource_id}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        observed_label = resource.get("label")
        non_paper_resources.append({
            "key": key,
            "id": resource_id,
            "expected_label": expected_label,
            "observed_label": observed_label,
            "label_matches": observed_label == expected_label,
            "expected_orkg_type": expected_type,
            "classes": resource.get("classes"),
            "uri": resource.get("uri"),
            "url": f"https://orkg.org/resource/{resource_id}",
        })

    inventory = []
    for key, role, doi, expected_title in SOURCES:
        doi_matches = fetch_papers(token, doi=doi)
        title_matches = fetch_papers(token, title=expected_title)
        by_id = {}
        for item in doi_matches + title_matches:
            paper_id = item.get("id")
            if paper_id:
                by_id[paper_id] = item

        matches = []
        for paper_id, item in sorted(by_id.items()):
            identifiers = item.get("identifiers") or {}
            match_reason = []
            paper_dois = identifiers.get("doi") or []
            if isinstance(paper_dois, str):
                paper_dois = [paper_dois]
            if doi in paper_dois:
                match_reason.append("exact_doi")
            if item.get("title") == expected_title:
                match_reason.append("exact_title")
            matches.append({
                "id": paper_id,
                "title": item.get("title"),
                "doi_values": paper_dois,
                "published_year": (item.get("publication_info") or {}).get("published_year"),
                "publication_url": (item.get("publication_info") or {}).get("url"),
                "verified": item.get("verified"),
                "modifiable": item.get("modifiable"),
                "visibility": item.get("visibility"),
                "match_reason": match_reason,
                "url": f"https://orkg.org/paper/{paper_id}",
            })

        exact_doi_matches = [
            item for item in matches if "exact_doi" in item["match_reason"]
        ]
        exact_title_matches = [
            item for item in matches if "exact_title" in item["match_reason"]
        ]
        inventory.append({
            "source_key": key,
            "source_role": role,
            "expected_doi": doi,
            "expected_title": expected_title,
            "match_count": len(matches),
            "exact_doi_match_count": len(exact_doi_matches),
            "exact_title_match_count": len(exact_title_matches),
            "matches": matches,
            "lookup_status": (
                "exact_doi_verified" if exact_doi_matches
                else "title_match_only" if exact_title_matches
                else "not_found_by_exact_doi_or_title"
            ),
        })

    result = {
        "status": "READ_ONLY_INVENTORY_COMPLETE",
        "source_count": len(SOURCES),
        "sources_with_exact_doi_matches": sum(1 for item in inventory if item["exact_doi_match_count"]),
        "sources_with_title_only_matches": sum(1 for item in inventory if item["lookup_status"] == "title_match_only"),
        "sources_without_matches": sum(1 for item in inventory if not item["matches"]),
        "known_dio_paper_count": len(known_papers),
        "known_dio_papers_title_matches": sum(1 for item in known_papers if item["title_matches"]),
        "known_non_paper_resource_count": len(non_paper_resources),
        "known_non_paper_resources_label_matches": sum(1 for item in non_paper_resources if item["label_matches"]),
        "writes_performed": False,
        "endpoints": [
            "GET /api/papers/{id} for known DIO/ODI Paper records",
            "GET /api/resources/{id} for known Dataset/Software resources",
            "GET /api/papers (DOI and exact-title lookups) for independent literature"
        ],
        "known_dio_papers": known_papers,
        "known_non_paper_resources": non_paper_resources,
        "independent_literature_inventory": inventory,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as error:
        print(f"ORKG Paper inventory stopped safely: {error}")
        raise SystemExit(1)
# Read-only final preflight refresh authorized 2026-12-21; no runtime behavior change.
