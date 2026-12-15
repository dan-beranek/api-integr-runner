#!/usr/bin/env python3
"""Complete and verify the ORKG metadata and graph for DIO-MF preprint 0.1.0.

The repair is manual-workflow-only and idempotent. It fills native Paper metadata,
adds the corresponding bibliographic graph statements, resolves all nine cited
works, and connects the paper to its curated DIO/ODI research context. It never
changes an existing conflicting identity or silently invents a reference target.
"""
from __future__ import annotations

import json
from urllib.parse import urlencode, urljoin, urlsplit

import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE
PAPER_MEDIA = "application/vnd.orkg.paper.v2+json"
CONTRIBUTION_MEDIA = "application/vnd.orkg.contribution.v2+json"

PAPER_ID = "R2003153"
PAPER_TITLE = (
    "From Metric Values to Configurations: A Multi-Metric Methodology for "
    "Observing Digital Identity Representations within Digital Identity "
    "Optimization (DIO)"
)
PAPER_CONCEPT_DOI = "10.5281/zenodo.25141903"
PAPER_VERSION_DOI = "10.5281/zenodo.25141904"
PAPER_DOI = PAPER_CONCEPT_DOI
PAPER_DOIS = (
    PAPER_CONCEPT_DOI,
    PAPER_VERSION_DOI,
    "10.6084/m9.figshare.35308921",
    "10.13140/RG.2.2.13999.37285",
)
PAPER_DOI_URL = f"https://doi.org/{PAPER_DOI}"
PAPER_DOI_URLS = tuple(f"https://doi.org/{doi}" for doi in PAPER_DOIS)
ALLOWED_PRIOR_PRIMARY_URLS = set(PAPER_DOI_URLS) | {
    "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/",
    "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/",
}
PUBLICATION_DATE = "2026-12-13"
PUBLICATION_INFO = {
    "published_month": 12,
    "published_year": 2026,
    "published_in": "Zenodo",
    "url": PAPER_DOI_URL,
}

AUTHOR_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"
AUTHOR_METADATA = common.PAPER_AUTHOR_METADATA[0]

RESEARCH_FIELD_ID = "R278"
RESEARCH_FIELD_LABEL = "Information Science"

CONTRIBUTION_LABEL = (
    "Metric configurations as the object of observation and cross-metric "
    "relationships as the subject of analysis"
)
CONTRIBUTION_CLASS_ID = "Contribution"
INTRODUCES_PREDICATE_ID = "P20115"
INTRODUCES_PREDICATE_LABEL = "introduces"
METHOD_ID = "R2003156"
METHOD_LABEL = "DIO Measurement Methodology (DIO-MF), version 0.1.0"
METHOD_URI = (
    "https://method.danielberanek.cz/publications/"
    "dio-measurement-framework/0.1.0/"
)

ABSTRACT = (
    "Digital entities are represented across multiple platforms, datasets, "
    "knowledge graphs, documents, and information systems. These representations "
    "may overlap, diverge, omit relevant elements, or connect to different "
    "surrounding entities. Aggregate metrics can summarize selected properties, "
    "while disaggregated reports can expose component values and provenance. The "
    "remaining methodological problem is how to connect those observations "
    "reproducibly when they concern uncertain referent assignments, shared source "
    "lineages, and claims with different periods of validity. This paper presents "
    "the DIO Measurement Methodology (DIO-MF), a developing multi-metric "
    "methodology for observing, describing, comparing, and researching metric "
    "configurations derived from observations of digital identity representations. "
    "It distinguishes metric values, metric configurations, execution configurations, "
    "and hypotheses that associate representations with referents. It organizes "
    "observations across structural, narrative, and relational layers and specifies "
    "a provisional Cross-Metric Pattern Analysis (CMPA) protocol based on explicit "
    "representation, assertion, query, time, assignment, and source-lineage "
    "identifiers. A positive and negative synthetic case involving two namesakes, "
    "a legitimate affiliation change, and duplicated copies of one profile "
    "demonstrate evidence-sensitive diagnostic joins: a merge is supported when "
    "distinct referents are independently established and remains unresolved when "
    "that evidence is removed. The example is deterministic but is not an empirical "
    "validation study. The initial catalogue contains twelve metric specifications "
    "at different maturity levels; none is classified as operational or validated "
    "for a declared scope. The paper defines the scope and architecture of the "
    "methodology, makes its interpretation boundaries explicit, and outlines a "
    "metric-specific validation agenda."
)

