#!/usr/bin/env python3
"""Create and publish the DIO-MF 0.1.0 PDF-only Zenodo preprint.

Uses Charles Tapley Hoyt's zenodo-client. The client currently passes the
access_token as a query parameter; this adapter moves it to the
Authorization: Bearer header recommended by Zenodo.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import sys
from pathlib import Path
from typing import Any

from requests.sessions import Session
from zenodo_client import Creator, Metadata, Zenodo

PREVIOUS_TITLE = (
    "From Metric Values to Configurations: A Multi-Metric Methodology "
    "for Observing Digital Identity Representations"
)
TITLE = (
    "From Metric Values to Configurations: A Multi-Metric Methodology "
    "for Observing Digital Identity Representations within Digital Identity Optimization (DIO)"
)
VERSION = "0.1.0"
EXPECTED_PDF = "DIO-MF-v0.1.0-Full-Text.pdf"
TEMP_PDF_NAME = "DIO-MF-v0.1.0-Full-Text-replacement.pdf"
AUTHOR = "Beránek, Daniel"
ORCID = "0009-0004-0050-0264"
PROJECT_URL = "https://method.danielberanek.cz/"
SOURCE_REPOSITORY_URL = "https://github.com/dan-beranek/dio-measurement-framework"
STRUCTURED_OVERVIEW_URL = "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/"
FULL_TEXT_URL = "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/"
REFERENCE_MODEL_DOI = "10.5281/zenodo.24085589"
USER_AGENT = "DIO-MF Zenodo Publisher/0.1 (+https://method.danielberanek.cz/)"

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
    "digital identity",
    "entity representation",
    "entity resolution",
    "measurement methodology",
    "multi-metric analysis",
    "semantic alignment",
    "knowledge graphs",
    "provenance",
    "temporal validity",
    "measurement validity",
]

REFERENCES = [
    "Brin, S., & Page, L. (1998). The anatomy of a large-scale hypertextual Web search engine. Computer Networks and ISDN Systems, 30(1–7), 107–117. https://doi.org/10.1016/S0169-7552(98)00110-X",
    "Kane, M. T. (2001). Current concerns in validity theory. Journal of Educational Measurement, 38(4), 319–342. https://doi.org/10.1111/j.1745-3984.2001.tb01130.x",
    "Köpcke, H., Thor, A., & Rahm, E. (2010). Evaluation of entity resolution approaches on real-world match problems. Proceedings of the VLDB Endowment, 3(1–2), 484–493. https://doi.org/10.14778/1920841.1920904",
    "Messick, S. (1995). Validity of psychological assessment: Validation of inferences from persons' responses and performances as scientific inquiry into score meaning. American Psychologist, 50(9), 741–749. https://doi.org/10.1037/0003-066X.50.9.741",
    "Page, L., Brin, S., Motwani, R., & Winograd, T. (1999). The PageRank citation ranking: Bringing order to the Web. Stanford InfoLab Technical Report. https://ilpubs.stanford.edu:8090/422/",
    "Shannon, C. E. (1948). A mathematical theory of communication. The Bell System Technical Journal, 27(3), 379–423. https://doi.org/10.1002/j.1538-7305.1948.tb01338.x",
    "Wilkinson, M. D., Dumontier, M., Aalbersberg, I. J. J., et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship. Scientific Data, 3, 160018. https://doi.org/10.1038/sdata.2016.18",
    "Zhelezniak, V., Savkov, A., Shen, A., & Hammerla, N. (2019). Correlation coefficients and semantic textual similarity. In Proceedings of the 2019 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies (pp. 951–962). Association for Computational Linguistics. https://doi.org/10.18653/v1/N19-1100",
    "Beránek, D. (2026). DIO/ODI Reference Model (Version 0.9.0). Zenodo. https://doi.org/10.5281/zenodo.24085589",
]

RELATED_IDENTIFIERS = [
    {"identifier": "10.1016/S0169-7552(98)00110-X", "relation": "cites", "scheme": "doi"},
    {"identifier": "10.1111/j.1745-3984.2001.tb01130.x", "relation": "cites", "scheme": "doi"},
    {"identifier": "10.14778/1920841.1920904", "relation": "cites", "scheme": "doi"},
    {"identifier": "10.1037/0003-066X.50.9.741", "relation": "cites", "scheme": "doi"},
    {"identifier": "https://ilpubs.stanford.edu:8090/422/", "relation": "cites", "scheme": "url"},
    {"identifier": "10.1002/j.1538-7305.1948.tb01338.x", "relation": "cites", "scheme": "doi"},
    {"identifier": "10.1038/sdata.2016.18", "relation": "cites", "scheme": "doi"},
    {"identifier": "10.18653/v1/N19-1100", "relation": "cites", "scheme": "doi"},
    {"identifier": "10.5281/zenodo.24085589", "relation": "isDerivedFrom", "scheme": "doi"},
    {"identifier": PROJECT_URL, "relation": "isDocumentedBy", "scheme": "url"},
    {"identifier": SOURCE_REPOSITORY_URL, "relation": "isSupplementedBy", "scheme": "url"},
    {"identifier": FULL_TEXT_URL, "relation": "isIdenticalTo", "scheme": "url"},
    {"identifier": STRUCTURED_OVERVIEW_URL, "relation": "isSupplementedBy", "scheme": "url"},
]


def build_description() -> str:
    """Return the Zenodo description for the paper-only deposit."""
    return "\n".join(
        [
            f"<p><strong>Abstract.</strong> {html.escape(ABSTRACT)}</p>",
            (
                "<p><strong>Publication scope.</strong> This deposit contains exactly one file: "
                f"<code>{EXPECTED_PDF}</code>, the full-text PDF of DIO-MF preprint version "
                f"{VERSION}. It does not contain the manuscript source, standalone LaTeX, "
                "machine-readable specifications, schemas, website bundle, or supplementary files.</p>"
            ),
            (
                "<p><strong>Software availability and licensing.</strong> The DIO-MF software "
                "implementation, source code, build tooling, automated tests, and source-repository "
                "snapshot are not included in this deposit. The Creative Commons Attribution 4.0 "
                "International (CC BY 4.0) license applies to this scholarly preprint and its "
                "full-text PDF representation only. This record does not grant a software reuse "
                "license. The associated public repository is available at "
                f'<a href="{SOURCE_REPOSITORY_URL}">the DIO-MF source repository</a>; public '
                "accessibility of that repository does not itself grant permission to reuse its "
                "software or build components.</p>"
            ),
            (
                "<p><strong>Related resources.</strong> The "
                '<a href="https://method.danielberanek.cz/">DIO Measurement Methodology website</a> '
                "provides the structured overview and web reading views. The paper builds on the "
                f'<a href="https://doi.org/{REFERENCE_MODEL_DOI}">DIO/ODI Reference Model</a>.</p>'
            ),
        ]
    )


def build_metadata() -> Metadata:
    """Build the exact metadata for the DIO-MF PDF-only preprint."""
    return Metadata(
        title=TITLE,
        upload_type="publication",
        publication_type="preprint",
        description=build_description(),
        creators=[Creator(name=AUTHOR, orcid=ORCID)],
        access_right="open",
        language="eng",
        version=VERSION,
        license="cc-by-4.0",
        keywords=KEYWORDS,
    )


def build_metadata_payload() -> dict[str, Any]:
    """Build the complete Zenodo API payload, including bibliography and relations."""
    metadata = build_metadata().model_dump(exclude_none=True)
    metadata["references"] = REFERENCES
    metadata["related_identifiers"] = RELATED_IDENTIFIERS
    return {"metadata": metadata}


def prepare_request_kwargs(kwargs: dict[str, Any]) -> dict[str, Any]:
    """Move the access_token query parameter into a Bearer authorization header."""
    prepared = dict(kwargs)
    params = prepared.get("params")
    token = None
    if isinstance(params, dict):
        params = dict(params)
        token = params.pop("access_token", None)
        if params:
            prepared["params"] = params
        else:
            prepared.pop("params", None)

    if token:
        headers = dict(prepared.get("headers") or {})
        headers["Authorization"] = f"Bearer {token}"
        prepared["headers"] = headers
    return prepared


def build_bearer_headers(token: str, headers: dict[str, str] | None = None) -> dict[str, str]:
    """Build request headers with an explicit Zenodo Bearer token."""
    if not token:
        raise ValueError("A Zenodo API token is required for authenticated writes.")
    result = dict(headers or {})
    result["Authorization"] = f"Bearer {token}"
    return result


def install_bearer_auth_adapter() -> None:
    """Adapt zenodo-client requests to Zenodo's recommended Bearer-header auth."""
    original_request = Session.request
    if getattr(original_request, "_zenodo_bearer_auth_adapter", False):
        return

    def request_with_bearer(self, method, url, **kwargs):
        return original_request(
            self, method, url, **prepare_request_kwargs(kwargs)
        )

    request_with_bearer._zenodo_bearer_auth_adapter = True
    Session.request = request_with_bearer


