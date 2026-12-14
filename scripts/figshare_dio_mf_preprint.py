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
CONFIG_DIR = Path(__file__).resolve().parents[1] / "config" / "figshare"
ACCOUNT_PROFILE_PATH = CONFIG_DIR / "account-profile.json"
PROJECT_PROFILE_DIR = CONFIG_DIR / "project-profiles"
ACCOUNT_PROFILE = json.loads(ACCOUNT_PROFILE_PATH.read_text(encoding="utf-8"))
AUTHOR_ID = int(ACCOUNT_PROFILE["account"]["author_id"])
AUTHOR_NAME = str(ACCOUNT_PROFILE["account"]["author_name"])
ORCID = str(ACCOUNT_PROFILE["account"]["orcid"])
DEFAULT_ITEM_TYPE_URL_NAME = str(ACCOUNT_PROFILE["defaults"]["item_type_url_name"])
PUBLISH_API_VERSION = str(ACCOUNT_PROFILE["defaults"]["publishing_api_version"])
PUBLISH_METADATA_MODE = str(ACCOUNT_PROFILE["defaults"]["metadata_mode"])
# Account catalog endpoints (authors and licenses) remain V2; preprint item creation and files use V3.
CC_BY_URL = str(ACCOUNT_PROFILE["defaults"]["license_url"])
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


def project_profile(profile_id: str) -> dict[str, Any]:
    if not profile_id or not profile_id.replace("-", "").replace("_", "").isalnum():
        raise ValueError("Invalid Figshare project profile identifier.")
    path = PROJECT_PROFILE_DIR / f"{profile_id}.json"
    with path.open("r", encoding="utf-8") as handle:
        profile = json.load(handle)
    if not isinstance(profile, dict) or profile.get("schema_version") != "1.0.0" or profile.get("id") != profile_id:
        raise ValueError(f"Invalid Figshare project profile: {profile_id}.")
    categories = profile.get("categories")
    if not isinstance(categories, list) or not categories:
        raise ValueError(f"Figshare project profile {profile_id} has no categories.")
    source_ids = [str(item.get("source_id", "")).strip() for item in categories]
    if any(not value for value in source_ids) or len(source_ids) != len(set(source_ids)):
        raise ValueError(f"Figshare project profile {profile_id} has missing or duplicate source IDs.")
    return profile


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
            "This item does not grant a software reuse license. "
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


def safe_error_node(value: Any, depth: int = 0) -> Any:
    """Keep useful validation messages while excluding request bodies and secret-like fields."""
    if depth > 4:
        return "[nested detail omitted]"
    if isinstance(value, dict):
        omitted = {"authorization", "token", "headers", "payload", "request", "input",
                   "submitted", "value", "raw_value"}
        return {
            str(key)[:100]: safe_error_node(item, depth + 1)
            for key, item in value.items()
            if str(key).casefold() not in omitted
        }
    if isinstance(value, list):
        return [safe_error_node(item, depth + 1) for item in value[:20]]
    if isinstance(value, str):
        return value[:300]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return f"[{type(value).__name__} omitted]"


def safe_error_details(response: requests.Response) -> dict[str, Any]:
    """Extract Figshare's structured message/code/field errors without logging the request."""
    try:
        body = response.json()
    except ValueError:
        return {}
    if not isinstance(body, dict):
        return {}
    # Figshare deployments do not always place validation information under
    # "data". Preserve common structured-error containers as well, while the
    # recursive sanitizer strips request bodies, credentials, submitted values,
    # and other potentially sensitive fields.
    diagnostic_keys = (
        "message", "code", "data", "errors", "error", "details",
        "field", "fields", "missing", "invalid_fields", "validation_errors",
    )
    result = {
        key: safe_error_node(body[key])
        for key in diagnostic_keys
        if key in body
    }
    return result


def safe_request_diagnostics(response: requests.Response) -> dict[str, Any]:
    """Describe the prepared HTTP request without exposing metadata values or credentials."""
    request = getattr(response, "request", None)
    if request is None:
        return {}
    headers = getattr(request, "headers", {}) or {}
    body = getattr(request, "body", None)
    if isinstance(body, str):
        body_bytes = body.encode("utf-8")
    elif isinstance(body, bytes):
        body_bytes = body
    elif body is None:
        body_bytes = b""
    else:
        body_bytes = b""
    try:
        parsed = json.loads(body_bytes.decode("utf-8")) if body_bytes else None
    except (UnicodeDecodeError, ValueError):
        parsed = None
    return {
        "content_type": headers.get("Content-Type"),
        "content_length": headers.get("Content-Length"),
        "body_bytes": len(body_bytes),
        "json_keys": sorted(str(key) for key in parsed) if isinstance(parsed, dict) else None,
    }


def api_request(method: str, endpoint: str, *, payload: dict[str, Any] | None = None,
                params: dict[str, Any] | None = None,
                api_version: str = "v3",
                expected: tuple[int, ...] = (200,), timeout: int = 45) -> Any:
    if api_version not in {"v2", "v3"}:
        raise ValueError(f"Unsupported Figshare API version: {api_version}")
    base_url = f"https://api.figshare.com/{api_version}"
    url = endpoint if endpoint.startswith("https://") else f"{base_url}/{endpoint.lstrip('/')}"
    headers = {"Authorization": f"token {api_token()}", "Accept": "application/json",
               "User-Agent": "DIO-MF Figshare Publisher/0.1"}
    request_kwargs: dict[str, Any] = {}
    if payload is not None:
        # Send an explicit UTF-8 JSON body. This mirrors Figshare's current
        # integration example and makes the wire representation inspectable.
        headers["Content-Type"] = "application/json"
        request_kwargs["data"] = json.dumps(
            payload, ensure_ascii=False, separators=(",", ":")
        ).encode("utf-8")
    response = requests.request(
        method, url, headers=headers, params=params, timeout=timeout, **request_kwargs
    )
    if response.status_code not in expected:
        details = safe_error_details(response)
        suffix = f" Details: {json.dumps(details, ensure_ascii=False, sort_keys=True)}" if details else ""
        request_details = safe_request_diagnostics(response)
        if request_details:
            suffix += f" Request: {json.dumps(request_details, ensure_ascii=False, sort_keys=True)}"
        raise RuntimeError(
            f"Figshare API {method} {urlparse(url).path} returned HTTP {response.status_code}.{suffix}"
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
                "is_selectable": node.get("is_selectable", True),
            }
        children = node.get("children") or node.get("subcategories") or []
        if isinstance(children, list):
            for child in children:
                if isinstance(child, dict):
                    visit(child, (*parents, title) if title else parents)

    for node in nodes:
        visit(node)

    # Figshare's native category path may contain only ancestor IDs. Resolve
    # those IDs to readable labels for the account-inspection report.
    for cid, item in result.items():
        chain = []
        seen = set()
        current = cid
        while current in result and current not in seen:
            seen.add(current)
            current_item = result[current]
            if current_item.get("title"):
                chain.append(current_item["title"])
            parent = current_item.get("parent_id")
            if parent is None:
                break
            try:
                current = int(parent)
            except (TypeError, ValueError):
                break
        item["display_path"] = " > ".join(reversed(chain))
    return result


def item_categories(item: dict[str, Any]) -> list[dict[str, Any]]:
    fields = item.get("fields") if isinstance(item.get("fields"), dict) else {}
    raw = fields.get("categories") or item.get("categories") or []
    return [v for v in raw if isinstance(v, dict)] if isinstance(raw, list) else []


def write_report(data: dict[str, Any]) -> None:
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    encoded = json.dumps(data, ensure_ascii=False, indent=2)
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write("## Figshare inspection / publisher result\n\n")
            handle.write(encoded + "\n")
    with open("figshare-result.json", "w", encoding="utf-8") as handle:
        handle.write(encoded)