# Exact bibliography from the released 0.1.0 full-text manuscript, revision 10.
# Titles, author spellings, venues, years, and DOI/URL identifiers are pinned to
# the published manuscript; no later source-repository bibliography is substituted.
REFERENCE_PAPERS = (
    {
        "title": "The anatomy of a large-scale hypertextual Web search engine",
        "authors": ["Sergey Brin", "Lawrence Page"],
        "year": 1998,
        "published_in": "Computer Networks and ISDN Systems",
        "doi": "10.1016/S0169-7552(98)00110-X",
        "url": "https://doi.org/10.1016/S0169-7552(98)00110-X",
    },
    {
        "title": "Current concerns in validity theory",
        "authors": ["Michael T. Kane"],
        "year": 2001,
        "published_in": "Journal of Educational Measurement",
        "doi": "10.1111/j.1745-3984.2001.tb01130.x",
        "url": "https://doi.org/10.1111/j.1745-3984.2001.tb01130.x",
    },
    {
        "title": "Evaluation of entity resolution approaches on real-world match problems",
        "authors": ["Hanna Köpcke", "Andreas Thor", "Erhard Rahm"],
        "year": 2010,
        "published_in": "Proceedings of the VLDB Endowment",
        "doi": "10.14778/1920841.1920904",
        "url": "https://doi.org/10.14778/1920841.1920904",
    },
    {
        "title": (
            "Validity of psychological assessment: Validation of inferences from "
            "persons' responses and performances as scientific inquiry into score meaning"
        ),
        "authors": ["Samuel Messick"],
        "year": 1995,
        "published_in": "American Psychologist",
        "doi": "10.1037/0003-066X.50.9.741",
        "url": "https://doi.org/10.1037/0003-066X.50.9.741",
    },
    {
        "title": "The PageRank citation ranking: Bringing order to the Web",
        "authors": [
            "Lawrence Page",
            "Sergey Brin",
            "Rajeev Motwani",
            "Terry Winograd",
        ],
        "year": 1999,
        "published_in": "Stanford InfoLab Technical Report",
        "doi": None,
        "url": "https://ilpubs.stanford.edu:8090/422/",
    },
    {
        "title": "A mathematical theory of communication",
        "authors": ["Claude E. Shannon"],
        "year": 1948,
        "published_in": "The Bell System Technical Journal",
        "doi": "10.1002/j.1538-7305.1948.tb01338.x",
        "url": "https://doi.org/10.1002/j.1538-7305.1948.tb01338.x",
    },
    {
        "title": "The FAIR Guiding Principles for scientific data management and stewardship",
        "authors": [
            "Mark D. Wilkinson",
            "Michel Dumontier",
            "IJsbrand Jan Aalbersberg",
        ],
        "year": 2016,
        "published_in": "Scientific Data",
        "doi": "10.1038/sdata.2016.18",
        "url": "https://doi.org/10.1038/sdata.2016.18",
    },
    {
        "title": "Correlation coefficients and semantic textual similarity",
        "authors": [
            "Vitaly Zhelezniak",
            "Aleksandar Savkov",
            "Andrew Shen",
            "Nils Hammerla",
        ],
        "year": 2019,
        "published_in": (
            "Proceedings of the 2019 Conference of the North American Chapter "
            "of the Association for Computational Linguistics: Human Language Technologies"
        ),
        "doi": "10.18653/v1/N19-1100",
        "url": "https://doi.org/10.18653/v1/N19-1100",
    },
)

# The ORKG create-paper endpoint requires exactly one ResearchField. All
# bibliography entries are scholarly works from different disciplines; use the
# common root field rather than incorrectly assigning every cited work to the
# target paper's narrower Information Science field.
REFERENCE_RESEARCH_FIELD_ID = "R11"
REFERENCE_RESEARCH_FIELD_LABEL = "Science"

REFERENCE_MODEL_ID = "R2001055"
REFERENCE_MODEL_LABEL = (
    "Daniel Beránek (2026) — DIO/ODI Reference Model "
    "(Version 0.9.0, software release)"
)
REFERENCE_MODEL_DOI = "10.5281/zenodo.24085589"