def find_pdf(root: Path) -> Path:
    """Find exactly one expected PDF in a downloaded workflow artifact."""
    if root.is_file():
        candidates = [root] if root.name == EXPECTED_PDF else []
    elif root.is_dir():
        candidates = sorted(root.rglob(EXPECTED_PDF))
    else:
        candidates = []

    if len(candidates) != 1:
        raise ValueError(
            f"Expected exactly one {EXPECTED_PDF} below {root}; found {len(candidates)}."
        )
    if candidates[0].stat().st_size == 0:
        raise ValueError(f"The PDF is empty: {candidates[0]}")
    return candidates[0]


def validate_deposition(
    deposition: dict[str, Any],
    *,
    require_complete_metadata: bool = True,
    allowed_titles: tuple[str, ...] | None = None,
    allowed_file_names: tuple[str, ...] | None = None,
) -> None:
    """Reject any draft that is not the exact approved PDF-only CC BY deposit."""
    metadata = deposition.get("metadata") or {}
    expected_metadata = {
        "upload_type": "publication",
        "publication_type": "preprint",
        "version": VERSION,
        "license": "cc-by-4.0",
        "access_right": "open",
    }
    mismatches = [
        f"{key}: expected {expected!r}, received {metadata.get(key)!r}"
        for key, expected in expected_metadata.items()
        if metadata.get(key) != expected
    ]
    accepted_titles = allowed_titles if allowed_titles is not None else (TITLE,)
    if metadata.get("title") not in accepted_titles:
        mismatches.append(
            f"title: expected one of {accepted_titles!r}, received {metadata.get('title')!r}"
        )
    if require_complete_metadata:
        if metadata.get("references") != REFERENCES:
            mismatches.append("references: bibliography does not match the approved nine-item list")
        actual_relations = metadata.get("related_identifiers")

        def relation_pairs(items):
            if not isinstance(items, list):
                return None
            try:
                return sorted((item["identifier"], item["relation"]) for item in items)
            except (KeyError, TypeError):
                return None

        if relation_pairs(actual_relations) != relation_pairs(RELATED_IDENTIFIERS):
            mismatches.append("related_identifiers: relation set does not match the approved list")
    if mismatches:
        raise ValueError(
            "Zenodo draft metadata does not match the approved scope: " + "; ".join(mismatches)
        )
    if deposition.get("submitted") is True:
        raise ValueError("The supplied Zenodo deposition is already published.")

    files = deposition.get("files")
    if not isinstance(files, list):
        raise ValueError("Zenodo did not return a file list for this deposition.")
    names = []
    for item in files:
        if not isinstance(item, dict):
            names.append(None)
            continue
        names.append(item.get("key") or item.get("filename") or item.get("name"))
    if allowed_file_names is None:
        if len(files) != 1 or names != [EXPECTED_PDF]:
            raise ValueError(
                f"Deposit must contain exactly {EXPECTED_PDF}; received {names!r}."
            )
    else:
        if (
            len(files) > len(allowed_file_names)
            or any(name not in allowed_file_names for name in names)
            or len(names) != len(set(names))
        ):
            raise ValueError(
                "Deposit is outside the permitted PDF replacement transition: "
                f"received {names!r}."
            )