def inspect_item(item_id: int) -> dict[str, Any]:
    """Read-only inspection of one private V3 item and any pending file upload."""
    item = api_request("GET", f"account/items/{item_id}", api_version="v3")
    files = as_list(api_request(
        "GET", f"account/items/{item_id}/files", api_version="v3"
    ))
    file_rows = []
    for file_info in files:
        row = {
            "id": file_info.get("id"),
            "name": file_info.get("name"),
            "size": file_info.get("size"),
            "status": file_info.get("status"),
            "supplied_md5": file_info.get("supplied_md5"),
            "computed_md5": file_info.get("computed_md5"),
            "has_upload_url": bool(file_info.get("upload_url")),
        }
        upload_url = file_info.get("upload_url")
        if upload_url:
            response = requests.get(
                upload_url, headers={"Accept": "application/json"}, timeout=45
            )
            row["manifest_http_status"] = response.status_code
            if response.status_code == 200:
                try:
                    manifest = response.json()
                except ValueError:
                    manifest = {}
                parts = manifest.get("parts") if isinstance(manifest, dict) else None
                if isinstance(parts, list):
                    row["part_count"] = len(parts)
                    row["part_status_counts"] = dict(Counter(
                        str(part.get("status", "unknown"))
                        for part in parts if isinstance(part, dict)
                    ))
                    row["upload_status"] = manifest.get("status")
        file_rows.append(row)
    fields = item.get("fields") if isinstance(item.get("fields"), dict) else item
    result = {
        "operation": "inspect_item",
        "item_id": item.get("id", item_id),
        "title": fields.get("title", item.get("title")),
        "item_type_name": item.get("item_type_name"),
        "is_public": item.get("is_public"),
        "doi": item.get("doi"),
        "file_count": len(files),
        "files": file_rows,
        "safety": "Read-only inspection; no item, metadata, or file state was changed.",
    }
    write_report(result)
    return result


def inspect_account() -> dict[str, Any]:
    """Read-only authenticated inspection. No item or metadata is created or changed."""
    types = as_list(api_request("GET", "item_types"))
    categories = flatten_categories(as_list(api_request("GET", "categories")))
    # Reading the private v3 item collection is the actual token-authentication check.
    items = as_list(api_request("GET", "account/items", params={"limit": 100, "offset": 0}))

    # These account catalog/profile endpoints are documented in the v2 API, not v3.
    licenses = as_list(api_request("GET", "account/licenses", api_version=PUBLISH_API_VERSION))
    author = api_request("GET", f"account/authors/{AUTHOR_ID}", api_version=PUBLISH_API_VERSION)
    if author.get("id") != AUTHOR_ID:
        raise RuntimeError("Figshare author profile ID did not resolve.")
    author_name = " ".join(
        part for part in (author.get("first_name"), author.get("last_name")) if part
    ).strip()
    if author_name and author_name.casefold() != AUTHOR_NAME.casefold():
        raise RuntimeError("Figshare author profile name does not match the approved author.")
    author_orcid = author.get("orcid_id") or author.get("orcid")
    if author_orcid and author_orcid.replace("-", "") != ORCID.replace("-", ""):
        raise RuntimeError("Figshare author profile ORCID does not match the approved ORCID.")

    account = api_request("GET", "account", api_version=PUBLISH_API_VERSION)
    institution_id = account.get("institution_id")
    is_institutional_account = institution_id not in (None, 0, "", False)

    item_type_matches = [
        item for item in types
        if str(item.get("url_name") or item.get("name") or "").casefold()
        == DEFAULT_ITEM_TYPE_URL_NAME.casefold()
        and item.get("is_selectable", True)
    ]
    if len(item_type_matches) != 1 or numeric_id(item_type_matches[0]) is None:
        raise RuntimeError(
            f"Could not resolve exactly one selectable Figshare item type "
            f"{DEFAULT_ITEM_TYPE_URL_NAME!r} during inspection."
        )
    inspected_item_type_id = int(numeric_id(item_type_matches[0]))
    # These field-catalog endpoints are only available to institutional accounts.
    # A personal Figshare account uses the flat v2 ArticleCreate metadata model.
    if is_institutional_account:
        try:
            metadata_field_catalog = api_request("GET", "account/items/fields")
            metadata_field_catalog_status = "loaded"
        except RuntimeError as exc:
            metadata_field_catalog = None
            metadata_field_catalog_status = f"unavailable: {exc}"
        try:
            item_type_configuration = api_request(
                "GET", f"account/items/fields/configuration/{inspected_item_type_id}"
            )
            item_type_configuration_status = "loaded"
        except RuntimeError as exc:
            item_type_configuration = None
            item_type_configuration_status = f"unavailable: {exc}"
    else:
        metadata_field_catalog = None
        metadata_field_catalog_status = (
            "not_applicable: account is not associated with an institution; "
            "use the personal-account v2 Article API"
        )
        item_type_configuration = None
        item_type_configuration_status = (
            "not_applicable: item-type field configuration is institution-only"
        )

    counts: Counter[int] = Counter()
    used_by: dict[int, list[str]] = {}
    item_rows = []
    detail_requests = 0
    for item in items[:100]:
        detail = item
        cats = item_categories(detail)
        if not cats and item.get("id") is not None and detail_requests < 40:
            time.sleep(1.05)
            detail = api_request("GET", f"account/items/{item['id']}")
            detail_requests += 1
            cats = item_categories(detail)
        fields = detail.get("fields") if isinstance(detail.get("fields"), dict) else {}
        title = fields.get("title") or detail.get("title") or item.get("title") or ""
        row_categories = []
        for cat in cats:
            cid = numeric_id(cat)
            if cid is None:
                continue
            catalog = categories.get(cid, {})
            info = {
                "id": cid,
                "title": cat.get("title") or catalog.get("title") or f"Category {cid}",
                "path": cat.get("path") or catalog.get("path"),
                "display_path": catalog.get("display_path") or cat.get("title"),
                "source_id": cat.get("source_id") or catalog.get("source_id"),
                "taxonomy_id": cat.get("taxonomy_id") or catalog.get("taxonomy_id"),
            }
            row_categories.append(info)
            counts[cid] += 1
            used_by.setdefault(cid, []).append(str(title))
        item_rows.append({
            "id": detail.get("id") or item.get("id"),
            "title": title,
            "doi": detail.get("doi") or item.get("doi"),
            "url": detail.get("url") or item.get("url"),
            "item_type_name": detail.get("item_type_name") or item.get("item_type_name"),
            "categories": row_categories,
        })

    usage = []
    for cid, count in counts.most_common():
        fallback = next(
            (cat for row in item_rows for cat in row["categories"] if cat["id"] == cid), {}
        )
        usage.append({
            "id": cid,
            "uses": count,
            "title": categories.get(cid, {}).get("title") or fallback.get("title"),
            "path": categories.get(cid, {}).get("path") or fallback.get("path"),
            "display_path": categories.get(cid, {}).get("display_path") or fallback.get("display_path"),
            "source_id": categories.get(cid, {}).get("source_id") or fallback.get("source_id"),
            "used_by": used_by.get(cid, []),
        })

    report = {
        "operation": "inspect",
        "api": "Figshare API v2 Article endpoints; v3 taxonomy and item-type catalogs",
        "publisher_api_version": PUBLISH_API_VERSION,
        "metadata_mode": PUBLISH_METADATA_MODE,
        "authentication": "verified",
        "author": {
            "id": AUTHOR_ID,
            "name": author_name or AUTHOR_NAME,
            "orcid": author_orcid or ORCID,
        },
        "account": {
            "id": account.get("id"),
            "institution_id": institution_id,
            "mode": "institutional" if is_institutional_account else "personal_or_non_institutional",
        },
        "item_types": [
            {
                "id": item.get("id"),
                "name": item.get("name") or item.get("title"),
                "url_name": item.get("url_name"),
                "is_selectable": item.get("is_selectable"),
            }
            for item in types
        ],
        "selected_item_type_id": inspected_item_type_id,
        "metadata_field_catalog_status": metadata_field_catalog_status,
        "metadata_field_catalog": metadata_field_catalog,
        "item_type_configuration_status": item_type_configuration_status,
        "item_type_configuration": item_type_configuration,
        "licenses": [
            {
                "id": item.get("id") or item.get("value"),
                "name": item.get("name"),
                "url": item.get("url"),
            }
            for item in licenses
        ],
        "items_examined": len(item_rows),
        "category_details_loaded": detail_requests,
        "category_usage": usage,
        "recent_items": item_rows,
        "category_catalog_size": len(categories),
        "category_catalog": list(categories.values()),
    }
    write_report(report)
    return report


