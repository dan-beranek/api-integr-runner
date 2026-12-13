#!/usr/bin/env python3
"""Read-only Figshare account inspection and controlled DIO-MF preprint publication."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests

API = "https://api.figshare.com/v3"
AUTHOR_ID = 24574920
AUTHOR_NAME = "Daniel Beránek"
ORCID = "0009-0004-0050-0264"
TITLE = (
    "From Metric Values to Configurations: A Multi-Metric Methodology "
    "for Observing Digital Identity Representations within Digital Identity Optimization (DIO)"
)
VERSION = "0.1.0"
PDF_NAME = "DIO-MF-v0.1.0-Full-Text.pdf"
ZENODO_DOI = "10.5281/zenodo.25141904"
REFERENCE_MODEL_DOI = "10.5281/zenodo.24085589"
PROJECT_URL = "https://method.danielberanek.cz/"
REPO_URL = "https://github.com/dan-beranek/dio-measurement-framework"
OVERVIEW_URL = "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/"
HTML_URL = "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/"
CC_BY_URL = "https://creativecommons.org/licenses/by/4.0/"

ABSTRACT = (
    "Digital entities are represented across multiple platforms, datasets, knowledge graphs, "
    "documents, and information systems. These representations may overlap, diverge, omit "
    "relevant elements, or connect to different surrounding entities. Aggregate metrics can "
    "summarize selected properties, while disaggregated reports can expose component values and "
    "provenance. The remaining methodological problem is how to connect those observations "
    "reproducibly when they concern uncertain referent assignments, shared source lineages, and "
    "claims with different periods of validity. This paper presents the DIO Measurement "
    "Methodology (DIO-MF), a developing multi-metric methodology for observing, describing, "
    "comparing, and researching metric configurations derived from observations of digital "
    "identity representations. It distinguishes metric values, metric configurations, execution "
    "configurations, and hypotheses that associate representations with referents. It organizes "
    "observations across structural, narrative, and relational layers and specifies a provisional "
    "Cross-Metric Pattern Analysis (CMPA) protocol based on explicit representation, assertion, "
    "query, time, assignment, and source-lineage identifiers. A positive and negative synthetic "
    "case involving two namesakes, a legitimate affiliation change, and duplicated copies of one "
    "profile demonstrate evidence-sensitive diagnostic joins: a merge is supported when distinct "
    "referents are independently established and remains unresolved when that evidence is removed. "
    "The example is deterministic but is not an empirical validation study. The initial catalogue "
    "contains twelve metric specifications at different maturity levels; none is classified as "
    "operational or validated for a declared scope. The paper defines the scope and architecture of "
    "the methodology, makes its interpretation boundaries explicit, and outlines a metric-specific "
    "validation agenda."
)

KEYWORDS = [
    "digital identity", "entity representation", "entity resolution",
    "measurement methodology", "multi-metric analysis", "semantic alignment",
    "knowledge graphs", "provenance", "temporal validity", "measurement validity",
]
REFERENCE_ITEMS = [
    ("The anatomy of a large-scale hypertextual Web search engine", "10.1016/S0169-7552(98)00110-X", "DOI"),
    ("Current concerns in validity theory", "10.1111/j.1745-3984.2001.tb01130.x", "DOI"),
    ("Evaluation of entity resolution approaches on real-world match problems", "10.14778/1920841.1920904", "DOI"),
    ("Validity of psychological assessment", "10.1037/0003-066X.50.9.741", "DOI"),
    ("The PageRank citation ranking: Bringing order to the Web", "https://ilpubs.stanford.edu:8090/422/", "URL"),
    ("A mathematical theory of communication", "10.1002/j.1538-7305.1948.tb01338.x", "DOI"),
    ("The FAIR Guiding Principles for scientific data management and stewardship", "10.1038/sdata.2016.18", "DOI"),
    ("Correlation coefficients and semantic textual similarity", "10.18653/v1/N19-1100", "DOI"),
    ("DIO/ODI Reference Model (Version 0.9.0)", REFERENCE_MODEL_DOI, "DOI"),
]


def doi_url(doi: str) -> str:
    return f"https://doi.org/{doi}"


def bibliography() -> list[str]:
    return [doi_url(identifier) if kind == "DOI" else identifier
            for _, identifier, kind in REFERENCE_ITEMS]


def related_materials() -> list[dict[str, Any]]:
    """Figshare uses DataCite relation names for these typed external links."""
    result = [
        {"title": title, "identifier": identifier, "identifier_type": kind,
         "relation": "Cites", "is_linkout": True}
        for title, identifier, kind in REFERENCE_ITEMS
    ]
    result.extend([
        {"title": "DIO/ODI Reference Model v0.9.0", "identifier": REFERENCE_MODEL_DOI,
         "identifier_type": "DOI", "relation": "IsDerivedFrom", "is_linkout": True},
        {"title": TITLE, "identifier": ZENODO_DOI, "identifier_type": "DOI",
         "relation": "IsIdenticalTo", "is_linkout": True},
        {"title": "DIO Measurement Methodology", "identifier": PROJECT_URL,
         "identifier_type": "URL", "relation": "IsDocumentedBy", "is_linkout": True},
        {"title": "DIO-MF source repository", "identifier": REPO_URL,
         "identifier_type": "URL", "relation": "IsSupplementedBy", "is_linkout": True},
        {"title": "DIO-MF 0.1.0 full-text HTML", "identifier": HTML_URL,
         "identifier_type": "URL", "relation": "IsIdenticalTo", "is_linkout": True},
        {"title": "DIO-MF 0.1.0 structured overview", "identifier": OVERVIEW_URL,
         "identifier_type": "URL", "relation": "IsSupplementedBy", "is_linkout": True},
    ])
    return result


def build_description() -> str:
    return "\n".join([
        f"<p><strong>Abstract.</strong> {html.escape(ABSTRACT)}</p>",
        (
            "<p><strong>Canonical archival version:</strong> The canonical archival version "
            "of this preprint is deposited in Zenodo DOI "
            f'<a href="{doi_url(ZENODO_DOI)}">{ZENODO_DOI}</a>.</p>'
        ),
        (
            "<p><strong>Publication scope:</strong> This item contains exactly one file, "
            f"<code>{PDF_NAME}</code>, the full-text PDF of DIO-MF version {VERSION}. "
            "It excludes source code, standalone LaTeX, machine-readable specifications, "
            "schemas, website bundles, and supplementary files.</p>"
        ),
        (
            "<p><strong>Software and licensing:</strong> CC BY 4.0 applies to this scholarly "
            "preprint and its PDF only, not the software implementation or build tooling. "
            f'<a href="{CC_BY_URL}">CC BY 4.0 terms</a>. '
            f'<a href="{REPO_URL}">The source repository</a> is a separate related resource.</p>'
        ),
        (
            "<p><strong>Related resources:</strong> The "
            f'<a href="{PROJECT_URL}">DIO Measurement Methodology website</a> provides '
            "the structured overview and full-text HTML. The methodology builds on "
            f'<a href="{doi_url(REFERENCE_MODEL_DOI)}">DIO/ODI Reference Model v0.9.0</a>.</p>'
        ),
    ])


def api_token() -> str:
    value = os.environ.get("FIGSHARE_API_KEY", "").strip()
    if not value:
        raise RuntimeError("FIGSHARE_API_KEY is not configured in api-integr-runner.")
    return value


def api_request(method: str, endpoint: str, *, payload: dict[str, Any] | None = None,
                params: dict[str, Any] | None = None,
                expected: tuple[int, ...] = (200,), timeout: int = 45) -> Any:
    url = endpoint if endpoint.startswith("https://") else f"{API}/{endpoint.lstrip('/')}"
    headers = {"Authorization": f"token {api_token()}", "Accept": "application/json",
               "User-Agent": "DIO-MF Figshare Publisher/0.1"}
    response = requests.request(method, url, headers=headers, json=payload,
                                params=params, timeout=timeout)
    if response.status_code not in expected:
        # Never log headers, request content, or arbitrary API response bodies.
        raise RuntimeError(
            f"Figshare API {method} {urlparse(url).path} returned HTTP {response.status_code}."
        )
    return response.json() if response.content else {}


def as_list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [v for v in value if isinstance(v, dict)]
    if isinstance(value, dict):
        for key in ("items", "data", "results", "categories", "item_types", "licenses"):
            if isinstance(value.get(key), list):
                return [v for v in value[key] if isinstance(v, dict)]
    return []


def numeric_id(value: dict[str, Any]) -> int | None:
    try:
        return int(value.get("id", value.get("value")))
    except (TypeError, ValueError):
        return None


def flatten_categories(nodes: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    result: dict[int, dict[str, Any]] = {}

    def visit(node: dict[str, Any], parents: tuple[str, ...] = ()) -> None:
        cid = numeric_id(node)
        title = str(node.get("title") or node.get("name") or "").strip()
        if cid is not None:
            result[cid] = {
                "id": cid, "title": title,
                "path": node.get("path") or " > ".join((*parents, title)).strip(" >"),
                "source_id": node.get("source_id"), "taxonomy_id": node.get("taxonomy_id"),
                "parent_id": node.get("parent_id"),
            }
        children = node.get("children") or node.get("subcategories") or []
        if isinstance(children, list):
            for child in children:
                if isinstance(child, dict):
                    visit(child, (*parents, title) if title else parents)

    for node in nodes:
        visit(node)
    return result