def _file_name(file_record: dict[str, Any]) -> str | None:
    return (
        file_record.get("key")
        or file_record.get("filename")
        or file_record.get("name")
    )


def _file_id(file_record: dict[str, Any]) -> str:
    file_id = file_record.get("id")
    if not file_id:
        raise ValueError("Zenodo did not return a file ID needed for a safe replacement.")
    return str(file_id)


def _file_matches_local_pdf(file_record: dict[str, Any], pdf_size: int, pdf_md5: str) -> bool:
    remote_size = file_record.get("filesize") or file_record.get("size")
    remote_checksum = file_record.get("checksum")
    if remote_size is None or remote_checksum is None:
        return False
    checksum = str(remote_checksum).removeprefix("md5:").lower()
    return int(remote_size) == pdf_size and checksum == pdf_md5


def _upload_expected_pdf(draft_id: str, pdf_path: Path) -> dict[str, Any]:
    """Upload the replacement directly under its final filename.

    Zenodo's supported deposition-file API creates files with POST and the
    multipart form field `name`; no rename request is required.
    """
    url = f"https://zenodo.org/api/deposit/depositions/{draft_id}/files"
    headers = build_bearer_headers(_token(), {"User-Agent": USER_AGENT})
    with pdf_path.open("rb") as handle:
        response = Session().post(
            url,
            data={"name": EXPECTED_PDF},
            files={"file": (EXPECTED_PDF, handle, "application/pdf")},
            headers=headers,
            timeout=(15, 120),
        )
    response.raise_for_status()
    try:
        uploaded = response.json()
    except ValueError:
        uploaded = {}
    uploaded_name = _file_name(uploaded) if isinstance(uploaded, dict) else None
    if uploaded_name not in (None, EXPECTED_PDF):
        raise ValueError(
            f"Zenodo uploaded an unexpected filename: {uploaded_name!r}."
        )
    return uploaded


