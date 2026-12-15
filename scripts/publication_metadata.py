"""Shared manifest-derived metadata for Zenodo and Figshare paper deposits."""

from __future__ import annotations

import html
import json
import os
from pathlib import Path
from typing import Any


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
TEST_FIXTURE = REPOSITORY_ROOT / "tests" / "fixtures" / "publication-metadata-dio-mf.json"
ARTIFACT_BUNDLE = Path("preprint-artifact") / "publication-metadata.json"


def load_publication_bundle(
    path: str | Path | None = None,
    *,
    expected_provider: str | None = None,
) -> dict[str, Any]:
    """Load and validate the metadata bundle exported by the DIO-MF build."""
    if path is None:
        configured = os.environ.get("PUBLICATION_METADATA_PATH")
        candidate = Path(configured) if configured else ARTIFACT_BUNDLE
    else:
        candidate = Path(path)
    if not candidate.is_file():
        raise FileNotFoundError(f"Publication metadata bundle not found: {candidate}")
    bundle = json.loads(candidate.read_text(encoding="utf-8"))
    validate_publication_bundle(bundle, expected_provider=expected_provider)
    return bundle


def validate_publication_bundle(
    bundle: dict[str, Any],
    *,
    expected_provider: str | None = None,
) -> None:
    if not isinstance(bundle, dict) or bundle.get("schema_version") != "1.0.0":
        raise ValueError("Unsupported publication metadata bundle schema.")
    required = ("publication_id", "version", "title", "abstract", "authors", "pdf",
                "license", "deposit", "keywords", "keyword_profile", "references",
                "related_identifiers", "urls", "figshare", "rights_review")
    missing = [key for key in required if key not in bundle]
    if missing:
        raise ValueError(f"Publication metadata bundle is missing fields: {', '.join(missing)}.")
    for key in ("publication_id", "version", "title", "abstract"):
        if not isinstance(bundle[key], str) or not bundle[key].strip():
            raise ValueError(f"Publication metadata field {key!r} must be a non-empty string.")
    authors = bundle["authors"]
    if not isinstance(authors, list) or not authors:
        raise ValueError("Publication metadata must contain at least one author.")
    for author in authors:
        if (
            not isinstance(author, dict)
            or not author.get("name")
            or not author.get("citation_name")
            or not author.get("orcid")
            or not author.get("affiliation")
        ):
            raise ValueError("Every publication author must have a display name, citation name, ORCID, and affiliation.")
    filename = (bundle.get("pdf") or {}).get("filename")
    if not isinstance(filename, str) or not filename.lower().endswith(".pdf"):
        raise ValueError("Publication metadata must identify a PDF artifact.")
    keywords = bundle["keywords"]
    if not isinstance(keywords, list) or not keywords or any(
        not isinstance(value, str) or not value.strip() for value in keywords
    ):
        raise ValueError("Publication keywords must be a non-empty string array.")
    if len({value.casefold() for value in keywords}) != len(keywords):
        raise ValueError("Publication keywords contain duplicates.")
    # No arbitrary keyword-count ceiling is applied here. Provider-specific
    # constraints must be declared and validated in that provider's adapter.
    if not isinstance(bundle["references"], list) or not bundle["references"]:
        raise ValueError("Publication bibliography must be a non-empty array.")
    if not isinstance(bundle["related_identifiers"], list):
        raise ValueError("Related identifiers must be an array.")
    for item in bundle["related_identifiers"]:
        if not isinstance(item, dict) or not item.get("identifier") or not item.get("relation"):
            raise ValueError("Every related identifier needs an identifier and relation.")
    profile = bundle["keyword_profile"]
    if not profile.get("id") or not profile.get("registry_version") or not profile.get("registry_sha256"):
        raise ValueError("Keyword profile provenance is incomplete.")
    rights_review = bundle["rights_review"]
    provider = rights_review.get("deposit_provider")
    if provider not in {"zenodo", "figshare"}:
        raise ValueError("Publication metadata names an unsupported deposit provider.")
    if expected_provider is not None and provider != expected_provider:
        raise ValueError(
            f"Publication metadata bundle is not approved for the {expected_provider} adapter."
        )
    if (
        not rights_review.get("target_id")
        or rights_review.get("status") != "approved"
        or not isinstance(rights_review.get("required_assets"), list)
        or not rights_review["required_assets"]
    ):
        raise ValueError("The selected deposit provider has no explicitly approved Rights Review target.")
    if not bundle["license"].get("identifier") or not bundle["license"].get("url"):
        raise ValueError("Publication license metadata is incomplete.")
    urls = bundle["urls"]
    for key in ("project", "repository", "overview", "full_text"):
        if not urls.get(key):
            raise ValueError(f"Publication URL {key!r} is missing.")
    limit = (bundle.get("figshare") or {}).get("related_materials_linkout_limit")
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("Figshare related-material linkout limit must be a positive integer.")