def resolve_category_ids(profile_id: str) -> list[int]:
    """Resolve stable ANZSRC source codes to selectable Figshare category IDs."""
    profile = project_profile(profile_id)
    if profile.get("taxonomy") != "ANZSRC FoR":
        raise ValueError(f"Unsupported Figshare category taxonomy: {profile.get('taxonomy')!r}.")
    categories = flatten_categories(as_list(api_request("GET", "categories")))
    resolved: list[int] = []
    taxonomy_ids = set()
    for expected in profile["categories"]:
        source_id = str(expected["source_id"])
        matches = [
            item for item in categories.values()
            if str(item.get("source_id")) == source_id
            and str(item.get("title", "")).casefold() == str(expected["title"]).casefold()
        ]
        if len(matches) != 1:
            raise RuntimeError(
                f"Expected exactly one selectable Figshare category for ANZSRC source_id {source_id}; "
                f"found {len(matches)}."
            )
        match = matches[0]
        if not match.get("is_selectable", True):
            raise RuntimeError(f"Figshare category {match['title']} is not selectable.")
        resolved.append(int(match["id"]))
        taxonomy_ids.add(match.get("taxonomy_id"))
    if len(taxonomy_ids) != 1:
        raise RuntimeError("The selected ANZSRC categories resolve across multiple Figshare taxonomies.")
    if len(resolved) != len(set(resolved)):
        raise RuntimeError("ANZSRC source codes resolved to duplicate Figshare category IDs.")
    return resolved


def resolve_item_type() -> str:
    """Resolve the stable v2 defined_type value from Figshare's public item-type catalog."""
    types = as_list(api_request("GET", "item_types"))
    matches = [
        item for item in types
        if str(item.get("url_name") or item.get("name") or "").casefold()
        == DEFAULT_ITEM_TYPE_URL_NAME.casefold()
        and item.get("is_selectable", True)
    ]
    if len(matches) != 1:
        raise RuntimeError(
            f"Could not resolve exactly one selectable Figshare item type "
            f"{DEFAULT_ITEM_TYPE_URL_NAME!r}."
        )
    value = str(matches[0].get("url_name") or matches[0].get("name") or "").strip()
    if not value:
        raise RuntimeError("Figshare item type has no stable defined_type value.")
    return value


def resolve_item_type_id() -> int:
    """Resolve the selected v3 item-type ID from the live catalog."""
    types = as_list(api_request("GET", "item_types", api_version="v3"))
    matches = [
        item for item in types
        if str(item.get("url_name") or item.get("name") or "").casefold()
        == DEFAULT_ITEM_TYPE_URL_NAME.casefold()
        and item.get("is_selectable", True)
    ]
    ids = {numeric_id(item) for item in matches}
    ids.discard(None)
    if len(ids) != 1:
        raise RuntimeError(
            f"Could not resolve exactly one selectable v3 Figshare item type "
            f"{DEFAULT_ITEM_TYPE_URL_NAME!r}."
        )
    return next(iter(ids))


def resolve_license_id() -> int:
    licenses = as_list(api_request("GET", "account/licenses", api_version=PUBLISH_API_VERSION))
    matches = [
        item for item in licenses
        if str(item.get("url", "")).rstrip("/") == CC_BY_URL.rstrip("/")
        or str(item.get("name", "")).strip().casefold()
        in {"cc by 4.0", "creative commons attribution 4.0"}
    ]
    ids = {numeric_id(item) for item in matches}
    ids.discard(None)
    if len(ids) != 1:
        raise RuntimeError("Could not resolve exactly one CC BY 4.0 license in Figshare.")
    return next(iter(ids))


def validate_author() -> None:
    author = api_request("GET", f"account/authors/{AUTHOR_ID}", api_version=PUBLISH_API_VERSION)
    if author.get("id") != AUTHOR_ID:
        raise RuntimeError("Expected Figshare author could not be verified.")
    name = " ".join(
        part for part in (author.get("first_name"), author.get("last_name")) if part
    ).strip()
    if name and name.casefold() != AUTHOR_NAME.casefold():
        raise RuntimeError("Figshare author name mismatch.")
    orcid = author.get("orcid_id") or author.get("orcid")
    if orcid and orcid.replace("-", "") != ORCID.replace("-", ""):
        raise RuntimeError("Figshare author ORCID mismatch.")


def exact_title_duplicates() -> list[dict[str, Any]]:
    items = as_list(
        api_request(
            "GET", "account/articles", params={"limit": 1000, "offset": 0},
            api_version=PUBLISH_API_VERSION,
        )
    )
    return [
        item for item in items
        if str(item.get("title") or "").strip().casefold() == TITLE.casefold()
    ]


def find_pdf(root: Path) -> Path:
    candidates = [root] if root.is_file() and root.name == PDF_NAME else (
        sorted(root.rglob(PDF_NAME)) if root.is_dir() else []
    )
    if len(candidates) != 1:
        raise ValueError(f"Expected exactly one {PDF_NAME} below {root}; found {len(candidates)}.")
    file_hash(candidates[0])
    return candidates[0]


def file_hash(path: Path) -> tuple[str, int]:
    digest = hashlib.md5()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    if size == 0:
        raise ValueError("The PDF is empty.")
    return digest.hexdigest(), size


def upload_pdf(item_id: int, pdf_path: Path) -> dict[str, Any]:
    md5, size = file_hash(pdf_path)
    initiated = api_request(
        "POST",
        f"account/articles/{item_id}/files",
        payload={"md5": md5, "name": PDF_NAME, "size": size},
        api_version=PUBLISH_API_VERSION,
        expected=(201,),
    )
    location = initiated.get("location") or initiated.get("url")
    file_id = initiated.get("id")
    if not file_id and location:
        file_id = location.rstrip("/").rsplit("/", 1)[-1]
    if not file_id:
        raise RuntimeError(
            f"Upload initiation accepted for item {item_id}, but no file ID was returned; inspect before retrying."
        )
    upload_info = api_request("GET", location, api_version=PUBLISH_API_VERSION) if location else api_request(
        "GET", f"account/articles/{item_id}/files/{file_id}", api_version=PUBLISH_API_VERSION
    )
    upload_url, parts = upload_info.get("upload_url"), upload_info.get("parts")
    if not upload_url or not isinstance(parts, list):
        raise RuntimeError("Figshare upload service did not return a valid part manifest.")

    with pdf_path.open("rb") as handle:
        for part in parts:
            part_no = int(part["partNo"])
            start, end = int(part["startOffset"]), int(part["endOffset"])
            if end < start:
                raise RuntimeError("Figshare returned an invalid upload byte range.")
            handle.seek(start)
            chunk = handle.read(end - start + 1)
            if len(chunk) != end - start + 1:
                raise RuntimeError("Unable to read the complete PDF chunk.")
            response = requests.put(
                f"{upload_url.rstrip('/')}/{part_no}",
                data=chunk,
                headers={"Content-Type": "application/octet-stream"},
                timeout=120,
            )
            if response.status_code not in (200, 201, 202):
                raise RuntimeError(
                    f"Figshare upload service rejected PDF part {part_no} with HTTP {response.status_code}."
                )

    api_request(
        "POST", f"account/articles/{item_id}/files/{file_id}",
        api_version=PUBLISH_API_VERSION, expected=(200, 201, 205),
    )
    uploaded = as_list(
        api_request("GET", f"account/articles/{item_id}/files", api_version=PUBLISH_API_VERSION)
    )
    found = [
        item for item in uploaded
        if item.get("name") == PDF_NAME and int(item.get("size", -1)) == size
        and str(item.get("supplied_md5") or item.get("md5") or "").lower() == md5.lower()
    ]
    if len(found) != 1:
        raise RuntimeError("Uploaded PDF failed Figshare filename/size/MD5 read-back.")
    return found[0]


def build_fields(defined_type: str, category_ids: list[int], license_id: int) -> dict[str, Any]:
    """Build the flat v2 ArticleCreate payload for a personal Figshare account."""
    return {
        "title": TITLE,
        "description": build_description(),
        "keywords": KEYWORDS,
        # related_materials is the typed relationship field; Figshare treats it as
        # superseding the legacy references field. Avoid sending both representations.
        "related_materials": related_materials(),
        "categories": category_ids,
        "license": license_id,
        "authors": [{"id": AUTHOR_ID}],
        "defined_type": defined_type,
        # This is a file-backed article, not a metadata-only record.
        "is_metadata_record": False,
    }