def _delete_deposition_file(draft_id: str, file_id: str) -> None:
    """Delete one file from an unpublished Zenodo deposition."""
    url = f"https://zenodo.org/api/deposit/depositions/{draft_id}/files/{file_id}"
    response = Session().delete(
        url,
        headers=build_bearer_headers(_token(), {"User-Agent": USER_AGENT}),
        timeout=30,
    )
    response.raise_for_status()


def replace_draft_pdf(
    client: Zenodo,
    draft_id: str,
    current: dict[str, Any],
    pdf_path: Path,
    pdf_md5: str,
) -> None:
    """Replace the draft PDF using only supported create/delete operations.

    The draft is unpublished. Any existing expected or temporary replacement
    file is removed, then the rebuilt PDF is uploaded directly under its final
    filename. If upload fails after deletion, a retry sees an empty file list
    and safely uploads the file again. If a previous run left the temporary
    filename behind, that file is removed as part of the same recovery path.
    """
    files = current.get("files") or []
    expected = [item for item in files if _file_name(item) == EXPECTED_PDF]
    temporary = [item for item in files if _file_name(item) == TEMP_PDF_NAME]

    if (
        len(files) == 1
        and len(expected) == 1
        and not temporary
        and _file_matches_local_pdf(expected[0], pdf_path.stat().st_size, pdf_md5)
    ):
        return

    # validate_deposition has already constrained the file list to these names.
    # Delete all old candidates before uploading the correctly named new PDF.
    for item in files:
        _delete_deposition_file(draft_id, _file_id(item))

    _upload_expected_pdf(draft_id, pdf_path)

    refreshed = client._get_deposition(draft_id).json()
    validate_deposition(
        refreshed,
        require_complete_metadata=False,
        allowed_titles=(TITLE, PREVIOUS_TITLE),
    )
    remote_file = refreshed["files"][0]
    if not _file_matches_local_pdf(remote_file, pdf_path.stat().st_size, pdf_md5):
        raise ValueError(
            "Zenodo's newly uploaded PDF does not match the rebuilt artifact."
        )


def _token() -> str:
    token = os.environ.get("ZENODO_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("ZENODO_API_TOKEN is not configured in api-integr-runner.")
    return token


def _client() -> Zenodo:
    install_bearer_auth_adapter()
    return Zenodo(access_token=_token(), sandbox=False)


def _doi(deposition: dict[str, Any]) -> str | None:
    metadata = deposition.get("metadata") or {}
    reserved = metadata.get("prereserve_doi") or {}
    return reserved.get("doi") or metadata.get("doi") or deposition.get("doi")


def _write_summary(heading: str, values: dict[str, Any], note: str) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    lines = [f"### {heading}", ""]
    lines.extend(f"- **{key}:** {value!r}" for key, value in values.items() if value is not None)
    lines.extend(["", note, ""])
    with Path(summary_path).open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines))


def create_draft(pdf_root: Path, source_ref: str) -> dict[str, Any]:
    """Create a non-public Zenodo draft containing exactly one PDF."""
    pdf_path = find_pdf(pdf_root)
    client = _client()
    response = client.create(
        data=build_metadata(),
        paths=[pdf_path],
        publish=False,
    )
    draft_id = str(response.json()["id"])
    deposition = client._get_deposition(draft_id).json()
    validate_deposition(deposition)

    result = {
        "operation": "create_draft",
        "draft_id": draft_id,
        "doi": _doi(deposition),
        "file": EXPECTED_PDF,
        "license": "cc-by-4.0",
        "source_ref": source_ref,
    }
    _write_summary(
        "Zenodo draft created — not published",
        result,
        "Review the draft in Zenodo. Publication is a separate manual workflow operation.",
    )
    return result