def figshare_authors(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    """Project manifest authors into Figshare V3's verified person-author fields.

    The current V3 person-author projection is intentionally limited to the name,
    ORCID and person type covered by the existing read-back probe. Affiliation is
    preserved in the item description instead of sending an unverified author key.
    """
    return [
        {
            "name": str(author["name"]),
            "orcid_id": str(author["orcid"]),
            "type": 1,
        }
        for author in bundle["authors"]
    ]


def zenodo_related_identifiers(bundle: dict[str, Any]) -> list[dict[str, str]]:
    """Convert manifest relationship records to Zenodo's related_identifiers schema."""
    result = []
    for item in bundle["related_identifiers"]:
        identifier_type = str(item.get("identifier_type") or "").casefold()
        scheme = "doi" if identifier_type == "doi" or (
            not identifier_type and str(item["identifier"]).startswith("10.")
        ) else "url"
        result.append({
            "identifier": str(item["identifier"]),
            "relation": str(item["relation"]),
            "scheme": scheme,
        })
    return result


def figshare_related_materials(bundle: dict[str, Any]) -> list[dict[str, Any]]:
    """Select the declared maximum of high-value Figshare linkouts.

    Bibliographic citations remain in the full description. Related Materials
    is reserved for the cross-deposit DOI, conceptual foundation, project,
    source repository, and canonical full-text representation.
    """
    candidates: list[dict[str, str]] = []
    if bundle.get("zenodo_doi"):
        candidates.append({
            "title": f"{bundle['title']} — canonical Zenodo record",
            "identifier": str(bundle["zenodo_doi"]),
            "identifier_type": "DOI",
            "relation": "IsIdenticalTo",
        })
    labels = {
        "isderivedfrom": "Conceptual foundation",
        "isdocumentedby": "Project documentation",
        "issupplementedby": "Source repository",
        "isidenticalto": "Full-text representation",
    }
    identifiers = bundle["related_identifiers"]
    priority = ("isDerivedFrom", "isDocumentedBy", "isSupplementedBy", "isIdenticalTo")
    for relation in priority:
        matches = [
            item for item in identifiers
            if str(item["relation"]).casefold() == relation.casefold()
        ]
        # Prefer the first explicitly ordered target for each relation type.
        # This keeps the Figshare linkout selection deterministic and prevents
        # lower-priority supplemental views from displacing the full text.
        if relation == "isSupplementedBy":
            matches = matches[:1]
        for item in matches[:1]:
            identifier_type = str(item.get("identifier_type") or "").upper()
            if not identifier_type:
                identifier_type = "DOI" if str(item["identifier"]).startswith("10.") else "URL"
            candidates.append({
                "title": labels[relation.casefold()],
                "identifier": str(item["identifier"]),
                "identifier_type": identifier_type,
                "relation": str(item["relation"]),
            })
    limit = bundle["figshare"]["related_materials_linkout_limit"]
    selected: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for item in candidates:
        key = (item["identifier"], item["relation"].casefold())
        if key in seen:
            continue
        seen.add(key)
        selected.append({**item, "is_linkout": True})
        if len(selected) >= limit:
            break
    return selected


def _reference_model(bundle: dict[str, Any]) -> dict[str, Any] | None:
    return next(
        (item for item in bundle["related_identifiers"]
         if str(item.get("relation", "")).casefold() == "isderivedfrom"),
        None,
    )


def build_zenodo_description(bundle: dict[str, Any]) -> str:
    abstract = html.escape(bundle["abstract"])
    filename = html.escape(bundle["pdf"]["filename"])
    version = html.escape(bundle["version"])
    repository = html.escape(bundle["urls"]["repository"], quote=True)
    project = html.escape(bundle["urls"]["project"], quote=True)
    foundation = _reference_model(bundle)
    license_name = html.escape(bundle["license"].get("name") or bundle["license"]["identifier"])
    license_identifier = html.escape(bundle["license"]["identifier"])
    foundation_html = ""
    if foundation:
        foundation_url = str(foundation["identifier"])
        if str(foundation.get("identifier_type", "")).casefold() == "doi" or foundation_url.startswith("10."):
            foundation_url = "https://doi.org/" + foundation_url.removeprefix("https://doi.org/")
        foundation_html = (
            f' The paper builds on <a href="{html.escape(foundation_url, quote=True)}">'
            f'{html.escape(str(foundation.get("title") or "its declared conceptual foundation"))}</a>.'
        )
    return "\n".join([
        f"<p><strong>Abstract.</strong> {abstract}</p>",
        (
            "<p><strong>Publication scope.</strong> This deposit contains exactly one file: "
            f"<code>{filename}</code>, the full-text PDF of this preprint, version {version}. "
            "It does not contain manuscript source, standalone LaTeX, software source code, "
            "build tooling, or supplementary files.</p>"
        ),
        (
            "<p><strong>Software availability and licensing.</strong> "
            f"{license_name} ({license_identifier}) applies to the scholarly preprint and its full-text representation "
            "as identified in the publication manifest. It does not grant a software reuse "
            f'license. The associated source repository is available at <a href="{repository}">'
            "the project repository</a>.</p>"
        ),
        (
            f'<p><strong>Related resources.</strong> The <a href="{project}">project website</a> '
            f"provides the structured overview and web reading views.{foundation_html}</p>"
        ),
    ])


def build_figshare_description(bundle: dict[str, Any]) -> str:
    abstract = html.escape(bundle["abstract"])
    filename = html.escape(bundle["pdf"]["filename"])
    version = html.escape(bundle["version"])
    archive = bundle.get("zenodo_doi")
    archive_html = ""
    if archive:
        archive_url = "https://doi.org/" + str(archive).removeprefix("https://doi.org/")
        archive_html = (
            "<p><strong>Canonical archival version:</strong> The canonical archival "
            f'version is deposited in <a href="{html.escape(archive_url, quote=True)}">'
            f"{html.escape(str(archive))}</a>.</p>"
        )
    reference_html = "<ol>" + "".join(
        f"<li>{html.escape(str(reference))}</li>" for reference in bundle["references"]
    ) + "</ol>"
    repository = html.escape(bundle["urls"]["repository"], quote=True)
    project = html.escape(bundle["urls"]["project"], quote=True)
    license_name = html.escape(bundle["license"].get("name") or bundle["license"]["identifier"])
    license_identifier = html.escape(bundle["license"]["identifier"])
    author_affiliations = "<p><strong>Author affiliations.</strong></p><ul>" + "".join(
        f"<li>{html.escape(str(author['name']))}: {html.escape(str(author['affiliation']))}</li>"
        for author in bundle["authors"]
    ) + "</ul>"
    return "\n".join([
        f"<p><strong>Abstract.</strong> {abstract}</p>",
        author_affiliations,
        archive_html,
        (
            "<p><strong>Publication scope:</strong> This item contains exactly one file, "
            f"<code>{filename}</code>, the full-text PDF of this preprint, version {version}. "
            "It excludes source code, standalone LaTeX, machine-readable specifications, "
            "schemas, website bundles, and supplementary files.</p>"
        ),
        (
            "<p><strong>Licensing:</strong> "
            f"{license_name} ({license_identifier}) applies to the scholarly preprint and its full-text representation, "
            "not to software source code or build tooling. This record does not grant a software reuse license. "
            f'<a href="{html.escape(bundle["license"]["url"], quote=True)}">License terms</a>. '
            f'<a href="{repository}">Source repository</a>.</p>'
        ),
        f"<p><strong>References.</strong></p>{reference_html}",
        f'<p><strong>Project:</strong> <a href="{project}">{project}</a></p>',
    ])


def default_publication_bundle() -> dict[str, Any]:
    return load_publication_bundle()