def upload_pdf_v3(item_id: int, pdf_path: Path) -> dict[str, Any]:
    """Upload one PDF to a V3 item and verify the completed file by read-back."""
    md5, size = file_hash(pdf_path)
    initiated = api_request(
        "POST", f"account/items/{item_id}/files",
        payload={"md5": md5, "name": PDF_NAME, "size": size},
        api_version="v3", expected=(201,),
    )
    location = initiated.get("location") or initiated.get("url")
    file_id = initiated.get("id")
    if not file_id and location:
        file_id = str(location).rstrip("/").rsplit("/", 1)[-1]
    if not file_id:
        raise RuntimeError(f"V3 upload initiation accepted for item {item_id}, but no file ID was returned.")
    file_info = api_request(
        "GET", location, api_version="v3"
    ) if location else api_request(
        "GET", f"account/items/{item_id}/files/{file_id}", api_version="v3"
    )
    # The file endpoint returns upload_url/upload_token. The multipart manifest
    # lives on the separate uploader service and must be fetched from upload_url.
    upload_url = file_info.get("upload_url")
    if not upload_url:
        raise RuntimeError(
            "Figshare file record did not return an upload_url; refusing to guess the uploader endpoint."
        )
    manifest_response = requests.get(upload_url, headers={"Accept": "application/json"}, timeout=45)
    if manifest_response.status_code != 200:
        raise RuntimeError(
            f"Figshare uploader service returned HTTP {manifest_response.status_code} while fetching the part manifest."
        )
    try:
        manifest = manifest_response.json()
    except ValueError as exc:
        raise RuntimeError("Figshare uploader service returned a non-JSON part manifest.") from exc
    parts = manifest.get("parts") if isinstance(manifest, dict) else None
    if not isinstance(parts, list) or not parts:
        raise RuntimeError("Figshare uploader service did not return a valid part manifest.")
    if not file_id:
        file_id = file_info.get("id")
    if not file_id:
        raise RuntimeError("Figshare file record did not return a file ID.")
    with pdf_path.open("rb") as handle:
        for part in parts:
            part_no = int(part["partNo"])
            start, end = int(part["startOffset"]), int(part["endOffset"])
            if end < start:
                raise RuntimeError("Figshare returned an invalid V3 upload byte range.")
            handle.seek(start)
            chunk = handle.read(end - start + 1)
            if len(chunk) != end - start + 1:
                raise RuntimeError("Unable to read the complete PDF chunk.")
            response = requests.put(
                f"{upload_url.rstrip('/')}/{part_no}", data=chunk,
                headers={"Content-Type": "application/octet-stream"}, timeout=120,
            )
            if response.status_code not in (200, 201, 202):
                raise RuntimeError(f"Figshare upload service rejected PDF part {part_no} with HTTP {response.status_code}.")
    api_request(
        "POST", f"account/items/{item_id}/files/{file_id}",
        api_version="v3", expected=(200, 201, 205),
    )
    uploaded = as_list(api_request(
        "GET", f"account/items/{item_id}/files", api_version="v3"
    ))
    found = [
        item for item in uploaded
        if item.get("name") == PDF_NAME
        and int(item.get("size", -1)) == size
        and str(item.get("supplied_md5") or item.get("md5") or "").lower() == md5.lower()
    ]
    if len(uploaded) != 1 or len(found) != 1:
        raise RuntimeError("V3 item must contain exactly one approved PDF with matching size and MD5.")
    return found[0]


def resume_upload(item_id: int, pdf_root: Path) -> dict[str, Any]:
    """Resume a matching upload or replace one strictly verified abandoned pending file."""
    pdf_path = find_pdf(pdf_root)
    expected_md5, expected_size = file_hash(pdf_path)
    item = api_request("GET", f"account/items/{item_id}", api_version="v3")
    if item.get("is_public") is not False:
        raise RuntimeError("Existing Figshare item is not verified private; refusing upload.")
    files = as_list(api_request(
        "GET", f"account/items/{item_id}/files", api_version="v3"
    ))
    if len(files) != 1:
        raise RuntimeError(
            f"Expected exactly one pre-existing PDF file on draft {item_id}; found {len(files)}."
        )
    file_info = files[0]
    file_id = file_info.get("id")
    if not file_id or file_info.get("name") != PDF_NAME:
        raise RuntimeError("Existing file identity is not the expected PDF; refusing replacement.")
    supplied_md5 = str(file_info.get("supplied_md5") or file_info.get("md5") or "").lower()
    replacement_performed = False
    if (
        int(file_info.get("size", -1)) != expected_size
        or supplied_md5 != expected_md5.lower()
    ):
        # Replacement is limited to the exact abandoned state observed on this draft:
        # a created file record with every multipart part still pending.
        if str(file_info.get("status", "")).lower() != "created":
            raise RuntimeError("Mismatched Figshare file is not in created state; refusing replacement.")
        upload_url = file_info.get("upload_url")
        if not upload_url:
            raise RuntimeError("Mismatched pending file has no upload_url; refusing replacement.")
        manifest_response = requests.get(
            upload_url, headers={"Accept": "application/json"}, timeout=45
        )
        if manifest_response.status_code != 200:
            raise RuntimeError(
                f"Figshare uploader service returned HTTP {manifest_response.status_code} while checking replacement safety."
            )
        manifest = manifest_response.json()
        parts = manifest.get("parts") if isinstance(manifest, dict) else None
        if not isinstance(parts, list) or not parts or any(
            str(part.get("status", "")).upper() not in {"PENDING"}
            for part in parts if isinstance(part, dict)
        ) or len([part for part in parts if isinstance(part, dict)]) != len(parts):
            raise RuntimeError("Existing upload is not entirely pending; refusing file replacement.")
        api_request(
            "DELETE", f"account/items/{item_id}/files/{file_id}",
            api_version="v3", expected=(200, 204, 205),
        )
        remaining = as_list(api_request(
            "GET", f"account/items/{item_id}/files", api_version="v3"
        ))
        if remaining:
            raise RuntimeError("Old pending file was not removed cleanly; refusing to create another file.")
        replacement_performed = True
        verified = upload_pdf_v3(item_id, pdf_path)
        pending = parts
    else:
        upload_url = file_info.get("upload_url")
        if not upload_url:
            raise RuntimeError("Existing file has no upload_url; refusing to guess the uploader endpoint.")
        manifest_response = requests.get(
            upload_url, headers={"Accept": "application/json"}, timeout=45
        )
        if manifest_response.status_code != 200:
            raise RuntimeError(
                f"Figshare uploader service returned HTTP {manifest_response.status_code} while fetching the part manifest."
            )
        manifest = manifest_response.json()
        parts = manifest.get("parts") if isinstance(manifest, dict) else None
        if not isinstance(parts, list) or not parts:
            raise RuntimeError("Figshare uploader service did not return a valid part manifest.")
        pending = [
            part for part in parts
            if str(part.get("status", "")).upper() not in {"COMPLETE", "COMPLETED"}
        ]
        with pdf_path.open("rb") as handle:
            for part in pending:
                part_no = int(part["partNo"])
                start, end = int(part["startOffset"]), int(part["endOffset"])
                if end < start:
                    raise RuntimeError("Figshare returned an invalid V3 upload byte range.")
                handle.seek(start)
                chunk = handle.read(end - start + 1)
                if len(chunk) != end - start + 1:
                    raise RuntimeError("Unable to read the complete PDF chunk.")
                response = requests.put(
                    f"{upload_url.rstrip('/')}/{part_no}", data=chunk,
                    headers={"Content-Type": "application/octet-stream"}, timeout=120,
                )
                if response.status_code not in (200, 201, 202):
                    raise RuntimeError(
                        f"Figshare upload service rejected PDF part {part_no} with HTTP {response.status_code}."
                    )
        api_request(
            "POST", f"account/items/{item_id}/files/{file_id}",
            api_version="v3", expected=(200, 201, 205),
        )
        verified_files = as_list(api_request(
            "GET", f"account/items/{item_id}/files", api_version="v3"
        ))
        if len(verified_files) != 1:
            raise RuntimeError("Figshare draft no longer contains exactly one file after upload.")
        verified = verified_files[0]
    computed_md5 = str(verified.get("computed_md5") or "").lower()
    final_supplied = str(verified.get("supplied_md5") or verified.get("md5") or "").lower()
    if (
        verified.get("name") != PDF_NAME
        or int(verified.get("size", -1)) != expected_size
        or final_supplied != expected_md5.lower()
        or computed_md5 != expected_md5.lower()
    ):
        raise RuntimeError(
            "Figshare upload finalization did not verify the exact PDF by filename, size, supplied MD5, and computed MD5."
        )
    final_item = api_request("GET", f"account/items/{item_id}", api_version="v3")
    if final_item.get("is_public") is not False:
        raise RuntimeError("Figshare draft privacy could not be re-verified after upload.")
    result = {
        "operation": "resume_upload", "item_id": item_id,
        "title": final_item.get("title"),
        "status": "private draft; upload finalized and verified; not published",
        "file": {
            "id": verified.get("id"), "name": verified.get("name"),
            "size": expected_size, "supplied_md5": final_supplied,
            "computed_md5": computed_md5,
            "pending_parts_uploaded": len(pending),
            "replaced_abandoned_pending_file": replacement_performed,
        },
        "safety": "Reused the private draft; replaced only a created file whose multipart parts were all pending; no new item and no publication request.",
    }
    write_report(result)
    return result


