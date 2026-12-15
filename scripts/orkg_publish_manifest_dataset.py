#!/usr/bin/env python3
"""Publish the canonical DIO/ODI Manifest as an ORKG Dataset resource.

The publisher creates one Dataset resource and explicit RDF statements.
It is idempotent, reuses the existing ORKG Author and Paper resources, and
never retries a write automatically.
"""
from __future__ import annotations

import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

ORKG_BASE = "https://orkg.org"
TOKEN_URL = "https://accounts.orkg.org/realms/orkg/protocol/openid-connect/token"
ZENODO_RECORD_URL = "https://zenodo.org/api/records/21610934"

MANIFEST_TITLE = (
    "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital "
    "Identity (ODI): Canonical Multilingual Edition"
)
MANIFEST_DOI = "10.5281/zenodo.21610934"
MANIFEST_URL = f"https://doi.org/{MANIFEST_DOI}"
MANIFEST_PUBLICATION_DATE = "2026-07-27"

DATASET_CLASS_ID = "Dataset"
AUTHOR_RESOURCE_ID = "R2000438"
AUTHOR_LABEL = "Daniel Beránek"

PAPER_MEDIA_TYPE = "application/vnd.orkg.paper.v2+json"
PAPER_AUTHOR_METADATA = [
    {
        "id": AUTHOR_RESOURCE_ID,
        "name": AUTHOR_LABEL,
        "identifiers": {
            "google_scholar": ["rCv4X9UAAAAJ"],
            "linked_in": ["danielberanek"],
            "research_gate": ["Daniel-Beranek"],
            "orcid": ["0009-0004-0050-0264"],
        },
        "homepage": "https://danielberanek.cz/",
    }
]
PAPER_ID = "R2000437"
PAPER_TITLE = (
    "Digital Identity Optimization (DIO): A Conceptual Framework for "
    "Entity-Based Visibility in the Age of AI-Mediated Search"
)
RESEARCH_FIELD_ID = "R278"
RESEARCH_FIELD_LABEL = "Information Science"
SEMANTIC_WEB_FIELD_ID = "R141823"
SEMANTIC_WEB_FIELD_LABEL = "Semantic Web"
RESEARCH_FIELDS = [
    {"id": RESEARCH_FIELD_ID, "label": RESEARCH_FIELD_LABEL},
    {"id": SEMANTIC_WEB_FIELD_ID, "label": SEMANTIC_WEB_FIELD_LABEL},
]
PERSON_CLASS_ID = "C11003"  # FOAF Person
INFLUENCED_BY_PREDICATE_ID = "P174296"

DOI_PREDICATE_ID = "P26"
URL_PREDICATE_ID = "url"
AUTHOR_PREDICATE_ID = "wikidata:P50"
PUBLICATION_DATE_PREDICATE_ID = "wikidata:P577"
RESEARCH_FIELD_PREDICATE_ID = "P30"
BASED_ON_PREDICATE_ID = "wikidata:P144"
CONCEPT_CLASS_ID = "C139003"  # ORKG concept
DISTRIBUTION_CLASS_ID = "C124009"
DISTRIBUTION_PREDICATE_ID = "P188081"
DESCRIPTION_PREDICATE_ID = "description"

# Named people explicitly acknowledged in the Manifest's Intellectual Legacy.
# The section is preserved as provenance; these are influences, not bibliography
# entries or claims that the Manifest cites specific works by these people.
INFLUENCES = [
    {"label": "Ernesto Laclau", "section": "Discursive and Post-Structuralist Frameworks", "uri": "http://www.wikidata.org/entity/Q454802"},
    {"label": "Chantal Mouffe", "section": "Discursive and Post-Structuralist Frameworks", "uri": "http://www.wikidata.org/entity/Q236173"},
    {"label": "Antonio Gramsci", "section": "Discursive and Post-Structuralist Frameworks", "uri": "http://www.wikidata.org/entity/Q83003"},
    {"label": "Louis Althusser", "section": "Discursive and Post-Structuralist Frameworks", "uri": "http://www.wikidata.org/entity/Q184169"},
    {"label": "Stuart Hall", "section": "Discursive and Post-Structuralist Frameworks", "uri": "http://www.wikidata.org/entity/Q450741"},
    {"label": "Michel Foucault", "section": "Discursive and Post-Structuralist Frameworks", "uri": "http://www.wikidata.org/entity/Q44272"},
    {"label": "Jacques Derrida", "section": "Discursive and Post-Structuralist Frameworks", "uri": "http://www.wikidata.org/entity/Q130631"},
    {"label": "Jean Baudrillard", "section": "Discursive and Post-Structuralist Frameworks", "uri": "http://www.wikidata.org/entity/Q182847"},
    {"label": "Ferdinand de Saussure", "section": "Semiotics and Sign Theory", "uri": "http://www.wikidata.org/entity/Q13230"},
    {"label": "Roland Barthes", "section": "Semiotics and Sign Theory", "uri": "http://www.wikidata.org/entity/Q179109"},
    {"label": "Claude Shannon", "section": "Cybernetic Communication Theory and Media", "uri": "http://www.wikidata.org/entity/Q92760"},
    {"label": "Warren Weaver", "section": "Cybernetic Communication Theory and Media", "uri": "http://www.wikidata.org/entity/Q510591"},
    {"label": "Marshall McLuhan", "section": "Cybernetic Communication Theory and Media", "uri": "http://www.wikidata.org/entity/Q193871"},
    {"label": "Jaromír Volek", "section": "Cybernetic Communication Theory and Media", "uri": "http://www.wikidata.org/entity/Q95139881"},
    {"label": "Tim Berners-Lee", "section": "Web Technologies, the Semantic Web, and LLMs", "uri": "http://www.wikidata.org/entity/Q80"},
    {"label": "James Hendler", "section": "Web Technologies, the Semantic Web, and LLMs", "uri": "http://www.wikidata.org/entity/Q6135847"},
    {"label": "Ora Lassila", "section": "Web Technologies, the Semantic Web, and LLMs", "uri": "http://www.wikidata.org/entity/Q7099202"},
]