# Curated direct context links. These are not all treated as citations: only the
# nine works explicitly listed in the manuscript bibliography receive Cites edges.
RELATED_RESOURCES = (
    {
        "id": "R2000441",
        "label": "Digital Identity Optimization (DIO)",
        "classes": ["C123080"],
        "uri": "https://doi.org/10.5281/zenodo.21839422",
    },
    {
        "id": "R2000437",
        "label": (
            "Digital Identity Optimization (DIO): A Conceptual Framework for "
            "Entity-Based Visibility in the Age of AI-Mediated Search"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2000442",
        "label": (
            "Manifest of Digital Identity Optimization (DIO) and Ontology of "
            "Digital Identity (ODI): Canonical Multilingual Edition"
        ),
        "classes": ["Dataset"],
        "uri": None,
    },
    {
        "id": "R2000463",
        "label": (
            "The Crisis of Entity Resolution in Heterogeneous AI Environments: "
            "Data, Financial, and Semantic Dimensions"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2000482",
        "label": (
            "Minimum Viable Digital Identity Optimization (DIO): From Adversarial "
            "Reduction to the Semantic Field Dynamics of Digital Identity"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2000524",
        "label": (
            "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
            "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2001008",
        "label": (
            "Constraining the Commit Boundary: A DIO/ODI-Informed Authorization "
            "Guardrail for Agentic Entity Resolution"
        ),
        "classes": ["Paper"],
        "uri": None,
    },
    {
        "id": "R2001013",
        "label": "DIO/ODI Reference Model (concept DOI)",
        "classes": [],
        "uri": "https://doi.org/10.5281/zenodo.23272897",
    },
    {
        "id": "R2001050",
        "label": "DIO/ODI Reference Vocabulary (SKOS ConceptScheme)",
        "classes": [],
        "uri": "https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary",
    },
    {
        "id": REFERENCE_MODEL_ID,
        "label": REFERENCE_MODEL_LABEL,
        "classes": [],
        "uri": f"https://doi.org/{REFERENCE_MODEL_DOI}",
    },
    {
        "id": METHOD_ID,
        "label": METHOD_LABEL,
        "classes": [],
        "uri": METHOD_URI,
    },
)

PREDICATES = (
    ("P26", "doi"),
    ("url", "url"),
    ("description", "description"),
    ("wikidata:P50", "author"),
    ("wikidata:P577", "publication date"),
    ("P30", "research field"),
    ("P121000", "Cites"),
    ("P15001", "related to"),
    ("wikidata:P144", "based on"),
)
DOI_PREDICATE_ID = "P26"
URL_PREDICATE_ID = "url"
DESCRIPTION_PREDICATE_ID = "description"
AUTHOR_PREDICATE_ID = "wikidata:P50"
PUBLICATION_DATE_PREDICATE_ID = "wikidata:P577"
RESEARCH_FIELD_PREDICATE_ID = "P30"
CITES_PREDICATE_ID = "P121000"
RELATED_TO_PREDICATE_ID = "P15001"
BASED_ON_PREDICATE_ID = "wikidata:P144"


class RepairError(common.SafeFailure):
    """The existing ORKG identity or graph is not in the approved state."""


def fail(message: str) -> None:
    raise RepairError(message)


def paper_headers(token: str) -> dict[str, str]:
    return {
        "Accept": PAPER_MEDIA,
        "Content-Type": f"{PAPER_MEDIA};charset=UTF-8",
        "Authorization": f"Bearer {token}",
    }


def lookup_paper(token: str, parameter: str, value: str) -> str | None:
    params = {parameter: value}
    if parameter == "title":
        params["exact"] = "true"
    status, headers, _ = common.request_bytes(
        f"{ORKG_BASE}/api/papers?{urlencode(params)}",
        method="HEAD",
        headers={"Accept": PAPER_MEDIA, "Authorization": f"Bearer {token}"},
    )
    if status == 404:
        return None
    if status == 200:
        location = headers.get("Location")
        if not location:
            fail(f"ORKG Paper lookup found {parameter} but returned no Location.")
        path = urlsplit(urljoin(ORKG_BASE, location)).path.rstrip("/")
        paper_id = path.rsplit("/", 1)[-1]
        if not paper_id.startswith("R") or paper_id in {"papers", "resources"}:
            fail("ORKG Paper lookup returned an invalid Paper ID.")
        return paper_id
    fail(f"ORKG Paper lookup returned HTTP {status} for {parameter}.")


def create_reference_payload(spec: dict) -> dict:
    """Build a Paper v2 create request matching ORKG's POST-specific DTO."""
    # The current ORKG Paper API uses a list of strings for each identifier
    # namespace, including DOI. Keep this aligned with Paper v2 read-back and
    # the current official client documentation.
    identifiers = {"doi": [spec["doi"]]} if spec.get("doi") else {}
    publication_info = {
        "published_year": spec["year"],
        "published_in": spec["published_in"],
        "url": spec["url"],
    }
    authors = [
        {"id": None, "name": name, "identifiers": None, "homepage": None}
        for name in spec["authors"]
    ]
    return {
        "title": spec["title"],
        # CreatePaperRequest validates exactly one research field. The broad
        # Science root avoids assigning a false discipline to heterogeneous
        # bibliography entries.
        "research_fields": [REFERENCE_RESEARCH_FIELD_ID],
        "identifiers": identifiers,
        "publication_info": publication_info,
        "authors": authors,
        "organizations": [],
        "observatories": [],
        "extraction_method": "MANUAL",
    }


def create_reference_paper(token: str, spec: dict) -> str:
    payload = create_reference_payload(spec)
    status, headers, body = common.request_bytes(
        f"{ORKG_BASE}/api/papers",
        method="POST",
        headers=paper_headers(token),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    # The current ORKG Paper controller returns 204 No Content with the
    # created Paper ID in Location; tolerate 201 as documented by older API
    # descriptions and use the same verified Location/ID extraction.
    if status not in (200, 201, 204):
        problem = {}
        try:
            candidate = json.loads(body.decode("utf-8"))
            if isinstance(candidate, dict):
                problem = {
                    "type": candidate.get("type"),
                    "title": candidate.get("title"),
                    "pointer": candidate.get("pointer"),
                    "detail": candidate.get("detail"),
                }
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass
        fail(
            f"ORKG reference Paper creation returned HTTP {status} for "
            f"{spec['title']!r}: {json.dumps(problem, ensure_ascii=False)}. "
            "No automatic retry was attempted."
        )
    return common.extract_created_id(headers, body, "R", "ORKG reference Paper creation")


def verify_paper_resource(
    token: str,
    paper_id: str,
    expected_title: str,
    *,
    strict_title: bool = True,
) -> dict:
    resource = common.get_json(
        f"{ORKG_BASE}/api/resources/{paper_id}",
        headers=common.api_headers(token),
    )
    if resource.get("id") != paper_id:
        fail(f"ORKG reference resource {paper_id} returned a different ID.")
    if strict_title and resource.get("label") != expected_title:
        fail(
            f"ORKG reference {paper_id} title differs from the pinned bibliography "
            f"entry {expected_title!r}."
        )
    if "Paper" not in (resource.get("classes") or []):
        fail(f"ORKG reference {paper_id} is not typed as Paper.")
    return resource


def resolve_reference_paper(token: str, spec: dict) -> tuple[str, bool]:
    """Resolve by DOI/title first; create only when no canonical ORKG paper exists."""
    doi_id = lookup_paper(token, "doi", spec["doi"]) if spec.get("doi") else None
    title_id = lookup_paper(token, "title", spec["title"])
    if doi_id and title_id and doi_id != title_id:
        fail(
            f"Reference DOI and exact title resolve to different ORKG Papers: "
            f"{spec['title']!r}."
        )
    if doi_id or title_id:
        paper_id = doi_id or title_id
        verify_paper_resource(token, paper_id, spec["title"])
        return paper_id, False

    # A legacy Paper resource may have a DOI/URI statement without being returned
    # by the native Paper lookup. Reuse it only when the exact DOI URI is unique.
    uri_matches = common.find_resources_by_uri(token, spec["url"])
    if len(uri_matches) > 1:
        fail(f"Multiple ORKG resources use the reference URI {spec['url']!r}.")
    if uri_matches:
        item = uri_matches[0]
        if item.get("label") != spec["title"] or "Paper" not in (item.get("classes") or []):
            fail(
                f"Reference URI {spec['url']!r} is attached to a conflicting ORKG resource."
            )
        return item["id"], False

    paper_id = create_reference_paper(token, spec)
    verify_paper_resource(token, paper_id, spec["title"])
    return paper_id, True


def verify_predicate(token: str, predicate_id: str, label: str) -> dict:
    """Verify a predicate by ID, falling back to an exact label lookup on 404.

    The public ORKG predicate collection supports exact-label lookup. This
    fallback handles deployments where the predicate is discoverable in the
    collection but its individual /api/predicates/{id} route returns 404.
    It never creates a predicate or silently adopts a different identifier.
    """
    predicate_url = f"{ORKG_BASE}/api/predicates/{predicate_id}"
    status, _, body = common.request_bytes(
        predicate_url,
        headers=common.api_headers(token),
    )
    if status == 200:
        predicate = common.parse_json(body, "ORKG predicate lookup")
    elif status == 404:
        params = urlencode({
            "q": label,
            "exact": "true",
            "page": 0,
            "size": 100,
        })
        lookup_url = f"{ORKG_BASE}/api/predicates?{params}"
        lookup_status, _, lookup_body = common.request_bytes(
            lookup_url,
            headers=common.api_headers(token),
        )
        if lookup_status != 200:
            fail(
                f"ORKG predicate {predicate_id} lookup returned HTTP 404 and "
                f"exact-label lookup for {label!r} returned HTTP {lookup_status}."
            )
        payload = common.parse_json(
            lookup_body, "ORKG exact-label predicate lookup"
        )
        if isinstance(payload, list):
            candidates = payload
        elif isinstance(payload, dict) and isinstance(payload.get("content"), list):
            candidates = payload["content"]
        else:
            fail("ORKG exact-label predicate lookup returned an unexpected collection.")
        matches = [
            item for item in candidates
            if isinstance(item, dict) and item.get("label") == label
        ]
        if len(matches) != 1:
            fail(
                f"ORKG predicate ID {predicate_id} returned 404 and exact label "
                f"{label!r} resolved to {len(matches)} predicates; no predicate "
                "was created or substituted."
            )
        predicate = matches[0]
        if predicate.get("id") != predicate_id:
            fail(
                f"ORKG predicate label {label!r} resolved to ID "
                f"{predicate.get('id')!r}, expected {predicate_id}; "
                "no predicate was created or substituted."
            )
        print(
            f"PREDICATE_LOOKUP_FALLBACK: {predicate_id} — {label}"
        )
    else:
        fail(f"ORKG predicate {predicate_id} lookup returned HTTP {status}.")

    if predicate.get("id") != predicate_id or predicate.get("label") != label:
        fail(
            f"ORKG predicate {predicate_id} did not match expected label {label!r}."
        )
    return predicate


def publication_venue_label(value: object) -> str | None:
    """Return the venue label in either Paper API write or read representation.

    ORKG accepts published_in as a string on writes but returns it as a
    resource object with id and label on Paper reads.
    """
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        label = value.get("label")
        if isinstance(label, str):
            return label
    return None


def publication_info_value_matches(key: str, actual: object, expected: object) -> bool:
    if key == "published_in":
        return publication_venue_label(actual) == expected
    return actual == expected


def paper_doi_values(identifiers: object) -> list[str]:
    if identifiers is None:
        return []
    if not isinstance(identifiers, dict):
        fail("ORKG Paper identifiers metadata is not an object.")
    dois = identifiers.get("doi") or []
    if isinstance(dois, str):
        dois = [dois]
    if not isinstance(dois, list) or any(
        not isinstance(value, str) or not value for value in dois
    ):
        fail("ORKG Paper DOI identifiers are not a list of non-empty strings.")
    return list(dois)


def merge_required_doi_identifiers(
    identifiers: object,
) -> tuple[dict, bool]:
    """Add the pinned DOI set without deleting other identifiers or existing DOI values."""
    if identifiers is None:
        updated = {}
    elif isinstance(identifiers, dict):
        updated = dict(identifiers)
    else:
        fail("ORKG Paper identifiers metadata is not an object.")
    current_dois = paper_doi_values(updated)
    # Put the all-versions Concept DOI first (canonical link), then retain
    # the exact v0.1.0 Version DOI and known secondary distribution identifiers.
    # Any additional DOI values already present are preserved after this set.
    merged_dois = list(PAPER_DOIS)
    merged_dois.extend(doi for doi in current_dois if doi not in merged_dois)
    updated["doi"] = merged_dois
    return updated, merged_dois != current_dois


def canonical_known_doi_url(value: object) -> str | None:
    """Normalize recognized DOI resolver variants without accepting arbitrary URLs."""
    if not isinstance(value, str):
        return None
    candidate = value.strip()
    if candidate in PAPER_DOIS:
        return candidate
    from urllib.parse import urlsplit

    parsed = urlsplit(candidate)
    if parsed.scheme.casefold() not in {"http", "https"}:
        return None
    if (parsed.hostname or "").casefold() not in {"doi.org", "dx.doi.org"}:
        return None
    doi = parsed.path.lstrip("/").rstrip("/")
    return doi if doi in PAPER_DOIS else None


def verify_target_paper(
    token: str,
    *,
    require_all_dois: bool = True,
    require_primary_doi: bool = True,
) -> dict:
    paper = common.get_json(
        f"{ORKG_BASE}/api/papers/{PAPER_ID}",
        headers=paper_headers(token),
    )
    if paper.get("id") != PAPER_ID or paper.get("title") != PAPER_TITLE:
        fail("ORKG target Paper identity did not match the pinned DIO-MF record.")
    dois = paper_doi_values(paper.get("identifiers"))
    if not ({PAPER_CONCEPT_DOI, PAPER_VERSION_DOI} & set(dois)):
        fail("ORKG target Paper carries neither the Zenodo Concept DOI nor the v0.1.0 Version DOI.")
    if require_primary_doi and (not dois or dois[0] != PAPER_CONCEPT_DOI):
        fail("ORKG target Paper does not list the Zenodo Concept DOI as its primary DOI.")
    if require_all_dois:
        missing = [doi for doi in PAPER_DOIS if doi not in dois]
        if missing:
            fail(
                "ORKG target Paper is missing expected alternate DOI identifiers: "
                + ", ".join(missing)
            )
    return paper


def repair_native_paper_metadata(token: str) -> dict:
    paper = verify_target_paper(
        token, require_all_dois=False, require_primary_doi=False
    )
    if paper.get("authors") != [AUTHOR_METADATA]:
        common.update_paper_authors(token, PAPER_ID, PAPER_TITLE)
        paper = verify_target_paper(
        token, require_all_dois=False, require_primary_doi=False
    )
    if paper.get("authors") != [AUTHOR_METADATA]:
        fail("ORKG Paper author metadata did not verify against the canonical ORCID identity.")

    fields = paper.get("research_fields") or []
    field_ids = [
        item.get("id") for item in fields
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    ]
    if RESEARCH_FIELD_ID not in field_ids:
        field_ids.append(RESEARCH_FIELD_ID)

    current_info = paper.get("publication_info") or {}
    for key in ("published_month", "published_year"):
        if current_info.get(key) not in (None, PUBLICATION_INFO[key]):
            fail(f"ORKG publication metadata has a conflicting {key!r} value.")
    current_url = current_info.get("url")
    current_url_doi = canonical_known_doi_url(current_url)
    if (
        current_url not in (None, PUBLICATION_INFO["url"])
        and current_url not in ALLOWED_PRIOR_PRIMARY_URLS
        and current_url_doi is None
    ):
        fail(
            "ORKG publication URL is not a verified DOI, DIO-MF landing page or "
            f"full-text URL ({current_url!r}); refusing to overwrite it."
        )
    current_venue = current_info.get("published_in")
    if current_venue not in (None, "") and publication_venue_label(current_venue) != "Zenodo":
        fail("ORKG publication venue conflicts with the verified Zenodo preprint record.")

    updated_info = dict(current_info)
    updated_info.update(PUBLICATION_INFO)
    updated_identifiers, identifiers_need_update = merge_required_doi_identifiers(
        paper.get("identifiers")
    )
    needs_update = (
        identifiers_need_update
        or field_ids != [
            item.get("id") for item in fields
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ]
        or any(
            not publication_info_value_matches(k, current_info.get(k), v)
            for k, v in PUBLICATION_INFO.items()
        )
    )
    if needs_update:
        payload = {
            "title": None,
            "research_fields": field_ids,
            "identifiers": updated_identifiers if identifiers_need_update else None,
            "publication_info": updated_info,
            "authors": None,
            "organizations": None,
            "observatories": None,
            "sdgs": None,
        }
        status, _, _ = common.request_bytes(
            f"{ORKG_BASE}/api/papers/{PAPER_ID}",
            method="PUT",
            headers=paper_headers(token),
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        )
        if not 200 <= status < 300:
            fail(f"ORKG native Paper metadata update returned HTTP {status}.")
    paper = verify_target_paper(token)
    verified_info = paper.get("publication_info") or {}
    for key, value in PUBLICATION_INFO.items():
        if not publication_info_value_matches(key, verified_info.get(key), value):
            fail(f"ORKG native Paper publication metadata did not verify for {key!r}.")
    verified_field_ids = {
        item.get("id") for item in (paper.get("research_fields") or [])
        if isinstance(item, dict)
    }
    if RESEARCH_FIELD_ID not in verified_field_ids:
        fail("ORKG native Paper research field did not verify.")
    if paper.get("authors") != [AUTHOR_METADATA]:
        fail("ORKG native Paper author metadata did not verify.")
    return paper


def verify_contribution_and_method(token: str, paper: dict) -> str:
    contributions = paper.get("contributions") or []
    if len(contributions) != 1 or not contributions[0].get("id"):
        fail("ORKG DIO-MF Paper must have exactly one contribution.")
    contribution_id = contributions[0]["id"]
    contribution = common.get_json(
        f"{ORKG_BASE}/api/contributions/{contribution_id}",
        headers={
            "Accept": CONTRIBUTION_MEDIA,
            "Authorization": f"Bearer {token}",
        },
    )
    if (
        contribution.get("id") != contribution_id
        or contribution.get("label") != CONTRIBUTION_LABEL
    ):
        fail("ORKG DIO-MF Contribution did not match its approved identity.")
    introduced = (
        (contribution.get("properties") or {}).get(INTRODUCES_PREDICATE_ID) or []
    )
    if introduced != [METHOD_ID]:
        fail("ORKG Contribution does not uniquely introduce the versioned DIO-MF method.")
    method = common.verify_entity(
        token, "resources", METHOD_ID, METHOD_LABEL
    )
    if method.get("uri") != METHOD_URI:
        fail("ORKG DIO-MF Methodology resource has a conflicting canonical URI.")
    return contribution_id


def verify_related_resource(token: str, spec: dict) -> dict:
    """Verify a related node, using the native Paper API when resource lookup is absent.

    ORKG Paper v2 records are resources in the graph, but some deployments or
    migrated records may not be returned by /api/resources/{id}. The native
    /api/papers/{id} endpoint is the fallback for Paper-class records only.
    Identity remains pinned to the exact ID and title; no label-only adoption
    or replacement is permitted.
    """
    resource_url = f"{ORKG_BASE}/api/resources/{spec['id']}"
    status, _, body = common.request_bytes(
        resource_url,
        headers=common.api_headers(token),
    )
    if status == 200:
        resource = common.parse_json(body, "ORKG related resource lookup")
    elif status == 404 and spec["classes"] == ["Paper"]:
        paper_status, _, paper_body = common.request_bytes(
            f"{ORKG_BASE}/api/papers/{spec['id']}",
            headers=paper_headers(token),
        )
        if paper_status != 200:
            fail(
                f"ORKG Paper {spec['id']} was absent from /api/resources and "
                f"native Paper lookup returned HTTP {paper_status}."
            )
        resource = common.parse_json(paper_body, "ORKG native Paper lookup")
    elif status == 404 and spec["classes"] == ["Dataset"]:
        # Dataset is a normal ORKG Resource class, not a Paper-like content type.
        # If the ID route misses, search by exact label to distinguish an
        # inaccessible/deleted record from a stale pinned ID. This is read-only:
        # only the original ID is accepted, and no replacement is adopted.
        matches = common.find_resources_by_exact_label(token, spec["label"])
        if len(matches) != 1:
            fail(
                f"ORKG Dataset {spec['id']} was absent from /api/resources and "
                f"exact-label lookup returned {len(matches)} matches."
            )
        resource = matches[0]
        if resource.get("id") != spec["id"]:
            fail(
                f"ORKG Dataset label {spec['label']!r} resolved to ID "
                f"{resource.get('id')!r}, expected {spec['id']}; "
                "no replacement was adopted and no graph writes were made."
            )
    else:
        fail(
            f"ORKG related resource {spec['id']} lookup returned HTTP {status}."
        )

    if (
        resource.get("id") != spec["id"]
        or resource.get("label", resource.get("title")) != spec["label"]
    ):
        fail(
            f"Pinned related resource {spec['id']} did not match its exact ID and title."
        )
    if spec["classes"] == ["Paper"]:
        returned_classes = resource.get("classes")
        if returned_classes is not None and returned_classes != spec["classes"]:
            fail(f"ORKG Paper {spec['id']} has an unexpected class set.")
        if resource.get("uri") not in (None, spec["uri"]):
            fail(f"ORKG Paper {spec['id']} has an unexpected canonical URI.")
    elif (
        resource.get("classes") != spec["classes"]
        or resource.get("uri") != spec["uri"]
    ):
        fail(
            f"Pinned related resource {spec['id']} changed class or canonical URI."
        )
    return resource


def verify_related_resources(token: str) -> None:
    for spec in RELATED_RESOURCES:
        verify_related_resource(token, spec)
    common.verify_entity(
        token, "resources", AUTHOR_ID, AUTHOR_LABEL, expected_class="Author"
    )
    common.verify_entity(
        token, "resources", RESEARCH_FIELD_ID, RESEARCH_FIELD_LABEL,
        expected_class="ResearchField",
    )


def ensure_literal_statement(
    token: str,
    subject_id: str,
    predicate_id: str,
    label: str,
    datatype: str,
) -> tuple[str, bool]:
    literal_id, literal_created = common.ensure_literal(
        token, label, datatype
    )
    statement_id, statement_created = common.ensure_statement(
        token, subject_id, predicate_id, literal_id
    )
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, literal_id
    )
    return statement_id, bool(literal_created or statement_created)


def ensure_resource_statement(
    token: str,
    subject_id: str,
    predicate_id: str,
    object_id: str,
) -> tuple[str, bool]:
    statement_id, created = common.ensure_statement(
        token, subject_id, predicate_id, object_id
    )
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, object_id
    )
    return statement_id, created


def metadata_literal_specs() -> tuple[tuple[str, str, str], ...]:
    doi_specs = tuple(
        (DOI_PREDICATE_ID, doi, "xsd:string")
        for doi in PAPER_DOIS
    )
    doi_url_specs = tuple(
        (URL_PREDICATE_ID, url, "xsd:anyURI")
        for url in PAPER_DOI_URLS
    )
    return (
        *doi_specs,
        *doi_url_specs,
        (URL_PREDICATE_ID, "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/", "xsd:anyURI"),
        (URL_PREDICATE_ID, "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/", "xsd:anyURI"),
        (PUBLICATION_DATE_PREDICATE_ID, PUBLICATION_DATE, "xsd:date"),
        (DESCRIPTION_PREDICATE_ID, ABSTRACT, "xsd:string"),
    )


def related_edges() -> list[tuple[str, str, str]]:
    return sorted(
        (PAPER_ID, RELATED_TO_PREDICATE_ID, item["id"])
        for item in RELATED_RESOURCES
    )


def citation_edges(reference_ids: list[str]) -> list[tuple[str, str, str]]:
    return sorted(
        (PAPER_ID, CITES_PREDICATE_ID, reference_id)
        for reference_id in reference_ids
    )


def main() -> int:
    try:
        print("ORKG DIO-MF Paper repair — PRODUCTION")
        token = common.obtain_token()
        user = common.get_json(
            f"{ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            fail("Authenticated ORKG profile could not be verified.")

        for predicate_id, label in PREDICATES:
            verify_predicate(token, predicate_id, label)
        common.verify_entity(
            token, "classes", "Paper", "Paper"
        )
        common.verify_entity(
            token,
            "resources",
            REFERENCE_RESEARCH_FIELD_ID,
            REFERENCE_RESEARCH_FIELD_LABEL,
            expected_class="ResearchField",
        )
        verify_related_resources(token)

        paper = repair_native_paper_metadata(token)
        contribution_id = verify_contribution_and_method(token, paper)
        print("TARGET_PAPER_AND_NATIVE_METADATA: VERIFIED")
        print(f"AUTHOR_RESOURCE_ID: {AUTHOR_ID}")
        print(f"CONTRIBUTION_ID: {contribution_id}")
        print(f"METHOD_RESOURCE_ID: {METHOD_ID}")

        reference_ids: list[str] = []
        created_references = 0
        for spec in REFERENCE_PAPERS:
            reference_id, created = resolve_reference_paper(token, spec)
            reference_ids.append(reference_id)
            created_references += int(created)
            print(
                f"REFERENCE_RESOLVED: {reference_id} — {spec['title']} "
                f"({'created' if created else 'reused'})"
            )

        reference_model = common.verify_entity(
            token,
            "resources",
            REFERENCE_MODEL_ID,
            REFERENCE_MODEL_LABEL,
        )
        if (
            reference_model.get("uri") != f"https://doi.org/{REFERENCE_MODEL_DOI}"
            or REFERENCE_MODEL_ID in reference_ids
        ):
            fail("Pinned Reference Model release identity is inconsistent.")
        reference_ids.append(REFERENCE_MODEL_ID)

        statements_created = 0
        statements_reused = 0

        # Bibliographic metadata represented as graph statements in addition to
        # the native Paper v2 fields.
        literal_created_count = 0
        for predicate_id, label, datatype in metadata_literal_specs():
            _, created = ensure_literal_statement(
                token, PAPER_ID, predicate_id, label, datatype
            )
            literal_created_count += int(created)

        resource_edges = [
            (PAPER_ID, AUTHOR_PREDICATE_ID, AUTHOR_ID),
            (PAPER_ID, RESEARCH_FIELD_PREDICATE_ID, RESEARCH_FIELD_ID),
            (PAPER_ID, BASED_ON_PREDICATE_ID, REFERENCE_MODEL_ID),
            *related_edges(),
            *citation_edges(reference_ids),
        ]
        for subject_id, predicate_id, object_id in resource_edges:
            _, created = ensure_resource_statement(
                token, subject_id, predicate_id, object_id
            )
            statements_created += int(created)
            statements_reused += int(not created)

        # Verify the full expected graph by exact subject/predicate/object
        # identity after all writes; a repeated run must reuse every edge.
        for predicate_id, label, datatype in metadata_literal_specs():
            literal_matches = common.find_literals_by_exact_label(
                token, label, datatype
            )
            if len(literal_matches) != 1:
                fail(f"Expected one canonical literal for {label!r}.")
            object_id = literal_matches[0]["id"]
            rows = common.get_statements(
                token, subject_id=PAPER_ID, predicate_id=predicate_id
            )
            exact = [
                row for row in rows
                if (row.get("object") or {}).get("id") == object_id
            ]
            if len(exact) != 1:
                fail(
                    f"Final literal relationship did not verify uniquely: "
                    f"{PAPER_ID} {predicate_id} {object_id}."
                )

        for subject_id, predicate_id, object_id in resource_edges:
            rows = common.get_statements(
                token, subject_id=subject_id, predicate_id=predicate_id
            )
            exact = [
                row for row in rows
                if (row.get("object") or {}).get("id") == object_id
            ]
            if len(exact) != 1:
                fail(
                    f"Final ORKG relationship did not verify uniquely: "
                    f"{subject_id} {predicate_id} {object_id}."
                )

        final_paper = verify_target_paper(token)
        if final_paper.get("authors") != [AUTHOR_METADATA]:
            fail("Final native Paper author metadata failed read-back.")
        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "paper_id": PAPER_ID,
            "paper_url": f"{ORKG_BASE}/paper/{PAPER_ID}",
            "title": PAPER_TITLE,
            "primary_doi": PAPER_DOI,
            "dois": list(PAPER_DOIS),
            "author_resource_id": AUTHOR_ID,
            "research_field_ids": [RESEARCH_FIELD_ID],
            "publication_info": PUBLICATION_INFO,
            "contribution_id": contribution_id,
            "methodology_resource_id": METHOD_ID,
            "bibliographic_reference_count": len(reference_ids),
            "new_reference_papers_created": created_references,
            "related_to_edges_verified": len(RELATED_RESOURCES),
            "cites_edges_verified": len(reference_ids),
            "resource_statements_created": statements_created,
            "resource_statements_reused": statements_reused,
            "literal_relationships_created_or_reused": literal_created_count,
            "verification": "VERIFIED",
        }, ensure_ascii=False, indent=2))
        return 0
    except common.SafeFailure as exc:
        print(f"ERROR: {exc}")
        print(
            "SAFE_RETRY: this repair is idempotent. Inspect the target Paper and "
            "reference DOIs before retrying if an HTTP write outcome was ambiguous."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