def exact_title_duplicates_v3() -> list[dict[str, Any]]:
    """Refuse duplicate creation using the authenticated V3 private-item collection."""
    items = as_list(api_request(
        "GET", "account/items", params={"limit": 1000, "offset": 0}, api_version="v3"
    ))
    return [
        item for item in items
        if str(item.get("title") or "").strip().casefold() == TITLE.casefold()
    ]


def create_draft(pdf_root: Path, profile_id: str) -> dict[str, Any]:
    """Create a V3 private preprint, upload exactly one PDF, and verify all metadata."""
    pdf_path = find_pdf(pdf_root)
    validate_author()
    item_type_id = resolve_item_type_id()
    category_ids = resolve_category_ids(profile_id)
    license_id = resolve_license_id()
    duplicates = exact_title_duplicates_v3()
    if duplicates:
        ids = [item.get("id") for item in duplicates]
        raise RuntimeError(f"Exact-title Figshare item already exists (IDs: {ids}); refusing duplicate.")

    fields = {
        "title": TITLE,
        "description": build_description(),
        "keywords": KEYWORDS,
        "categories": [{"id": category_id} for category_id in category_ids],
        "licence": {"id": license_id},
        "related_materials": related_materials(),
    }
    created = api_request(
        "POST", "account/items",
        payload={"item_type_id": item_type_id, "fields": fields},
        api_version="v3", expected=(201,),
    )
    location = created.get("location")
    item_id = created.get("entity_id") or created.get("id")
    if not item_id and location:
        tail = str(location).rstrip("/").rsplit("/", 1)[-1]
        item_id = tail if tail.isdigit() else None
    if not item_id:
        raise RuntimeError("Figshare accepted V3 item creation but returned no ID; inspect before retrying.")
    item_id = int(item_id)

    try:
        upload_pdf_v3(item_id, pdf_path)
        private_item = api_request("GET", f"account/items/{item_id}", api_version="v3")
        if private_item.get("is_public") is not False:
            raise RuntimeError("Created V3 item is not explicitly verified as private.")
        verification = verify_v3_metadata_bundle(
            private_item, category_ids, license_id, related_materials(), expected_title=TITLE
        )
        if not all(verification.values()):
            failed = [key for key, value in verification.items() if not value]
            raise RuntimeError(f"V3 draft metadata read-back failed for: {', '.join(failed)}.")
        files = as_list(api_request(
            "GET", f"account/items/{item_id}/files", api_version="v3"
        ))
        expected_md5, expected_size = file_hash(pdf_path)
        actual_md5 = str(files[0].get("supplied_md5") or files[0].get("md5") or "").lower() if len(files) == 1 else ""
        if (
            len(files) != 1 or files[0].get("name") != PDF_NAME
            or int(files[0].get("size", -1)) != expected_size
            or actual_md5 != expected_md5.lower()
        ):
            raise RuntimeError("V3 draft PDF failed exact filename/size/MD5 read-back.")
    except Exception as exc:
        raise RuntimeError(
            f"V3 private draft {item_id} was created but final verification did not complete; "
            f"leave it private and inspect before retrying. Details: {exc}"
        ) from exc

    result = {
        "operation": "create_draft", "api_version": "v3",
        "item_type": DEFAULT_ITEM_TYPE_URL_NAME, "item_id": item_id,
        "title": TITLE, "status": "private draft; not published",
        "file": {"name": PDF_NAME, "size": expected_size, "md5": expected_md5},
        "category_ids": category_ids, "license": "CC BY 4.0",
        "references_count": len(bibliography()),
        "related_materials_count": len(related_materials()),
        "canonical_archive": doi_url(ZENODO_DOI),
        "verification": verification,
        "item_url": private_item.get("url_private_html") or private_item.get("url"),
        "safety": "V3 item read back as private; exactly one approved PDF verified; no publish request was sent.",
    }
    write_report(result)
    return result


def normalize_materials(items: Any) -> set[tuple[str, str]]:
    result: set[tuple[str, str]] = set()
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict) and item.get("identifier") and item.get("relation"):
                result.add((str(item["identifier"]), str(item["relation"])))
    return result


def _category_ids(raw: Any) -> list[int]:
    """Accept the v2 integer array and the v3 object representation."""
    if not isinstance(raw, list):
        return []
    result = []
    for value in raw:
        if isinstance(value, dict):
            cid = numeric_id(value)
        else:
            try:
                cid = int(value)
            except (TypeError, ValueError):
                cid = None
        if cid is not None:
            result.append(cid)
    return sorted(result)


def _license_id(raw: Any) -> int | None:
    if isinstance(raw, dict):
        return numeric_id(raw)
    try:
        return int(raw) if raw is not None else None
    except (TypeError, ValueError):
        return None


def verify_item(item: dict[str, Any], category_ids: list[int], license_id: int,
                *, require_private: bool) -> None:
    fields = item.get("fields") if isinstance(item.get("fields"), dict) else item
    if fields.get("title", item.get("title")) != TITLE:
        raise RuntimeError("Figshare item title failed exact read-back.")
    cats = fields.get("categories") or item.get("categories") or []
    if _category_ids(cats) != sorted(category_ids):
        raise RuntimeError("Figshare category assignments failed exact read-back.")
    license_data = (
        fields.get("license") if fields.get("license") is not None
        else fields.get("licence") if fields.get("licence") is not None
        else item.get("license")
    )
    if _license_id(license_data) != license_id:
        raise RuntimeError("Figshare CC BY 4.0 license failed read-back.")
    materials = fields.get("related_materials") or item.get("related_materials")
    expected = {(m["identifier"], m["relation"]) for m in related_materials()}
    if normalize_materials(materials) != expected:
        raise RuntimeError("Figshare related-material relationships failed exact read-back.")
    metadata_record = fields.get("is_metadata_record", item.get("is_metadata_record"))
    if metadata_record is not False:
        raise RuntimeError("Figshare item is not verified as a file-backed, non-metadata record.")
    authors = fields.get("authors") or item.get("authors") or []
    if not any(
        isinstance(author, dict) and str(author.get("id")) == str(AUTHOR_ID)
        for author in authors
    ):
        raise RuntimeError("Figshare author assignment failed read-back.")
    if require_private and (
        item.get("is_public") is True or item.get("published_date") is not None
    ):
        raise RuntimeError("Figshare item is already public; refusing a draft transition.")


def publish_draft(item_id: int, confirm_publish: bool) -> dict[str, Any]:
    """Fail closed until the V3 preprint publication path has its own verified release workflow."""
    if not confirm_publish:
        raise ValueError("Publishing requires explicit confirm_publish=true.")
    raise RuntimeError(
        "Publishing is disabled for V3 preprint drafts. Review the private item manually; "
        "this workflow must not call the legacy V2 Article publish endpoint."
    )