def update_draft(draft_id: str, pdf_root: Path) -> dict[str, Any]:
    """Update an existing draft's PDF and complete bibliography/relationships."""
    pdf_path = find_pdf(pdf_root)
    pdf_bytes = pdf_path.read_bytes()
    pdf_sha256 = hashlib.sha256(pdf_bytes).hexdigest()
    pdf_md5 = hashlib.md5(pdf_bytes).hexdigest()

    client = _client()
    current = client._get_deposition(draft_id).json()
    validate_deposition(
        current,
        require_complete_metadata=False,
        allowed_titles=(TITLE, PREVIOUS_TITLE),
        allowed_file_names=(EXPECTED_PDF, TEMP_PDF_NAME),
    )

    # Keep the current PDF until a temporary replacement is safely uploaded.
    replace_draft_pdf(client, draft_id, current, pdf_path, pdf_md5)

    response = Session().put(
        f"{client.depositions_base}/{draft_id}",
        json=build_metadata_payload(),
        timeout=30,
        headers=build_bearer_headers(
            _token(),
            {
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
            },
        ),
    )
    response.raise_for_status()

    # Re-read the deposit from Zenodo, then validate the exact metadata and
    # one-file scope rather than relying only on the PUT response.
    final = client._get_deposition(draft_id).json()
    validate_deposition(final)

    remote_file = final["files"][0]
    if not _file_matches_local_pdf(remote_file, len(pdf_bytes), pdf_md5):
        raise ValueError(
            "Zenodo PDF size or checksum does not match the rebuilt artifact."
        )

    result = {
        "operation": "update_draft",
        "draft_id": str(draft_id),
        "doi": _doi(final),
        "references": len(REFERENCES),
        "related_identifiers": len(RELATED_IDENTIFIERS),
        "file": EXPECTED_PDF,
        "file_size": len(pdf_bytes),
        "file_sha256": pdf_sha256,
        "license": "cc-by-4.0",
        "status": "draft updated — not published",
    }
    _write_summary(
        "Zenodo draft PDF and metadata updated — not published",
        result,
        "The PDF was replaced in the existing draft; bibliographic references and related identifiers were verified. Publication remains a separate manual operation.",
    )
    return result


def publish_draft(draft_id: str, confirm_publish: bool) -> dict[str, Any]:
    """Validate and publish a reviewed, exact-scope Zenodo draft."""
    if not confirm_publish:
        raise ValueError("Publishing requires the explicit --confirm-publish flag.")

    client = _client()
    deposition = client._get_deposition(draft_id).json()
    validate_deposition(deposition)

    response = client.publish(draft_id)
    published = response.json()
    result = {
        "operation": "publish_draft",
        "draft_id": draft_id,
        "doi": _doi(published) or _doi(deposition),
        "file": EXPECTED_PDF,
        "license": "cc-by-4.0",
        "status": published.get("status") or published.get("state") or "publish accepted",
    }
    _write_summary(
        "Zenodo preprint publication requested",
        result,
        "Zenodo accepted the publish action. Verify the public record and DOI in Zenodo before updating the DIO-MF website manifest.",
    )
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="operation", required=True)

    draft_parser = subparsers.add_parser("create-draft")
    draft_parser.add_argument("--pdf-root", type=Path, required=True)
    draft_parser.add_argument("--source-ref", required=True)

    update_parser = subparsers.add_parser("update-draft")
    update_parser.add_argument("--draft-id", required=True)
    update_parser.add_argument("--pdf-root", type=Path, required=True)

    publish_parser = subparsers.add_parser("publish-draft")
    publish_parser.add_argument("--draft-id", required=True)
    publish_parser.add_argument("--confirm-publish", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.operation == "create-draft":
        result = create_draft(args.pdf_root, args.source_ref)
    elif args.operation == "update-draft":
        result = update_draft(args.draft_id, args.pdf_root)
    else:
        result = publish_draft(args.draft_id, args.confirm_publish)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        raise SystemExit(130)
