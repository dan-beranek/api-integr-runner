#!/usr/bin/env python3
"""Publish the Crisis of Entity Resolution paper and its verified reference graph."""
from __future__ import annotations
import json, os, sys
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

import orkg_publish_manifest_dataset as common

ZENODO_RECORD_URL = "https://zenodo.org/api/records/22416026"
TITLE = "The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions"
CONCEPT_DOI = "10.5281/zenodo.22257503"
VERSION_DOIS = ["10.5281/zenodo.22257504", "10.5281/zenodo.22416026"]
SSRN_DOI = "10.2139/ssrn.7396398"
FIGSHARE_DOI = "10.6084/m9.figshare.33420025"
PUBLICATION_DATE = "2026-09-05"
PAPER_CLASS_ID = "Paper"
AUTHOR_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"
MANIFEST_ID = "R2000442"
MANIFEST_TITLE = "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition"
FRAMEWORK_ID = "R2000437"
FRAMEWORK_TITLE = "Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search"
RESEARCH_FIELDS = [
    ("R278", "Information Science"),
    ("R141823", "Semantic Web"),
]
DOI_PREDICATE = "P26"
URL_PREDICATE = "url"
AUTHOR_PREDICATE = "wikidata:P50"
DATE_PREDICATE = "wikidata:P577"
FIELD_PREDICATE = "P30"
BASED_ON_PREDICATE = "wikidata:P144"

# All entries are taken from the paper's published References section.
# DOI URLs are canonical identities where available; otherwise the cited
# publisher/source URL is used. Existing DIO corpus nodes are reused explicitly.
REFERENCES = [
    {"label": 'Ayoala & Fisher (2022) — Improving "entity linking" between texts and knowledge bases', "uri": "https://www.amazon.science/blog/improving-entity-linking-between-texts-and-knowledge-bases"},
    {"label": "Provatorova et al. (2021) — Robustness Evaluation of Entity Disambiguation Using Prior Probes: the Case of Entity Overshadowing", "uri": "https://doi.org/10.18653/v1/2021.emnlp-main.820"},
    {"label": "Gartner — Data Quality: Why It Matters and How to Achieve It", "uri": "https://www.gartner.com/en/data-analytics/topics/data-quality"},
    {"label": "Wang et al. (2025) — Match, Compare, or Select? An Investigation of Large Language Models for Entity Matching", "uri": "https://aclanthology.org/2025.coling-main.8/"},
    {"label": "Zaporojets et al. (2022) — TempEL: Linking Dynamically Evolving and Newly Emerging Entities", "uri": "https://doi.org/10.52202/068431-0135"},
    {"label": "Xian et al. (2024) — On the Vulnerability of Applying Retrieval-Augmented Generation within Knowledge-Intensive Application Domains", "uri": "https://arxiv.org/abs/2409.17275"},
    {"label": "Liu et al. (2024) — Lost in the Middle: How Language Models Use Long Contexts", "uri": "https://doi.org/10.1162/tacl_a_00638"},
    {"label": "Niu et al. (2024) — RAGTruth: A Hallucination Corpus for Developing Trustworthy Retrieval-Augmented Language Models", "uri": "https://doi.org/10.18653/v1/2024.acl-long.585"},
    {"label": "Cemri et al. (2025) — Why Do Multi-Agent LLM Systems Fail?", "uri": "https://neurips.cc/virtual/2025/poster/121528"},
    {"label": "Segner (2023) — The Annual State of Data Quality Survey", "uri": "https://montecarlo.ai/blog-data-quality-survey"},
    {"label": "Gartner (2025) — Lack of AI-Ready Data Puts AI Projects at Risk", "uri": "https://www.gartner.com/en/newsroom/press-releases/2025-02-26-lack-of-ai-ready-data-puts-ai-projects-at-risk"},
    {"label": "Milligan (2024) — 2024 State of Reliable AI Survey", "uri": "https://montecarlo.ai/blog-2024-state-of-reliable-ai-survey"},
    {"label": "Kahnke & Gotz (2024) — Data Quality Is The Primary Factor Limiting B2B GenAI Adoption", "uri": "https://www.forrester.com/blogs/gen-ai-data-quality-b2b/"},
    {"label": "Fivetran (2025) — Fivetran Report Finds Nearly Half of Enterprise AI Projects Fail Due To Poor Data Readiness", "uri": "https://www.fivetran.com/press/fivetran-report-finds-nearly-half-of-enterprise-ai-projects-fail-due-to-poor-data-readiness"},
    {"label": "Shimmin (2026) — Enterprise Data Analytics Survey Finds 59% Investing in Semantic Layers as Critical AI Infrastructure", "uri": "https://futurumgroup.com/press-release/enterprise-data-analytics-survey-finds-59-investing-in-semantic-layers-as-critical-ai-infrastructure/"},
    {"label": "Lifshitz & Hung (2024) — BC Tribunal Confirms Companies Remain Liable for Information Provided by AI Chatbot", "uri": "https://www.americanbar.org/groups/business_law/resources/business-law-today/2024-february/bc-tribunal-confirms-companies-remain-liable-information-provided-ai-chatbot"},
    {"label": "Beránek (2026) — DIO and ODI Manifesto: Nodal Point of Language Projections", "uri": "https://danielberanek.cz/manifest-dio/"},
    {"label": "Beránek (2026) — Manifesto of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI)", "uri": "https://danielberanek.cz/manifest-digital-identity-optimization-dio/"},
    {"label": MANIFEST_TITLE, "uri": "https://doi.org/10.5281/zenodo.21610934", "existing_id": MANIFEST_ID},
    {"label": FRAMEWORK_TITLE, "uri": "https://doi.org/10.5281/zenodo.21839423", "existing_id": FRAMEWORK_ID},
]