DISTRIBUTIONS = [
    {
        "label": "Manifest DIO/ODI — Hugging Face distribution layer",
        "url": "https://huggingface.co/datasets/danielberanek/manifest-digital-identity-optimization",
        "description": (
            "Machine-learning distribution layer with dataset card, metadata, "
            "Dataset Viewer, and programmatic access. Distribution version 1.0.3."
        ),
    },
    {
        "label": "Manifest DIO/ODI — Kaggle interactive data layer",
        "url": "https://kaggle.com/datasets/seocopydanielberanek/digital-identity-optimization-dio-manifest",
        "description": (
            "Interactive data layer for browsing, searching, and basic structural "
            "comparison of 16 language versions and one hub document."
        ),
    },
    {
        "label": "Manifest DIO/ODI — ResearchGate scholarly distribution layer",
        "url": "https://www.researchgate.net/publication/410907212_Manifest_of_Digital_Identity_Optimization_DIO_and_Ontology_of_Digital_Identity_ODI_Canonical_Multilingual_Edition",
        "description": (
            "Secondary scholarly distribution layer for the academic community."
        ),
    },
]


class SafeFailure(RuntimeError):
    """Expected failure with no credentials or access tokens in its message."""


def request_bytes(
    url: str,
    *,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
) -> tuple[int, object, bytes]:
    request = Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urlopen(request, timeout=45) as response:
            return response.status, response.headers, response.read()
    except HTTPError as error:
        return error.code, error.headers, error.read()
    except (URLError, TimeoutError, OSError):
        raise SafeFailure(f"Network request failed for {url.split('?')[0]}.") from None


def parse_json(body: bytes, context: str):
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise SafeFailure(f"{context} returned invalid JSON.") from None


def get_json(url: str, *, headers: dict[str, str] | None = None) -> dict:
    status, _, body = request_bytes(url, headers=headers)
    if status != 200:
        raise SafeFailure(f"GET failed with HTTP {status} for {url.split('?')[0]}.")
    payload = parse_json(body, "Remote API")
    if not isinstance(payload, dict):
        raise SafeFailure("Remote API returned an unexpected JSON structure.")
    return payload



def oauth_error_context(
    body: bytes,
    headers: object,
    *,
    username: str = "",
    password: str = "",
) -> str:
    """Return only safe OAuth error fields; never emit response bodies or secrets."""
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        content_type = (
            headers.get("Content-Type", "unknown")
            if hasattr(headers, "get") else "unknown"
        )
        return (
            "OAuth response was not JSON "
            f"(content_type={str(content_type)[:80]!r}, body_bytes={len(body)}; "
            "response body omitted)."
        )
    if not isinstance(payload, dict):
        return "OAuth response had an unexpected JSON structure (response body omitted)."

    def redact(value: object) -> str | None:
        if not isinstance(value, str):
            return None
        result = value
        for secret in (username, password):
            if secret:
                result = result.replace(secret, "[redacted]")
        result = re.sub(
            r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b",
            "[redacted-email]",
            result,
        )
        result = re.sub(
            r"(?i)(bearer\s+)[a-z0-9._~+/-]+=*",
            r"\1[redacted-token]",
            result,
        )
        result = re.sub(
            r"\beyJ[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\b",
            "[redacted-token]",
            result,
        )
        return re.sub(r"[\r\n\t]+", " ", result)[:240]

    error = redact(payload.get("error"))
    description = redact(payload.get("error_description"))
    fields = []
    if error:
        fields.append(f"error_hex={error.encode('utf-8').hex()}")
    if description:
        fields.append(f"error_description_hex={description.encode('utf-8').hex()}")
    if not fields:
        return "OAuth response contained no standard error fields (response body omitted)."
    return "OAuth diagnostic (UTF-8 hex, credentials redacted): " + "; ".join(fields) + "."


def obtain_token() -> str:
    username = os.environ.get("ORKG_EMAIL", "").strip()
    password = os.environ.get("ORKG_PASSWORD", "")
    if not username or not password:
        raise SafeFailure("ORKG_EMAIL or ORKG_PASSWORD repository secret is missing.")

    payload = urlencode({
        "grant_type": "password",
        "username": username,
        "password": password,
        "client_id": "orkg-client",
    }).encode("utf-8")
    status, response_headers, body = request_bytes(
        TOKEN_URL,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data=payload,
    )
    if status != 200:
        diagnostic = oauth_error_context(
            body,
            response_headers,
            username=username,
            password=password,
        )
        raise SafeFailure(
            f"ORKG identity provider rejected authentication (HTTP {status}). "
            f"{diagnostic}"
        )
    token_response = parse_json(body, "ORKG identity provider")
    if not isinstance(token_response, dict):
        raise SafeFailure("ORKG identity provider returned an unexpected response.")
    token = token_response.get("access_token")
    if not isinstance(token, str) or not token:
        raise SafeFailure("ORKG identity provider did not return an access token.")
    return token


def api_headers(token: str) -> dict[str, str]:
    return {
        "Accept": "application/json",
        "Content-Type": "application/json;charset=UTF-8",
        "Authorization": f"Bearer {token}",
    }


def inspect_paper_author_metadata(
    token: str,
    paper_id: str,
    expected_title: str,
) -> tuple[dict, bool]:
    """Read a Paper and accept only an empty or already-canonical author list."""
    paper = get_json(
        f"{ORKG_BASE}/api/papers/{paper_id}",
        headers={
            "Accept": PAPER_MEDIA_TYPE,
            "Authorization": f"Bearer {token}",
        },
    )
    if (
        paper.get("id") != paper_id
        or paper.get("title") != expected_title
        or paper.get("_class") != "paper"
    ):
        raise SafeFailure(
            f"ORKG Paper {paper_id} did not match its approved ID, title or type."
        )
    if paper.get("modifiable") is False:
        raise SafeFailure(f"ORKG Paper {paper_id} is not modifiable.")
    authors = paper.get("authors")
    if authors is None:
        authors = []
    if not isinstance(authors, list):
        raise SafeFailure(f"ORKG Paper {paper_id} returned an invalid author collection.")
    if authors not in ([], PAPER_AUTHOR_METADATA):
        raise SafeFailure(
            f"ORKG Paper {paper_id} already has a different author list; "
            "manual reconciliation is required."
        )
    return paper, authors == PAPER_AUTHOR_METADATA