def probe_create_metadata(profile_id: str) -> dict[str, Any]:
    """Isolate a Figshare ArticleCreate validation failure using disposable private drafts.

    Each accepted probe article is deleted immediately before the next stage.
    Nothing is uploaded or published.
    """
    validate_author()
    defined_type = resolve_item_type()
    category_ids = resolve_category_ids(profile_id)
    license_id = resolve_license_id()

    probe_prefix = f"DIO-MF Figshare metadata probe {int(time.time())}"
    # Figshare's current metadata form marks these core fields as required.
    # A title-only ArticleCreate request is rejected before optional fields can
    # be isolated, even though older API examples show title as a minimal body.
    required_metadata = {
        "description": build_description(),
        "keywords": KEYWORDS,
        "categories": category_ids,
        "license": license_id,
        "authors": [{"id": AUTHOR_ID}],
        "defined_type": defined_type,
    }
    stages: list[tuple[str, dict[str, Any]]] = [
        ("required_metadata", required_metadata),
        ("related_materials", {"related_materials": related_materials()}),
        ("is_metadata_record", {"is_metadata_record": False}),
    ]

    payload: dict[str, Any] = {}
    results: list[dict[str, Any]] = []
    rejected_field = None

    for index, (field_name, additions) in enumerate(stages, start=1):
        payload.update(additions)
        trial_payload = {
            **payload,
            "title": f"{probe_prefix} [{index:02d}-{field_name}]",
        }
        try:
            created = api_request(
                "POST", "account/articles", payload=trial_payload,
                api_version=PUBLISH_API_VERSION, expected=(201,),
            )
        except RuntimeError as exc:
            rejected_field = field_name
            results.append({
                "stage": field_name,
                "outcome": "rejected",
                "error": str(exc),
            })
            break

        location = created.get("location")
        item_id = created.get("entity_id") or created.get("id")
        if not item_id and location:
            item_id = location.rstrip("/").rsplit("/", 1)[-1]
        if not item_id:
            raise RuntimeError(
                "Figshare accepted a temporary probe article but returned no ID; "
                f"inspect the account and clean up article at {location!r} before retrying."
            )
        item_id = int(item_id)

        try:
            api_request(
                "DELETE", f"account/articles/{item_id}",
                api_version=PUBLISH_API_VERSION, expected=(204,),
            )
        except RuntimeError as exc:
            raise RuntimeError(
                f"Could not delete temporary Figshare probe article {item_id}; "
                f"manual cleanup is required. Details: {exc}"
            ) from exc

        results.append({
            "stage": field_name,
            "outcome": "accepted_and_deleted",
            "temporary_item_id": item_id,
        })
        time.sleep(1)

    report = {
        "operation": "probe_metadata",
        "status": "all_stages_accepted" if rejected_field is None else "rejected_at_field",
        "rejected_field": rejected_field,
        "profile": profile_id,
        "temporary_items_created_and_deleted": sum(
            item["outcome"] == "accepted_and_deleted" for item in results
        ),
        "probe_results": results,
        "safety": "Private temporary articles only; every accepted probe was deleted; no files uploaded; nothing published.",
    }
    write_report(report)
    return report

def probe_v3_item_create() -> dict[str, Any]:
    """Test the V3 item-type create contract with one disposable private title-only item.

    This deliberately excludes all optional metadata and files. If Figshare accepts
    the item, it is read back to confirm private status and deleted immediately.
    """
    item_type_id = resolve_item_type_id()
    probe_title = f"DIO-MF Figshare V3 preprint API probe {int(time.time())}"
    payload = {
        "item_type_id": item_type_id,
        "fields": {"title": probe_title},
    }

    try:
        created = api_request(
            "POST", "account/items", payload=payload,
            api_version="v3", expected=(201,),
        )
    except RuntimeError as exc:
        report = {
            "operation": "probe_v3_item_create",
            "api_version": "v3",
            "item_type": DEFAULT_ITEM_TYPE_URL_NAME,
            "item_type_id": item_type_id,
            "status": "rejected",
            "temporary_items_created_and_deleted": 0,
            "error": str(exc),
            "safety": "Only a title-only create was attempted; no file upload or publication.",
        }
        write_report(report)
        return report

    location = created.get("location")
    item_id = created.get("entity_id") or created.get("id")
    if not item_id and location:
        tail = str(location).rstrip("/").rsplit("/", 1)[-1]
        item_id = tail if tail.isdigit() else None
    if not item_id:
        raise RuntimeError(
            "Figshare accepted the V3 item create but returned no item ID; "
            f"inspect the account and clean up the private probe at {location!r} before retrying."
        )
    item_id = int(item_id)

    try:
        private_item = api_request(
            "GET", f"account/items/{item_id}", api_version="v3"
        )
    except RuntimeError as exc:
        raise RuntimeError(
            f"V3 probe item {item_id} was created, but private read-back failed; "
            f"manual cleanup is required. Details: {exc}"
        ) from exc

    if private_item.get("is_public") is not False:
        raise RuntimeError(
            f"V3 probe item {item_id} was created but private status was not explicitly verified; "
            "manual inspection and cleanup are required."
        )

    try:
        api_request(
            "DELETE", f"account/items/{item_id}",
            api_version="v3", expected=(204,),
        )
    except RuntimeError as exc:
        raise RuntimeError(
            f"Could not delete V3 probe item {item_id}; manual cleanup is required. Details: {exc}"
        ) from exc

    report = {
        "operation": "probe_v3_item_create",
        "api_version": "v3",
        "item_type": DEFAULT_ITEM_TYPE_URL_NAME,
        "item_type_id": item_type_id,
        "status": "accepted_private_and_deleted",
        "temporary_items_created_and_deleted": 1,
        "temporary_item_id": item_id,
        "payload_keys": ["item_type_id", "fields"],
        "field_keys": ["title"],
        "safety": "The title-only item was read back as private and immediately deleted; no file was uploaded; nothing was published.",
    }
    write_report(report)
    return report



def v3_field_probe_cases(profile_id: str) -> list[dict[str, Any]]:
    """Build isolated candidate payloads for standard Figshare V3 metadata fields."""
    category_ids = resolve_category_ids(profile_id)
    license_id = resolve_license_id()
    first_reference = REFERENCE_ITEMS[0]
    reference_title, reference_identifier, reference_kind = first_reference
    reference_link = (
        doi_url(reference_identifier) if reference_kind == "DOI" else reference_identifier
    )
    link_material = [{
        "title": reference_title,
        "link": reference_link,
        "identifier_type": reference_kind,
        "relation": "Cites",
    }]
    identifier_material = [related_materials()[0]]

    return [
        {
            "label": "authors_omitted_account_injected",
            "field_key": "authors",
            "omit_field": True,
            "verification": "authors",
            "expected": {"name": AUTHOR_NAME, "orcid_id": ORCID, "type": 1},
        },
        {
            "label": "authors_name_type",
            "field_key": "authors",
            "field_value": [{"name": AUTHOR_NAME, "type": 1}],
            "verification": "authors",
            "expected": {"name": AUTHOR_NAME, "type": 1},
        },
        {
            "label": "authors_name_orcid_type",
            "field_key": "authors",
            "field_value": [{"name": AUTHOR_NAME, "orcid_id": ORCID, "type": 1}],
            "verification": "authors",
            "expected": {"name": AUTHOR_NAME, "orcid_id": ORCID, "type": 1},
        },
        {
            "label": "authors_first_last_type",
            "field_key": "authors",
            "field_value": [{"first_name": "Daniel", "last_name": "Beránek", "type": 1}],
            "verification": "authors",
            "expected": {"name": AUTHOR_NAME, "type": 1},
        },
        {
            "label": "authors_first_last_orcid_type",
            "field_key": "authors",
            "field_value": [
                {"first_name": "Daniel", "last_name": "Beránek", "orcid_id": ORCID, "type": 1}
            ],
            "verification": "authors",
            "expected": {"name": AUTHOR_NAME, "orcid_id": ORCID, "type": 1},
        },
        {
            "label": "description",
            "field_key": "description",
            "field_value": build_description(),
            "verification": "description",
            "expected": ZENODO_DOI,
        },
        {
            "label": "keywords",
            "field_key": "keywords",
            "field_value": KEYWORDS,
            "verification": "keywords",
            "expected": KEYWORDS,
        },
        {
            "label": "categories_integer_ids",
            "field_key": "categories",
            "field_value": category_ids,
            "verification": "categories",
            "expected": category_ids,
        },
        {
            "label": "categories_objects",
            "field_key": "categories",
            "field_value": [{"id": category_id} for category_id in category_ids],
            "verification": "categories",
            "expected": category_ids,
        },
        {
            "label": "license",
            "field_key": "license",
            "field_value": license_id,
            "verification": "license",
            "expected": license_id,
        },
        {
            "label": "licence",
            "field_key": "licence",
            "field_value": license_id,
            "verification": "license",
            "expected": license_id,
        },
        {
            "label": "licence_object",
            "field_key": "licence",
            "field_value": {"id": license_id},
            "verification": "license",
            "expected": license_id,
        },
        {
            "label": "related_materials_link",
            "field_key": "related_materials",
            "field_value": link_material,
            "verification": "related_materials",
            "expected": (reference_link, "Cites"),
        },
        {
            "label": "related_materials_identifier",
            "field_key": "related_materials",
            "field_value": identifier_material,
            "verification": "related_materials",
            "expected": (reference_identifier, "Cites"),
        },
        {
            "label": "related_materials_all_15",
            "field_key": "related_materials",
            "field_value": related_materials(),
            "verification": "related_materials",
            "expected": [
                (item["identifier"], item["relation"])
                for item in related_materials()
            ],
        },
        {
            "label": "is_metadata_record_false",
            "field_key": "is_metadata_record",
            "field_value": False,
            "verification": "boolean",
            "expected": False,
        },
    ]