def get(url, headers=None):
    status, _, body = common.request_bytes(url, headers=headers)
    if status != 200:
        raise common.SafeFailure(f"GET failed with HTTP {status} for {url.split('?')[0]}.")
    return common.parse_json(body, "Remote API")

def verify_zenodo():
    record = get(ZENODO_RECORD_URL, {"Accept": "application/json"})
    md = record.get("metadata") or {}
    if md.get("title") != TITLE:
        raise common.SafeFailure("Zenodo title did not match the approved Crisis record.")
    if record.get("doi") != VERSION_DOIS[-1]:
        raise common.SafeFailure("Zenodo latest-version DOI changed; refusing stale publication.")
    if md.get("publication_date") != PUBLICATION_DATE:
        raise common.SafeFailure("Zenodo publication date changed; refusing stale metadata.")
    if (md.get("resource_type") or {}).get("type") != "publication":
        raise common.SafeFailure("Zenodo record is no longer typed as a publication.")
    creators = md.get("creators") or []
    if not any(common.creator_matches_author(c) for c in creators if isinstance(c, dict)):
        raise common.SafeFailure("Expected author was not found in Zenodo creator metadata.")
    return record

def predicate_by_label(token, label):
    q = urlencode({"q": label, "exact": "true", "page": 0, "size": 100})
    result = get(f"{common.ORKG_BASE}/api/predicates?{q}", common.api_headers(token))
    matches = [x for x in common.page_content(result, "ORKG predicate lookup") if x.get("label", "").casefold() == label.casefold()]
    if len(matches) != 1:
        raise common.SafeFailure(f"Expected exactly one ORKG predicate named {label!r}; found {len(matches)}.")
    return matches[0]["id"]

def ensure_uri_resource(token, ref):
    if ref.get("existing_id"):
        entity = common.verify_entity(token, "resources", ref["existing_id"], ref["label"])
        if entity.get("uri") not in (None, ref["uri"]):
            raise common.SafeFailure(f"Existing corpus resource URI mismatch for {ref['label']!r}.")
        return ref["existing_id"], False
    matches = common.find_resources_by_exact_label(token, ref["label"])
    if len(matches) > 1:
        raise common.SafeFailure(f"Multiple exact ORKG resources match reference {ref['label']!r}.")
    if matches:
        item = matches[0]
        if item.get("uri") != ref["uri"]:
            raise common.SafeFailure(
                f"Existing reference resource has a missing or different URI: {ref['label']!r}. "
                "Manual identity resolution is required."
            )
        return item["id"], False
    rid = common.post_entity(token, "resources", {"label": ref["label"], "uri": ref["uri"]}, "R", "ORKG reference resource creation")
    entity = common.get_json(f"{common.ORKG_BASE}/api/resources/{rid}", headers=common.api_headers(token))
    if entity.get("id") != rid or entity.get("label") != ref["label"] or entity.get("uri") != ref["uri"]:
        raise common.SafeFailure(f"New reference resource {rid} failed identity read-back.")
    return rid, True