def update_paper_authors(
    token: str,
    paper_id: str,
    expected_title: str,
) -> dict:
    """Set only the native Paper authors field and verify it through the Paper API.

    Uses the official ORKG Paper v2 update contract:
    PUT /api/papers/{id}, with unrelated metadata fields left null so the
    existing DOI, title, research fields and publication info remain untouched.
    """
    _, already_correct = inspect_paper_author_metadata(
        token, paper_id, expected_title
    )
    if already_correct:
        return {"paper_id": paper_id, "updated": False, "author_id": AUTHOR_RESOURCE_ID}

    payload = {
        "title": None,
        "research_fields": None,
        "identifiers": None,
        "publication_info": None,
        "authors": PAPER_AUTHOR_METADATA,
        "organizations": None,
        "observatories": None,
        "sdgs": None,
    }
    status, _, _ = request_bytes(
        f"{ORKG_BASE}/api/papers/{paper_id}",
        method="PUT",
        headers={
            "Accept": PAPER_MEDIA_TYPE,
            "Content-Type": f"{PAPER_MEDIA_TYPE};charset=UTF-8",
            "Authorization": f"Bearer {token}",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
    )
    if not 200 <= status < 300:
        raise SafeFailure(
            f"ORKG native Paper author update failed with HTTP {status} for {paper_id}."
        )

    _, verified = inspect_paper_author_metadata(token, paper_id, expected_title)
    if not verified:
        raise SafeFailure(
            f"ORKG Paper {paper_id} author metadata did not verify after update."
        )
    return {"paper_id": paper_id, "updated": True, "author_id": AUTHOR_RESOURCE_ID}


def normalize_person_name(value: str) -> tuple[str, ...]:
    """Normalize a personal name while ignoring order and punctuation."""
    import unicodedata

    normalized = unicodedata.normalize("NFKD", value).casefold()
    tokens = []
    current = []
    for character in normalized:
        if unicodedata.category(character).startswith("M"):
            continue
        if character.isalnum():
            current.append(character)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tuple(sorted(tokens))


def creator_matches_author(creator: dict) -> bool:
    """Match the expected author by exact normalized name or ORCID."""
    expected_orcid = "0009-0004-0050-0264"
    creator_orcid = (creator.get("orcid") or "").rstrip("/").rsplit("/", 1)[-1]
    if creator_orcid == expected_orcid:
        return True

    creator_name = creator.get("name") or ""
    return (
        isinstance(creator_name, str)
        and normalize_person_name(creator_name)
        == normalize_person_name(AUTHOR_LABEL)
    )


def verify_zenodo_metadata() -> dict:
    record = get_json(ZENODO_RECORD_URL, headers={"Accept": "application/json"})
    metadata = record.get("metadata") or {}
    title = metadata.get("title")
    doi = record.get("doi") or metadata.get("doi")
    publication_date = metadata.get("publication_date")
    resource_type = metadata.get("resource_type") or {}
    creators = metadata.get("creators") or []

    if title != MANIFEST_TITLE:
        raise SafeFailure("Zenodo title did not match the approved Manifest record.")
    if doi != MANIFEST_DOI:
        raise SafeFailure("Zenodo record DOI no longer matches the configured Manifest DOI.")
    if publication_date != MANIFEST_PUBLICATION_DATE:
        raise SafeFailure(
            "Zenodo publication date changed; refusing to publish stale metadata."
        )
    if resource_type.get("type") != "dataset":
        raise SafeFailure("Zenodo no longer identifies the Manifest as a Dataset.")
    if not any(
        creator_matches_author(creator)
        for creator in creators
        if isinstance(creator, dict)
    ):
        raise SafeFailure(
            "Expected author was not found in Zenodo creator metadata "
            "(checked exact normalized name and ORCID)."
        )

    return {
        "title": title,
        "doi": doi,
        "publication_date": publication_date,
        "resource_type": resource_type.get("type"),
    }


def verify_entity(
    token: str,
    endpoint: str,
    entity_id: str,
    expected_label: str,
    *,
    expected_class: str | None = None,
) -> dict:
    entity = get_json(
        f"{ORKG_BASE}/api/{endpoint}/{entity_id}",
        headers=api_headers(token),
    )
    if entity.get("id") != entity_id or entity.get("label") != expected_label:
        raise SafeFailure(
            f"ORKG vocabulary item {entity_id} did not match expected label "
            f"{expected_label!r}."
        )
    if expected_class and expected_class not in (entity.get("classes") or []):
        raise SafeFailure(
            f"ORKG resource {entity_id} did not have the expected class {expected_class}."
        )
    return entity


def page_content(result: dict, context: str) -> list[dict]:
    content = result.get("content")
    if not isinstance(content, list):
        raise SafeFailure(f"{context} returned an unexpected collection.")
    if not all(isinstance(item, dict) for item in content):
        raise SafeFailure(f"{context} returned an unexpected collection item.")
    return content


def find_resources_by_exact_label(token: str, label: str) -> list[dict]:
    query = urlencode({
        "q": label,
        "exact": "true",
        "page": 0,
        "size": 100,
    })
    result = get_json(
        f"{ORKG_BASE}/api/resources?{query}",
        headers=api_headers(token),
    )
    return [
        item for item in page_content(result, "ORKG resource lookup")
        if item.get("label") == label
    ]

def find_resources_by_uri(token: str, uri: str) -> list[dict]:
    """Find resources by an exact canonical URI, independent of their labels."""
    query = urlencode({
        "uri": uri,
        "page": 0,
        "size": 100,
    })
    result = get_json(
        f"{ORKG_BASE}/api/resources?{query}",
        headers=api_headers(token),
    )
    return [
        item for item in page_content(result, "ORKG resource URI lookup")
        if item.get("uri") == uri
    ]



def find_literals_by_exact_label(
    token: str,
    label: str,
    datatype: str,
) -> list[dict]:
    params = {
        "q": label,
        "exact": "true",
        "page": 0,
        "size": 100,
    }
    query = urlencode(params)
    lookup_url = f"{ORKG_BASE}/api/literals?{query}"
    status, _, body = request_bytes(
        lookup_url,
        headers=api_headers(token),
    )

    if status == 404:
        # Some ORKG deployments do not expose the paged literal collection
        # route even though literal-by-ID and literal creation are available.
        # The generic Things collection supports the equivalent type filter.
        things_params = {**params, "include": "Literal"}
        things_query = urlencode(things_params)
        lookup_url = f"{ORKG_BASE}/api/things?{things_query}"
        status, _, body = request_bytes(
            lookup_url,
            headers=api_headers(token),
        )

    if status != 200:
        raise SafeFailure(
            f"GET failed with HTTP {status} for {lookup_url.split('?')[0]}."
        )
    result = parse_json(body, "ORKG literal lookup")
    if not isinstance(result, dict):
        raise SafeFailure("ORKG literal lookup returned an unexpected JSON structure.")

    matches = [
        item for item in page_content(result, "ORKG literal lookup")
        if item.get("label") == label
    ]
    if any(item.get("datatype") != datatype for item in matches):
        raise SafeFailure(
            f"An exact ORKG literal already exists with an unexpected datatype: {label!r}."
        )
    return matches


def get_statements(
    token: str,
    subject_id: str | None = None,
    predicate_id: str | None = None,
    object_id: str | None = None,
) -> list[dict]:
    params = {"page": 0, "size": 100}
    if subject_id:
        params["subject_id"] = subject_id
    if predicate_id:
        params["predicate_id"] = predicate_id
    if object_id:
        params["object_id"] = object_id
    query = urlencode(params)
    result = get_json(
        f"{ORKG_BASE}/api/statements?{query}",
        headers=api_headers(token),
    )
    return page_content(result, "ORKG statement lookup")


def extract_id_from_location(location: str, expected_prefix: str) -> str:
    path = location.split("?", 1)[0].rstrip("/")
    entity_id = path.rsplit("/", 1)[-1]
    if not entity_id.startswith(expected_prefix):
        raise SafeFailure("ORKG create response did not contain a valid entity ID.")
    return entity_id


def extract_created_id(
    response_headers,
    body: bytes,
    expected_prefix: str,
    context: str,
) -> str:
    response_id = None
    if body.strip():
        try:
            parsed = json.loads(body.decode("utf-8"))
            if isinstance(parsed, dict):
                response_id = parsed.get("id")
        except (UnicodeDecodeError, json.JSONDecodeError):
            # Some ORKG write responses contain an empty or non-JSON body.
            # A valid Location remains authoritative.
            pass

    location = response_headers.get("Location")
    location_id = (
        extract_id_from_location(urljoin(ORKG_BASE, location), expected_prefix)
        if location
        else None
    )
    if response_id and location_id and response_id != location_id:
        raise SafeFailure(f"{context} returned conflicting entity IDs.")
    entity_id = response_id or location_id
    if not isinstance(entity_id, str) or not entity_id.startswith(expected_prefix):
        raise SafeFailure(
            f"{context} may have created an entity but returned no verifiable ID. "
            "Do not repeat the write before checking ORKG."
        )
    return entity_id


def post_entity(
    token: str,
    endpoint: str,
    payload: dict,
    expected_prefix: str,
    context: str,
) -> str:
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    status, response_headers, body = request_bytes(
        f"{ORKG_BASE}/api/{endpoint}",
        method="POST",
        headers=api_headers(token),
        data=encoded,
    )
    if status not in (200, 201):
        problem = {}
        try:
            candidate = json.loads(body.decode("utf-8"))
            if isinstance(candidate, dict):
                problem = {
                    "type": candidate.get("type"),
                    "title": candidate.get("title"),
                    "pointer": candidate.get("pointer"),
                    "detail": candidate.get("detail"),
                    "instance": candidate.get("instance"),
                }
        except (UnicodeDecodeError, json.JSONDecodeError):
            pass
        raise SafeFailure(
            f"{context} returned HTTP {status}. "
            f"Structured validation detail: {json.dumps(problem, ensure_ascii=False)}. "
            "No automatic retry was attempted."
        )
    return extract_created_id(response_headers, body, expected_prefix, context)


def resource_payload(
    label: str,
    class_id: str,
    uri: str | None = None,
) -> dict:
    payload = {"label": label, "classes": [class_id]}
    if uri:
        payload["uri"] = uri
    return payload


def resolve_uri_resource(
    token: str,
    label: str,
    uri: str,
    *,
    expected_class: str | None = CONCEPT_CLASS_ID,
) -> dict | None:
    """Resolve solely by canonical URI; never adopt a label-only ORKG resource."""
    uri_matches = find_resources_by_uri(token, uri)
    if len(uri_matches) > 1:
        raise SafeFailure(
            f"Multiple ORKG resources carry canonical URI {uri!r}; "
            "manual identity resolution is required."
        )
    if uri_matches:
        item = uri_matches[0]
        if item.get("label") != label:
            raise SafeFailure(
                f"ORKG resource {item.get('id')} has the canonical URI for {label!r} "
                f"but carries the conflicting label {item.get('label')!r}."
            )
        if expected_class and expected_class not in (item.get("classes") or []):
            raise SafeFailure(
                f"ORKG resource {item.get('id')} for {label!r} is not typed as "
                f"the expected class {expected_class}."
            )
        resource_id = item.get("id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise SafeFailure(f"Existing ORKG resource for {label!r} has no valid ID.")
        return item

    # A label is not an identity key in ORKG: unrelated legacy resources may
    # legitimately share it. If the URI is absent, create a separately
    # identified resource rather than reusing or rejecting label-only matches.
    return None


def ensure_uri_resource(
    token: str,
    label: str,
    uri: str,
) -> tuple[str, bool]:
    """Resolve or create an ORKG concept using its canonical URI as identity."""
    item = resolve_uri_resource(token, label, uri)
    if item is not None:
        resource_id = item["id"]
        print(f"EXISTING_URI_RESOURCE: {resource_id} — {label}")
        return resource_id, False

    print(f"CREATE_URI_RESOURCE: {label} — {uri}")
    resource_id = post_entity(
        token,
        "resources",
        resource_payload(label, CONCEPT_CLASS_ID, uri),
        "R",
        f"ORKG URI-identified concept creation for {label!r}",
    )
    entity = get_json(
        f"{ORKG_BASE}/api/resources/{resource_id}",
        headers=api_headers(token),
    )
    if (
        entity.get("id") != resource_id
        or entity.get("label") != label
        or entity.get("uri") != uri
        or CONCEPT_CLASS_ID not in (entity.get("classes") or [])
    ):
        raise SafeFailure(
            f"New URI-identified concept {label!r} failed identity read-back."
        )
    return resource_id, True


def literal_payload(label: str, datatype: str) -> dict:
    return {"label": label, "datatype": datatype}


def statement_payload(subject_id: str, predicate_id: str, object_id: str) -> dict:
    return {
        "subject_id": subject_id,
        "predicate_id": predicate_id,
        "object_id": object_id,
    }


def ensure_resource(
    token: str,
    label: str,
    class_id: str,
    entity_type: str,
    *,
    uri: str | None = None,
) -> tuple[str, bool]:
    matches = find_resources_by_exact_label(token, label)
    if len(matches) > 1:
        raise SafeFailure(
            f"Multiple ORKG resources already use the exact label {label!r}. "
            "Manual identity resolution is required."
        )
    if matches:
        item = matches[0]
        if class_id not in (item.get("classes") or []):
            raise SafeFailure(
                f"An ORKG resource with the exact label {label!r} exists but is not "
                f"classified as {entity_type}."
            )
        if uri and item.get("uri") != uri:
            raise SafeFailure(
                f"An ORKG resource with the exact label {label!r} has a missing or "
                "different URI; manual identity resolution is required."
            )
        resource_id = item.get("id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise SafeFailure(f"Existing {entity_type} resource has no valid ORKG ID.")
        print(f"EXISTING_{entity_type.upper().replace(' ', '_')}: {resource_id}")
        return resource_id, False

    print(f"CREATE_{entity_type.upper().replace(' ', '_')}: {label}")
    resource_id = post_entity(
        token,
        "resources",
        resource_payload(label, class_id, uri),
        "R",
        f"ORKG {entity_type} resource creation",
    )
    return resource_id, True


def preflight_distribution(token: str, distribution: dict) -> None:
    label = distribution["label"]
    url = distribution["url"]
    resource_matches = find_resources_by_exact_label(token, label)
    if len(resource_matches) > 1:
        raise SafeFailure(
            f"Multiple ORKG resources already use distribution label {label!r}."
        )

    resource_id = None
    if resource_matches:
        resource = resource_matches[0]
        if DISTRIBUTION_CLASS_ID not in (resource.get("classes") or []):
            raise SafeFailure(
                f"Existing resource {label!r} is not typed as DCAT Distribution."
            )
        resource_id = resource.get("id")

    url_literals = find_literals_by_exact_label(token, url, "xsd:anyURI")
    if len(url_literals) > 1:
        raise SafeFailure(
            f"Multiple ORKG anyURI literals already exist for distribution URL {url!r}."
        )

    if url_literals:
        url_id = url_literals[0].get("id")
        url_links = get_statements(
            token,
            predicate_id=URL_PREDICATE_ID,
            object_id=url_id,
        )
        linked_subjects = {
            (statement.get("subject") or {}).get("id")
            for statement in url_links
        }
        foreign_subjects = linked_subjects - ({resource_id} if resource_id else set())
        if foreign_subjects:
            raise SafeFailure(
                f"Distribution URL {url!r} is already attached to another ORKG resource. "
                "Manual identity resolution is required."
            )

    if resource_id:
        url_statements = get_statements(
            token,
            subject_id=resource_id,
            predicate_id=URL_PREDICATE_ID,
        )
        if len(url_statements) > 1:
            raise SafeFailure(
                f"Distribution resource {resource_id} has multiple url statements."
            )
        if url_statements:
            obj = url_statements[0].get("object") or {}
            if (
                obj.get("label") != url
                or obj.get("datatype") != "xsd:anyURI"
            ):
                raise SafeFailure(
                    f"Existing distribution resource {resource_id} points to a different URL."
                )

        description_statements = get_statements(
            token,
            subject_id=resource_id,
            predicate_id=DESCRIPTION_PREDICATE_ID,
        )
        if len(description_statements) > 1:
            raise SafeFailure(
                f"Distribution resource {resource_id} has multiple description statements."
            )
        if description_statements:
            obj = description_statements[0].get("object") or {}
            if (
                obj.get("label") != distribution["description"]
                or obj.get("datatype") != "xsd:string"
            ):
                raise SafeFailure(
                    f"Existing distribution resource {resource_id} has a different description."
                )


def preflight_influence(token: str, influence: dict) -> None:
    label = influence["label"]
    uri = influence["uri"]
    matches = find_resources_by_exact_label(token, label)
    if len(matches) > 1:
        raise SafeFailure(
            f"Multiple ORKG resources already use intellectual-influence label {label!r}."
        )
    if matches:
        resource = matches[0]
        if PERSON_CLASS_ID not in (resource.get("classes") or []):
            raise SafeFailure(
                f"Existing ORKG resource {label!r} is not typed as a Person."
            )
        if resource.get("uri") != uri:
            raise SafeFailure(
                f"Existing ORKG Person {label!r} has a missing or different URI; "
                "manual identity resolution is required."
            )
        resource_id = resource.get("id")
        if not isinstance(resource_id, str) or not resource_id.startswith("R"):
            raise SafeFailure(
                f"Existing ORKG Person {label!r} has no valid resource ID."
            )


def preflight_influences(token: str) -> None:
    labels = [item["label"] for item in INFLUENCES]
    uris = [item["uri"] for item in INFLUENCES]
    if len(labels) != len(set(labels)) or len(uris) != len(set(uris)):
        raise SafeFailure("The configured intellectual-influence identities are not unique.")
    for influence in INFLUENCES:
        if not influence.get("label") or not influence.get("section"):
            raise SafeFailure("An intellectual-influence entry is missing its label or section.")
        if not influence.get("uri", "").startswith("http://www.wikidata.org/entity/Q"):
            raise SafeFailure(
                f"Intellectual influence {influence.get('label')!r} has no canonical Wikidata URI."
            )
        preflight_influence(token, influence)


def canonical_literal_match(matches: list[dict]) -> dict | None:
    """Select a stable representative for duplicate, value-identical ORKG literals.

    ORKG literals have no additional identity-bearing metadata. When the exact
    label lookup returns several records, find_literals_by_exact_label has
    already verified that every record has the requested datatype. Reusing
    one deterministic existing ID avoids creating another duplicate without
    deleting or rewriting any existing literal.
    """
    unique: dict[str, dict] = {}
    for item in matches:
        literal_id = item.get("id")
        if (
            not isinstance(literal_id, str)
            or not literal_id.startswith("L")
            or not literal_id[1:].isdigit()
        ):
            raise SafeFailure("Existing ORKG literal has no valid numeric ID.")
        previous = unique.get(literal_id)
        if previous is not None and previous != item:
            raise SafeFailure(
                f"ORKG literal lookup returned conflicting records for {literal_id}."
            )
        unique[literal_id] = item
    if not unique:
        return None
    return min(unique.values(), key=lambda item: (int(item["id"][1:]), item["id"]))


def ensure_literal(
    token: str,
    label: str,
    datatype: str,
) -> tuple[str, bool]:
    matches = find_literals_by_exact_label(token, label, datatype)
    canonical_match = canonical_literal_match(matches)
    if canonical_match is not None:
        literal_id = canonical_match["id"]
        unique_count = len({item.get("id") for item in matches})
        if unique_count > 1:
            print(
                f"REUSE_DUPLICATE_EXACT_LITERAL: {label!r} -> {literal_id} "
                f"({unique_count} exact records; deterministic lowest ID)"
            )
        literal = get_json(
            f"{ORKG_BASE}/api/literals/{literal_id}",
            headers=api_headers(token),
        )
        if literal.get("label") != label or literal.get("datatype") != datatype:
            raise SafeFailure("Existing ORKG literal failed read-back verification.")
        return literal_id, False

    print(f"CREATE_LITERAL: {label}")
    literal_id = post_entity(
        token,
        "literals",
        literal_payload(label, datatype),
        "L",
        "ORKG literal creation",
    )
    literal = get_json(
        f"{ORKG_BASE}/api/literals/{literal_id}",
        headers=api_headers(token),
    )
    if literal.get("label") != label or literal.get("datatype") != datatype:
        raise SafeFailure(f"New ORKG literal {literal_id} failed read-back verification.")
    return literal_id, True


def ensure_statement(
    token: str,
    subject_id: str,
    predicate_id: str,
    object_id: str,
) -> tuple[str, bool]:
    matches = [
        statement for statement in get_statements(
            token, subject_id=subject_id, predicate_id=predicate_id
        )
        if (statement.get("object") or {}).get("id") == object_id
    ]
    if len(matches) > 1:
        raise SafeFailure(
            "The same ORKG statement already exists more than once; "
            "no additional statement was created."
        )
    if matches:
        statement_id = matches[0].get("id")
        if not isinstance(statement_id, str) or not statement_id.startswith("S"):
            raise SafeFailure("Existing ORKG statement has no valid ID.")
        return statement_id, False

    print(
        f"CREATE_STATEMENT: {subject_id} --{predicate_id}--> {object_id}"
    )
    statement_id = post_entity(
        token,
        "statements",
        statement_payload(subject_id, predicate_id, object_id),
        "S",
        "ORKG statement creation",
    )
    return statement_id, True


def verify_statement(
    token: str,
    statement_id: str,
    subject_id: str,
    predicate_id: str,
    object_id: str,
) -> None:
    statement = get_json(
        f"{ORKG_BASE}/api/statements/{statement_id}",
        headers=api_headers(token),
    )
    actual = (
        (statement.get("subject") or {}).get("id"),
        (statement.get("predicate") or {}).get("id"),
        (statement.get("object") or {}).get("id"),
    )
    expected = (subject_id, predicate_id, object_id)
    if statement.get("id") != statement_id or actual != expected:
        raise SafeFailure(
            f"ORKG statement {statement_id} did not verify against the expected triple."
        )


def main() -> int:
    write_started = False
    created_resource_id: str | None = None
    try:
        print("ORKG Manifest Dataset publication — PRODUCTION")
        print("PREFLIGHT: verifying canonical Zenodo record")
        zenodo = verify_zenodo_metadata()
        print(f"ZENODO_DOI: {zenodo['doi']}")
        print(f"ZENODO_PUBLICATION_DATE: {zenodo['publication_date']}")
        print(f"ZENODO_RESOURCE_TYPE: {zenodo['resource_type']}")

        token = obtain_token()
        user = get_json(f"{ORKG_BASE}/api/user", headers=api_headers(token))
        if not user.get("id"):
            raise SafeFailure("Authenticated ORKG profile could not be verified.")

        verify_entity(token, "classes", DATASET_CLASS_ID, "Dataset")
        verify_entity(
            token,
            "classes",
            DISTRIBUTION_CLASS_ID,
            "Distribution",
        )
        verify_entity(token, "classes", PERSON_CLASS_ID, "Person")
        verify_entity(token, "predicates", DISTRIBUTION_PREDICATE_ID, "distribution")
        verify_entity(token, "predicates", DESCRIPTION_PREDICATE_ID, "description")
        verify_entity(token, "predicates", DOI_PREDICATE_ID, "doi")
        verify_entity(token, "predicates", URL_PREDICATE_ID, "url")
        verify_entity(token, "predicates", AUTHOR_PREDICATE_ID, "author")
        verify_entity(
            token,
            "predicates",
            PUBLICATION_DATE_PREDICATE_ID,
            "publication date",
        )
        verify_entity(
            token,
            "predicates",
            RESEARCH_FIELD_PREDICATE_ID,
            "research field",
        )
        verify_entity(token, "predicates", BASED_ON_PREDICATE_ID, "based on")
        verify_entity(
            token,
            "predicates",
            INFLUENCED_BY_PREDICATE_ID,
            "influenced by",
        )
        verify_entity(
            token,
            "resources",
            AUTHOR_RESOURCE_ID,
            AUTHOR_LABEL,
            expected_class="Author",
        )
        for research_field in RESEARCH_FIELDS:
            verify_entity(
                token,
                "resources",
                research_field["id"],
                research_field["label"],
                expected_class="ResearchField",
            )
        # Papers are also ORKG resources. Verify the existing paper through the
        # stable resource endpoint; the dedicated /api/papers/{id} read returned
        # HTTP 406 in production during the 2026-12-09 preflight.
        verify_entity(
            token,
            "resources",
            PAPER_ID,
            PAPER_TITLE,
            expected_class="Paper",
        )

        print("DUPLICATE_CHECK: exact Dataset title and DOI literal")
        resource_matches = find_resources_by_exact_label(token, MANIFEST_TITLE)
        if len(resource_matches) > 1:
            raise SafeFailure(
                "Multiple ORKG resources already use the exact Manifest title. "
                "No write was attempted."
            )
        doi_literals = find_literals_by_exact_label(token, MANIFEST_DOI, "xsd:string")
        if len(doi_literals) > 1:
            raise SafeFailure(
                "Multiple exact Manifest DOI literals already exist. No write was attempted."
            )

        # A DOI literal must not already identify a different DOI-bearing resource.
        if doi_literals:
            linked = get_statements(
                token,
                predicate_id=DOI_PREDICATE_ID,
                object_id=doi_literals[0]["id"],
            )
            expected_resource_ids = {
                item.get("id") for item in resource_matches
            }
            foreign_subjects = {
                (item.get("subject") or {}).get("id")
                for item in linked
                if (item.get("subject") or {}).get("id") not in expected_resource_ids
            }
            if foreign_subjects:
                raise SafeFailure(
                    "The Manifest DOI literal is already linked to a different ORKG "
                    "resource. Manual identity resolution is required."
                )

        # Preflight all distribution and intellectual-influence identities before
        # the first production write; ambiguous person nodes stop the whole run.
        for distribution in DISTRIBUTIONS:
            preflight_distribution(token, distribution)
        preflight_influences(token)

        # Create/reuse the canonical Dataset resource. Later writes are individually
        # idempotent, so an interrupted run can be safely resumed after read-back.
        write_started = True
        dataset_id, dataset_created = ensure_resource(
            token,
            MANIFEST_TITLE,
            DATASET_CLASS_ID,
            "Dataset",
        )
        created_resource_id = dataset_id

        resource = get_json(
            f"{ORKG_BASE}/api/resources/{dataset_id}",
            headers=api_headers(token),
        )
        if (
            resource.get("id") != dataset_id
            or resource.get("label") != MANIFEST_TITLE
            or DATASET_CLASS_ID not in (resource.get("classes") or [])
        ):
            raise SafeFailure(
                f"Manifest Dataset resource {dataset_id} failed read-back verification."
            )

        # Dataset metadata triples: canonical identifier, resolver URL, creator,
        # research field, and publication date.
        literals = [
            (DOI_PREDICATE_ID, MANIFEST_DOI, "xsd:string"),
            (URL_PREDICATE_ID, MANIFEST_URL, "xsd:anyURI"),
            (
                PUBLICATION_DATE_PREDICATE_ID,
                MANIFEST_PUBLICATION_DATE,
                "xsd:date",
            ),
        ]
        statement_results: list[tuple[str, str, str, str]] = []
        for predicate_id, value, datatype in literals:
            literal_id, _ = ensure_literal(token, value, datatype)
            statement_id, _ = ensure_statement(
                token, dataset_id, predicate_id, literal_id
            )
            statement_results.append(
                (statement_id, dataset_id, predicate_id, literal_id)
            )

        field_relationships = [(AUTHOR_PREDICATE_ID, AUTHOR_RESOURCE_ID)] + [
            (RESEARCH_FIELD_PREDICATE_ID, field["id"])
            for field in RESEARCH_FIELDS
        ]
        for predicate_id, object_id in field_relationships:
            statement_id, _ = ensure_statement(
                token, dataset_id, predicate_id, object_id
            )
            statement_results.append(
                (statement_id, dataset_id, predicate_id, object_id)
            )

        influence_results: list[dict] = []
        for influence in INFLUENCES:
            person_id, person_created = ensure_resource(
                token,
                influence["label"],
                PERSON_CLASS_ID,
                "Person",
                uri=influence["uri"],
            )
            person_resource = get_json(
                f"{ORKG_BASE}/api/resources/{person_id}",
                headers=api_headers(token),
            )
            if (
                person_resource.get("id") != person_id
                or person_resource.get("label") != influence["label"]
                or PERSON_CLASS_ID not in (person_resource.get("classes") or [])
                or person_resource.get("uri") != influence["uri"]
            ):
                raise SafeFailure(
                    f"ORKG Person resource {person_id} failed read-back identity verification."
                )
            influence_statement_id, _ = ensure_statement(
                token,
                dataset_id,
                INFLUENCED_BY_PREDICATE_ID,
                person_id,
            )
            statement_results.append(
                (
                    influence_statement_id,
                    dataset_id,
                    INFLUENCED_BY_PREDICATE_ID,
                    person_id,
                )
            )
            influence_results.append({
                "id": person_id,
                "label": influence["label"],
                "section": influence["section"],
                "uri": influence["uri"],
                "created_in_this_run": person_created,
            })

        distribution_results: list[dict] = []
        for distribution in DISTRIBUTIONS:
            distribution_id, distribution_created = ensure_resource(
                token,
                distribution["label"],
                DISTRIBUTION_CLASS_ID,
                "Distribution",
            )
            url_id, _ = ensure_literal(
                token,
                distribution["url"],
                "xsd:anyURI",
            )
            description_id, _ = ensure_literal(
                token,
                distribution["description"],
                "xsd:string",
            )
            url_statement_id, _ = ensure_statement(
                token,
                distribution_id,
                URL_PREDICATE_ID,
                url_id,
            )
            description_statement_id, _ = ensure_statement(
                token,
                distribution_id,
                DESCRIPTION_PREDICATE_ID,
                description_id,
            )
            dataset_distribution_statement_id, _ = ensure_statement(
                token,
                dataset_id,
                DISTRIBUTION_PREDICATE_ID,
                distribution_id,
            )
            statement_results.extend([
                (
                    url_statement_id,
                    distribution_id,
                    URL_PREDICATE_ID,
                    url_id,
                ),
                (
                    description_statement_id,
                    distribution_id,
                    DESCRIPTION_PREDICATE_ID,
                    description_id,
                ),
                (
                    dataset_distribution_statement_id,
                    dataset_id,
                    DISTRIBUTION_PREDICATE_ID,
                    distribution_id,
                ),
            ])

            distribution_resource = get_json(
                f"{ORKG_BASE}/api/resources/{distribution_id}",
                headers=api_headers(token),
            )
            if (
                distribution_resource.get("id") != distribution_id
                or distribution_resource.get("label") != distribution["label"]
                or DISTRIBUTION_CLASS_ID
                not in (distribution_resource.get("classes") or [])
            ):
                raise SafeFailure(
                    f"Distribution resource {distribution_id} failed read-back verification."
                )

            distribution_results.append({
                "id": distribution_id,
                "label": distribution["label"],
                "url": distribution["url"],
                "created_in_this_run": distribution_created,
            })

        # The Zenodo Concept FW record explicitly says "Is derived from" the
        # Manifest, represented in ORKG as Concept FW --based on--> Manifest.
        statement_id, _ = ensure_statement(
            token, PAPER_ID, BASED_ON_PREDICATE_ID, dataset_id
        )
        statement_results.append(
            (statement_id, PAPER_ID, BASED_ON_PREDICATE_ID, dataset_id)
        )

        for sid, subject_id, predicate_id, object_id in statement_results:
            verify_statement(token, sid, subject_id, predicate_id, object_id)

        final_resource = get_json(
            f"{ORKG_BASE}/api/resources/{dataset_id}",
            headers=api_headers(token),
        )
        if (
            final_resource.get("id") != dataset_id
            or final_resource.get("label") != MANIFEST_TITLE
            or DATASET_CLASS_ID not in (final_resource.get("classes") or [])
        ):
            raise SafeFailure("Final Manifest Dataset resource read-back failed.")

        print("PUBLICATION_RESULT: SUCCESS")
        print(json.dumps({
            "dataset_id": dataset_id,
            "dataset_title": final_resource.get("label"),
            "dataset_url": f"{ORKG_BASE}/resource/{dataset_id}",
            "dataset_class": DATASET_CLASS_ID,
            "doi": MANIFEST_DOI,
            "author_resource_id": AUTHOR_RESOURCE_ID,
            "research_fields": [field["label"] for field in RESEARCH_FIELDS],
            "publication_date": MANIFEST_PUBLICATION_DATE,
            "statement_count_verified": len(statement_results),
            "influence_count": len(influence_results),
            "influences": influence_results,
            "distribution_count": len(distribution_results),
            "distributions": distribution_results,
            "graph_edges": [
                {
                    "subject_id": dataset_id,
                    "predicate_id": DISTRIBUTION_PREDICATE_ID,
                    "predicate_label": "distribution",
                    "object_id": item["id"],
                }
                for item in distribution_results
            ] + [
                {
                    "subject_id": dataset_id,
                    "predicate_id": INFLUENCED_BY_PREDICATE_ID,
                    "predicate_label": "influenced by",
                    "object_id": item["id"],
                    "section": item["section"],
                }
                for item in influence_results
            ] + [
                {
                    "subject_id": PAPER_ID,
                    "predicate_id": BASED_ON_PREDICATE_ID,
                    "predicate_label": "based on",
                    "object_id": dataset_id,
                }
            ],
            "resource_created_in_this_run": dataset_created,
            "verification": "VERIFIED",
        }, ensure_ascii=False, indent=2))
        print("TOKEN_HANDLING: Access token remained in memory and was not logged or persisted.")
        return 0

    except SafeFailure as error:
        print(f"PUBLICATION_RESULT: FAILED — {error}", file=sys.stderr)
        if write_started:
            print(
                "IMPORTANT: At least one production write may have been attempted. "
                f"Dataset ID if recovered: {created_resource_id or 'unknown'}. "
                "The publisher never retries writes automatically. Check ORKG by exact "
                "Manifest title and DOI before any manual retry.",
                file=sys.stderr,
            )
        return 1
    except Exception as error:
        print(
            f"PUBLICATION_RESULT: FAILED — unexpected {type(error).__name__}; "
            "no sensitive details were logged.",
            file=sys.stderr,
        )
        if write_started:
            print(
                "IMPORTANT: At least one production write may have been attempted. "
                f"Dataset ID if recovered: {created_resource_id or 'unknown'}. "
                "Check ORKG by exact Manifest title and DOI before any manual retry.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