def v3_field_readback_matches(case: dict[str, Any], item: dict[str, Any]) -> bool:
    """Check that the requested field survived a V3 private-item read-back."""
    fields = item.get("fields") if isinstance(item.get("fields"), dict) else item
    key = str(case["field_key"])
    actual = fields.get(key)
    if actual is None and fields is not item:
        actual = item.get(key)
    mode = case["verification"]
    if mode == "license" and actual is None:
        actual = fields.get("license") or fields.get("licence")
        if actual is None and fields is not item:
            actual = item.get("license") or item.get("licence")
    expected = case["expected"]

    if mode == "authors":
        if not isinstance(actual, list):
            return False
        expected_fields = expected if isinstance(expected, dict) else {"id": expected}

        def author_matches(author: dict[str, Any]) -> bool:
            expected_id = expected_fields.get("id")
            if expected_id is not None and str(author.get("id")) != str(expected_id):
                return False
            expected_type = expected_fields.get("type")
            if expected_type is not None and author.get("type") != expected_type:
                return False
            expected_name = expected_fields.get("name")
            if expected_name is not None:
                actual_name = (
                    author.get("name") or author.get("full_name")
                    or " ".join(
                        str(author.get(key) or "").strip()
                        for key in ("first_name", "last_name")
                    ).strip()
                )
                if str(actual_name).casefold() != str(expected_name).casefold():
                    return False
            expected_orcid = expected_fields.get("orcid_id")
            if expected_orcid is not None:
                actual_orcid = str(author.get("orcid_id") or author.get("orcid") or "")
                if actual_orcid.replace("-", "") != str(expected_orcid).replace("-", ""):
                    return False
            return True

        return any(isinstance(author, dict) and author_matches(author) for author in actual)
    if mode == "description":
        return isinstance(actual, str) and str(expected) in actual
    if mode == "keywords":
        return isinstance(actual, list) and set(map(str, actual)) == set(map(str, expected))
    if mode == "categories":
        return _category_ids(actual) == sorted(expected)
    if mode == "license":
        return _license_id(actual) == int(expected)
    if mode == "related_materials":
        if not isinstance(actual, list):
            return False
        expected_pairs = (
            set(tuple(pair) for pair in expected)
            if isinstance(expected, list) else {tuple(expected)}
        )
        actual_pairs = normalize_materials(actual)
        return actual_pairs == expected_pairs
    if mode == "boolean":
        return actual is expected
    return False


def v3_author_probe_cases() -> list[dict[str, Any]]:
    """Return only the id-free V3 person-author schema candidates."""
    return [
        case for case in v3_field_probe_cases("dio-mf")
        if str(case.get("label", "")).startswith("authors_")
    ]