def main():
    write_started = False
    paper_id = None
    try:
        print("ORKG Crisis of Entity Resolution publication — PRODUCTION")
        verify_zenodo()
        token = common.obtain_token()
        user = common.get_json(f"{common.ORKG_BASE}/api/user", headers=common.api_headers(token))
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")
        common.verify_entity(token, "classes", PAPER_CLASS_ID, "Paper")
        common.verify_entity(token, "resources", AUTHOR_ID, AUTHOR_LABEL, expected_class="Author")
        common.verify_entity(token, "resources", MANIFEST_ID, MANIFEST_TITLE, expected_class="Dataset")
        common.verify_entity(token, "resources", FRAMEWORK_ID, FRAMEWORK_TITLE, expected_class="Paper")
        for fid, label in RESEARCH_FIELDS:
            common.verify_entity(token, "resources", fid, label, expected_class="ResearchField")
        for pid, label in [(DOI_PREDICATE, "doi"), (URL_PREDICATE, "url"), (AUTHOR_PREDICATE, "author"), (DATE_PREDICATE, "publication date"), (FIELD_PREDICATE, "research field"), (BASED_ON_PREDICATE, "based on")]:
            common.verify_entity(token, "predicates", pid, label)
        cites_id = predicate_by_label(token, "cites")
        doi_literals = [CONCEPT_DOI, *VERSION_DOIS, SSRN_DOI, FIGSHARE_DOI]
        existing = common.find_resources_by_exact_label(token, TITLE)
        if len(existing) > 1:
            raise common.SafeFailure("Multiple exact Crisis paper resources already exist.")
        if existing and PAPER_CLASS_ID not in (existing[0].get("classes") or []):
            raise common.SafeFailure("An exact Crisis title exists but is not classified as Paper.")
        expected_subjects = {item.get("id") for item in existing}
        for doi in doi_literals:
            linked = common.find_literals_by_exact_label(token, doi, "xsd:string")
            if len(linked) > 1:
                raise common.SafeFailure(f"Multiple exact DOI literals already exist for {doi}.")
            if linked:
                doi_edges = common.get_statements(token, predicate_id=DOI_PREDICATE, object_id=linked[0]["id"])
                foreign = {(edge.get("subject") or {}).get("id") for edge in doi_edges} - expected_subjects
                if foreign:
                    raise common.SafeFailure(f"DOI {doi} is already linked to another ORKG resource.")
        for ref in REFERENCES:
            if ref.get("existing_id"):
                entity = common.verify_entity(token, "resources", ref["existing_id"], ref["label"])
                if entity.get("uri") not in (None, ref["uri"]):
                    raise common.SafeFailure(f"Existing corpus resource URI mismatch for {ref['label']!r}.")
                continue
            matches = common.find_resources_by_exact_label(token, ref["label"])
            if len(matches) > 1:
                raise common.SafeFailure(f"Ambiguous reference identity: {ref['label']!r}.")
            if matches and matches[0].get("uri") != ref["uri"]:
                raise common.SafeFailure(
                    f"Existing reference resource has a missing or different URI: {ref['label']!r}. "
                    "Manual identity resolution is required."
                )
        write_started = True
        paper_id, created = common.ensure_resource(token, TITLE, PAPER_CLASS_ID, "Paper")
        resource = common.get_json(f"{common.ORKG_BASE}/api/resources/{paper_id}", headers=common.api_headers(token))
        if resource.get("id") != paper_id or resource.get("label") != TITLE or PAPER_CLASS_ID not in (resource.get("classes") or []):
            raise common.SafeFailure("Crisis Paper resource failed read-back verification.")
        paper_author_sync = common.update_paper_authors(token, paper_id, TITLE)
        statements = []
        for pred, value, dtype in [(DOI_PREDICATE, CONCEPT_DOI, "xsd:string"), (URL_PREDICATE, f"https://doi.org/{CONCEPT_DOI}", "xsd:anyURI"), (DATE_PREDICATE, PUBLICATION_DATE, "xsd:date")]:
            lid, _ = common.ensure_literal(token, value, dtype)
            sid, _ = common.ensure_statement(token, paper_id, pred, lid)
            statements.append((sid, paper_id, pred, lid))
        for doi in [*VERSION_DOIS, SSRN_DOI, FIGSHARE_DOI]:
            lid, _ = common.ensure_literal(token, doi, "xsd:string")
            sid, _ = common.ensure_statement(token, paper_id, DOI_PREDICATE, lid)
            statements.append((sid, paper_id, DOI_PREDICATE, lid))
        for pred, oid in [(AUTHOR_PREDICATE, AUTHOR_ID), *[(FIELD_PREDICATE, fid) for fid, _ in RESEARCH_FIELDS], (BASED_ON_PREDICATE, MANIFEST_ID)]:
            sid, _ = common.ensure_statement(token, paper_id, pred, oid)
            statements.append((sid, paper_id, pred, oid))
        citation_nodes = []
        for ref in REFERENCES:
            rid, was_created = ensure_uri_resource(token, ref)
            sid, _ = common.ensure_statement(token, paper_id, cites_id, rid)
            statements.append((sid, paper_id, cites_id, rid))
            citation_nodes.append({"id": rid, "label": ref["label"], "uri": ref["uri"], "created_in_this_run": was_created})
        for sid, subject, pred, obj in statements:
            common.verify_statement(token, sid, subject, pred, obj)
        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({"paper_id": paper_id, "paper_url": f"{common.ORKG_BASE}/resource/{paper_id}", "title": TITLE, "concept_doi": CONCEPT_DOI, "version_dois": VERSION_DOIS, "ssrn_doi": SSRN_DOI, "figshare_doi": FIGSHARE_DOI, "author_id": AUTHOR_ID, "native_author_metadata": paper_author_sync, "research_fields": [x[1] for x in RESEARCH_FIELDS], "based_on": MANIFEST_ID, "cites_predicate": cites_id, "reference_count": len(citation_nodes), "references": citation_nodes, "verified_statement_count": len(statements), "resource_created_in_this_run": created, "verification": "VERIFIED"}, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"PUBLICATION_RESULT: FAILED — {exc}", file=sys.stderr)
        if write_started:
            print(f"IMPORTANT: Writes may have been attempted; Crisis resource ID: {paper_id or 'unknown'}. Check ORKG before retry.", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"PUBLICATION_RESULT: FAILED — unexpected {type(exc).__name__}; sensitive details omitted.", file=sys.stderr)
        if write_started:
            print(f"IMPORTANT: Writes may have been attempted; Crisis resource ID: {paper_id or 'unknown'}. Check ORKG before retry.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
