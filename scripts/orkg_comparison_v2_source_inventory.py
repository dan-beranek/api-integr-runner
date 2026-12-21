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

SOURCES = [
    # Canonical DIO/ODI authorial corpus
    ("manifest", "primary_dio_odi", "10.5281/zenodo.21610934",
     "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition"),
    ("dio_conceptual_framework_v1_1", "primary_dio_odi", "10.5281/zenodo.23305929",
     "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search"),
    ("entity_resolution_crisis_v1_1", "primary_dio_odi", "10.5281/zenodo.22416026",
     "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions"),
    ("minimum_viable_dio", "primary_dio_odi", "10.5281/zenodo.23226205",
     "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity"),
    ("reconstruction_failure_modes", "primary_dio_odi", "10.5281/zenodo.23269323",
     "From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"),
    ("dio_reference_model_v0_9", "reference_model", "10.5281/zenodo.24085589",
     "DIO/ODI Reference Model"),
    ("dio_measurement_methodology_v0_1_1", "primary_dio_odi_methodology", "10.5281/zenodo.25264409",
     "DIO Measurement Framework"),
    ("agentic_er_commit_boundary", "supporting_dio_odi_application", "10.5281/zenodo.23580733",
     "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution"),

    # Independent SEO / GEO / AEO / entity-resolution research
    ("seo_overview_2020", "independent_seo", "10.3390/fi12010006",
     "Search Engine Optimization"),
    ("academic_seo_scoping_review", "independent_seo", "10.1344/bid2024.53.02",
     "Identification of Positioning Factors in Academic SEO (ASEO) through a Scoping Review"),
    ("geo_foundational_kdd_2024", "independent_geo", "10.1145/3637528.3671900",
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
    ("entity_matching_survey_2026", "independent_entity_resolution", "10.1016/j.datak.2026.102575",
     "Heterogeneity in entity matching: A survey and experimental analysis"),
    ("temporal_entity_alignment_2023", "independent_temporal_kg", "10.1016/j.knosys.2023.110631",
     "Entity alignment for temporal knowledge graphs via adaptive graph networks"),
    ("rag_error_taxonomy_2025", "independent_rag", "10.48550/arXiv.2510.13975",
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

        inventory.append({
            "source_key": key,
            "source_role": role,
            "expected_doi": doi,
            "expected_title": expected_title,
            "match_count": len(matches),
            "matches": matches,
            "lookup_status": "matched" if matches else "not_found_by_exact_doi_or_title",
        })

    result = {
        "status": "READ_ONLY_INVENTORY_COMPLETE",
        "source_count": len(SOURCES),
        "sources_with_matches": sum(1 for item in inventory if item["matches"]),
        "sources_without_matches": sum(1 for item in inventory if not item["matches"]),
        "writes_performed": False,
        "endpoint": "GET /api/papers (DOI and exact-title lookups only)",
        "inventory": inventory,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as error:
        print(f"ORKG Paper inventory stopped safely: {error}")
        raise SystemExit(1)