def probe_v3_metadata(
    profile_id: str,
    *,
    cases_override: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Probe V3 standard metadata fields one at a time using disposable private items.

    Each candidate is created with only the title plus one metadata field, read back,
    and deleted after private status has been explicitly confirmed. No file is uploaded.
    """
    validate_author()
    item_type_id = resolve_item_type_id()
    cases = cases_override if cases_override is not None else v3_field_probe_cases(profile_id)
    prefix = f"DIO-MF Figshare V3 field probe {int(time.time())}"
    results: list[dict[str, Any]] = []
    request_count = 0
    created_deleted = 0

    def request(method: str, endpoint: str, **kwargs: Any) -> Any:
        nonlocal request_count
        if request_count:
            time.sleep(1.05)
        request_count += 1
        return api_request(method, endpoint, api_version="v3", **kwargs)

    for index, case in enumerate(cases, start=1):
        field_key = str(case["field_key"])
        title = f"{prefix} [{index:02d}-{case['label']}]"
        fields_payload = {"title": title}
        if not case.get("omit_field"):
            fields_payload[field_key] = case["field_value"]
        payload = {
            "item_type_id": item_type_id,
            "fields": fields_payload,
        }
        try:
            created = request("POST", "account/items", payload=payload, expected=(201,))
        except RuntimeError as exc:
            results.append({
                "candidate": case["label"],
                "field_key": field_key,
                "outcome": "rejected",
                "error": str(exc),
            })
            continue

        location = created.get("location")
        item_id = created.get("entity_id") or created.get("id")
        if not item_id and location:
            tail = str(location).rstrip("/").rsplit("/", 1)[-1]
            item_id = tail if tail.isdigit() else None
        if not item_id:
            raise RuntimeError(
                f"Figshare accepted V3 candidate {case['label']} but returned no item ID; "
                f"inspect and clean up the private item at {location!r}."
            )
        item_id = int(item_id)

        try:
            private_item = request("GET", f"account/items/{item_id}")
        except RuntimeError as exc:
            raise RuntimeError(
                f"V3 metadata probe item {item_id} ({case['label']}) was created, "
                f"but private read-back failed; manual cleanup is required. Details: {exc}"
            ) from exc

        if private_item.get("is_public") is not False:
            raise RuntimeError(
                f"V3 metadata probe item {item_id} ({case['label']}) was created but "
                "private status was not explicitly verified; manual inspection and cleanup are required."
            )

        readback_matches = v3_field_readback_matches(case, private_item)
        try:
            request("DELETE", f"account/items/{item_id}", expected=(204,))
        except RuntimeError as exc:
            raise RuntimeError(
                f"Could not delete V3 metadata probe item {item_id} ({case['label']}); "
                f"manual cleanup is required. Details: {exc}"
            ) from exc

        created_deleted += 1
        results.append({
            "candidate": case["label"],
            "field_key": field_key,
            "outcome": "accepted_and_deleted" if readback_matches else "accepted_readback_mismatch_and_deleted",
            "readback_matches": readback_matches,
            "temporary_item_id": item_id,
        })

    accepted = sum(result.get("readback_matches") is True for result in results)
    rejected = sum(result["outcome"] == "rejected" for result in results)
    mismatched = sum(
        result["outcome"] == "accepted_readback_mismatch_and_deleted" for result in results
    )
    report = {
        "operation": "probe_v3_metadata",
        "api_version": "v3",
        "item_type": DEFAULT_ITEM_TYPE_URL_NAME,
        "item_type_id": item_type_id,
        "status": "all_candidates_verified" if rejected == 0 and mismatched == 0 else "partial_support",
        "candidates_tested": len(cases),
        "candidates_verified_by_readback": accepted,
        "candidates_rejected": rejected,
        "candidates_with_readback_mismatch": mismatched,
        "temporary_items_created_and_deleted": created_deleted,
        "probe_results": results,
        "safety": (
            "Each accepted item was read back as private and immediately deleted. "
            "Rejected creates produced no item. No files were uploaded and nothing was published."
        ),
    }
    write_report(report)
    return report



def probe_v3_authors() -> dict[str, Any]:
    """Probe candidate V3 author shapes individually as disposable private items."""
    cases = [
        case for case in v3_field_probe_cases("dio-mf")
        if str(case.get("label", "")).startswith("authors_")
    ]
    return probe_v3_metadata("dio-mf", cases_override=cases)


def verify_v3_metadata_bundle(
    item: dict[str, Any],
    category_ids: list[int],
    license_id: int,
    expected_relations: list[dict[str, Any]],
    *,
    expected_title: str,
) -> dict[str, bool]:
    """Verify every V3 metadata component in a single private-item read-back."""
    fields = item.get("fields") if isinstance(item.get("fields"), dict) else item
    authors = fields.get("authors") or item.get("authors") or []
    actual_categories = fields.get("categories") or item.get("categories")
    actual_license = (
        fields.get("licence") if fields.get("licence") is not None
        else fields.get("license") if fields.get("license") is not None
        else item.get("licence") if item.get("licence") is not None
        else item.get("license")
    )
    actual_materials = fields.get("related_materials") or item.get("related_materials")
    expected_pairs = {
        (str(material["identifier"]), str(material["relation"]))
        for material in expected_relations
    }
    actual_pairs = normalize_materials(actual_materials)

    return {
        "title": fields.get("title", item.get("title")) == expected_title,
        "authors": isinstance(authors, list) and any(
            isinstance(author, dict)
            and str(
                author.get("name") or author.get("full_name")
                or " ".join(
                    str(author.get(key) or "").strip()
                    for key in ("first_name", "last_name")
                ).strip()
            ).casefold() == AUTHOR_NAME.casefold()
            and str(author.get("orcid_id") or author.get("orcid") or "")
                .replace("-", "") == ORCID.replace("-", "")
            and author.get("type") == 1
            for author in authors
        ),
        "description": (
            isinstance(fields.get("description"), str)
            and ZENODO_DOI in fields["description"]
        ),
        "keywords": (
            isinstance(fields.get("keywords"), list)
            and set(map(str, fields["keywords"])) == set(map(str, KEYWORDS))
        ),
        "categories": _category_ids(actual_categories) == sorted(category_ids),
        "licence": _license_id(actual_license) == license_id,
        "related_materials": actual_pairs == expected_pairs,
        "private": item.get("is_public") is False,
    }


def probe_v3_metadata_bundle(profile_id: str) -> dict[str, Any]:
    """Test the complete DIO-MF metadata bundle in one disposable private V3 item."""
    validate_author()
    item_type_id = resolve_item_type_id()
    category_ids = resolve_category_ids(profile_id)
    license_id = resolve_license_id()
    title = f"DIO-MF Figshare V3 metadata bundle probe {int(time.time())}"

    fields = {
        "title": title,
        # Figshare V3 injects the authenticated account as the item author.
        # The author probe verified the resulting name, ORCID and person type.
        "description": build_description(),
        "keywords": KEYWORDS,
        "categories": [{"id": category_id} for category_id in category_ids],
        "licence": {"id": license_id},
        "related_materials": related_materials(),
    }
    payload = {"item_type_id": item_type_id, "fields": fields}
    try:
        created = api_request(
            "POST", "account/items", payload=payload,
            api_version="v3", expected=(201,),
        )
    except RuntimeError as exc:
        report = {
            "operation": "probe_v3_metadata_bundle",
            "api_version": "v3",
            "item_type_id": item_type_id,
            "status": "rejected",
            "temporary_items_created_and_deleted": 0,
            "field_keys": sorted(fields),
            "error": str(exc),
            "safety": "Only a private metadata-only create was attempted; no file upload or publication.",
        }
        write_report(report)
        return report

    location = created.get("location")
    item_id = created.get("entity_id") or created.get("id")
    if not item_id and location:
        tail = str(location).rstrip("/").rsplit("/", 1)[-1]
        item_id = tail if tail.isdigit() else None
    if not item_id:
        raise RuntimeError(
            "Figshare accepted the V3 metadata bundle but returned no item ID; "
            f"inspect and clean up the private item at {location!r}."
        )
    item_id = int(item_id)

    time.sleep(1.05)
    try:
        private_item = api_request(
            "GET", f"account/items/{item_id}", api_version="v3"
        )
    except RuntimeError as exc:
        raise RuntimeError(
            f"V3 metadata bundle item {item_id} was created, but read-back failed; "
            f"manual cleanup is required. Details: {exc}"
        ) from exc

    if private_item.get("is_public") is not False:
        raise RuntimeError(
            f"V3 metadata bundle item {item_id} was created but private status was not explicitly "
            "verified; manual inspection and cleanup are required."
        )

    verification = verify_v3_metadata_bundle(
        private_item, category_ids, license_id, related_materials(), expected_title=title
    )

    time.sleep(1.05)
    try:
        api_request(
            "DELETE", f"account/items/{item_id}",
            api_version="v3", expected=(204,),
        )
    except RuntimeError as exc:
        raise RuntimeError(
            f"Could not delete V3 metadata bundle item {item_id}; manual cleanup is required. "
            f"Details: {exc}"
        ) from exc

    all_verified = all(verification.values())
    report = {
        "operation": "probe_v3_metadata_bundle",
        "api_version": "v3",
        "item_type": DEFAULT_ITEM_TYPE_URL_NAME,
        "item_type_id": item_type_id,
        "status": "accepted_verified_and_deleted" if all_verified else "accepted_readback_mismatch_and_deleted",
        "temporary_items_created_and_deleted": 1,
        "temporary_item_id": item_id,
        "field_keys": sorted(fields),
        "related_materials_count": len(related_materials()),
        "category_count": len(category_ids),
        "verification": verification,
        "safety": (
            "The complete metadata-only item was read back as private and immediately deleted. "
            "No file was uploaded and nothing was published."
        ),
    }
    write_report(report)
    return report



def parse_ids(value: str) -> list[int]:
    try:
        ids = [int(part.strip()) for part in value.split(",") if part.strip()]
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use comma-separated integer IDs.") from exc
    if not ids or len(ids) != len(set(ids)):
        raise argparse.ArgumentTypeError("Provide one or more unique IDs.")
    return ids


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    sub.add_parser("inspect", help="Read-only account, item-type, license, and category inspection.")
    inspect_one = sub.add_parser("inspect-item", help="Read-only inspection of one existing V3 item and its file upload state.")
    inspect_one.add_argument("--item-id", type=int, required=True)
    probe = sub.add_parser(
        "probe-metadata",
        help="Create and immediately delete disposable private articles to isolate ArticleCreate validation.",
    )
    probe.add_argument("--project-profile", required=True, help="Configured project profile, e.g. dio-mf.")
    sub.add_parser(
        "probe-v3-item-create",
        help="Create, privately read back, and immediately delete a title-only V3 preprint item.",
    )
    v3_probe = sub.add_parser(
        "probe-v3-metadata",
        help="Probe V3 authors, description, keywords, categories, licence, and related materials individually.",
    )
    v3_probe.add_argument("--project-profile", required=True, help="Configured project profile, e.g. dio-mf.")
    sub.add_parser(
        "probe-v3-authors",
        help="Probe id-free V3 author shapes using name, ORCID, and person type.",
    )
    v3_bundle = sub.add_parser(
        "probe-v3-metadata-bundle",
        help="Create, read back, and delete one complete private V3 DIO-MF metadata bundle.",
    )
    v3_bundle.add_argument("--project-profile", required=True, help="Configured project profile, e.g. dio-mf.")
    draft = sub.add_parser("create-draft")
    draft.add_argument("--pdf-root", type=Path, required=True)
    draft.add_argument("--project-profile", required=True, help="Configured project profile, e.g. dio-mf.")
    resume = sub.add_parser("resume-upload", help="Resume the exact existing PDF upload on a private V3 draft.")
    resume.add_argument("--item-id", type=int, required=True)
    resume.add_argument("--pdf-root", type=Path, required=True)
    publish = sub.add_parser("publish-draft")
    publish.add_argument("--item-id", type=int, required=True)
    publish.add_argument("--confirm-publish", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.operation == "inspect":
        result = inspect_account()
    elif args.operation == "inspect-item":
        result = inspect_item(args.item_id)
    elif args.operation == "probe-metadata":
        result = probe_create_metadata(args.project_profile)
    elif args.operation == "probe-v3-item-create":
        result = probe_v3_item_create()
    elif args.operation == "probe-v3-metadata":
        result = probe_v3_metadata(args.project_profile)
    elif args.operation == "probe-v3-authors":
        result = probe_v3_authors()
    elif args.operation == "probe-v3-metadata-bundle":
        result = probe_v3_metadata_bundle(args.project_profile)
    elif args.operation == "create-draft":
        result = create_draft(args.pdf_root, args.project_profile)
    elif args.operation == "resume-upload":
        result = resume_upload(args.item_id, args.pdf_root)
    else:
        result = publish_draft(args.item_id, args.confirm_publish)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        raise SystemExit(130)
