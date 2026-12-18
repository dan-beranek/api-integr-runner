#!/usr/bin/env python3
"""Read-only inventory of DIO-ODI SocioPortal metadata and controlled catalogues.

This command performs GET requests only. It never writes metadata or exposes
contact e-mail addresses or API credentials in its output.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import socioportal_publish as publisher

API_KEY_ENV = "SOCIOPORTAL_API_KEY"
ACRONYM = "DIO-ODI"
SUBMISSION_ID = "1"

ONTOLOGY_FIELDS = (
    "acronym,name,administeredBy,viewingRestriction,summaryOnly,"
    "hasDomain,group,ontologyType,sampleQueries"
)
SUBMISSION_FIELDS = (
    "submissionId,version,URI,versionIRI,status,hasOntologyLanguage,"
    "hasFormalityLevel,hasOntologySyntax,naturalLanguage,isOfType,description,"
    "abstract,homepage,documentation,notes,keywords,hiddenLabel,alternative,"
    "publication,hasLicense,useGuidelines,morePermissions,copyrightHolder,"
    "released,valid,curatedOn,creationDate,modificationDate,hasCreator,"
    "hasContributor,curatedBy,publisher,fundedBy,endorsedBy,translator,audience,"
    "repository,bugDatabase,mailingList,toDoList,award,knownUsage,"
    "designedForOntologyTask,hasDomain,coverage,example,"
    "conformsToKnowledgeRepresentationParadigm,usedOntologyEngineeringMethodology,"
    "usedOntologyEngineeringTool,accrualMethod,accrualPeriodicity,accrualPolicy,"
    "competencyQuestion,wasGeneratedBy,wasInvalidatedBy,pullLocation,isFormatOf,"
    "hasFormat,dataDump,csvDump,uriLookupEndpoint,openSearchDescription,source,"
    "endpoint,includedInDataCatalog,hasPriorVersion,hasPart,ontologyRelatedTo,"
    "similarTo,comesFromTheSameDomain,isAlignedTo,isBackwardCompatibleWith,"
    "isIncompatibleWith,hasDisparateModelling,hasDisjunctionsWith,generalizes,"
    "explanationEvolution,useImports,usedBy,workTranslation,translationOfWork,"
    "hasOntologyRootTerm,uriRegexPattern,preferredNamespaceUri,"
    "preferredNamespacePrefix,exampleIdentifier,keyClasses,metadataVoc,"
    "prefLabelProperty,definitionProperty,synonymProperty,authorProperty,"
    "classType,hierarchyProperty,obsoleteProperty,obsoleteParent,createdProperty,"
    "modifiedProperty,associatedMedia,depiction,logo,submissionStatus"
)
CATALOGUE_QUERY = urlencode({
    "display": "acronym,name,description,parentCategory",
    "page": 1,
    "pagesize": 500,
})


class AuditError(RuntimeError):
    """Raised when a read-only metadata inventory cannot be completed."""


def require_ok(path: str, api_key: str) -> Any:
    status, payload = publisher.api_request("GET", path, api_key)
    if status != 200 or payload is None:
        raise AuditError(f"SocioPortal GET {path.split('?')[0]} returned HTTP {status}.")
    return payload


def collection_items(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict) and isinstance(payload.get("collection"), list):
        return [item for item in payload["collection"] if isinstance(item, dict)]
    return []


def item_identifier(value: Any) -> str | None:
    if isinstance(value, dict):
        for key in ("acronym", "code", "username", "@id", "id"):
            if value.get(key):
                return str(value[key])
    if isinstance(value, str):
        return value
    return None


def simplify_items(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        value = [value] if value is not None else []
    simplified = []
    for item in value:
        if isinstance(item, dict):
            simplified.append({
                key: item.get(key)
                for key in ("acronym", "name", "code", "username", "@id", "id")
                if item.get(key) is not None
            })
        elif item is not None:
            simplified.append({"value": str(item)})
    return simplified


def summarize_record(record: dict[str, Any]) -> dict[str, Any]:
    # Deliberately omit contact, ACLs, credentials, and full administrator records.
    public_fields = (
        "submissionId", "version", "URI", "versionIRI", "status",
        "hasFormalityLevel", "hasOntologySyntax", "isOfType", "description",
        "abstract", "homepage", "documentation", "notes", "keywords",
        "hiddenLabel", "alternative", "publication", "hasLicense",
        "useGuidelines", "morePermissions", "released", "valid", "curatedOn",
        "creationDate", "modificationDate", "audience", "repository",
        "bugDatabase", "mailingList", "toDoList", "award", "knownUsage",
        "designedForOntologyTask", "hasDomain", "coverage", "example",
        "conformsToKnowledgeRepresentationParadigm",
        "usedOntologyEngineeringMethodology", "usedOntologyEngineeringTool",
        "accrualMethod", "accrualPeriodicity", "accrualPolicy",
        "competencyQuestion", "wasGeneratedBy", "wasInvalidatedBy",
        "pullLocation", "isFormatOf", "hasFormat", "dataDump", "csvDump",
        "uriLookupEndpoint", "openSearchDescription", "source", "endpoint",
        "includedInDataCatalog", "hasPriorVersion", "hasPart",
        "ontologyRelatedTo", "similarTo", "comesFromTheSameDomain",
        "isAlignedTo", "isBackwardCompatibleWith", "isIncompatibleWith",
        "hasDisparateModelling", "hasDisjunctionsWith", "generalizes",
        "explanationEvolution", "useImports", "usedBy", "workTranslation",
        "translationOfWork", "hasOntologyRootTerm", "uriRegexPattern",
        "preferredNamespaceUri", "preferredNamespacePrefix",
        "exampleIdentifier", "keyClasses", "metadataVoc",
        "prefLabelProperty", "definitionProperty", "synonymProperty",
        "authorProperty", "classType", "hierarchyProperty", "obsoleteProperty",
        "obsoleteParent", "createdProperty", "modifiedProperty",
        "associatedMedia", "depiction", "logo",
    )
    out = {key: record[key] for key in public_fields if key in record}
    out["contact_present"] = bool(record.get("contact"))
    out["creator_present"] = bool(record.get("hasCreator"))
    out["publisher_present"] = bool(record.get("publisher"))
    out["contributor_present"] = bool(record.get("hasContributor"))
    out["submission_status"] = sorted(publisher.status_codes(record))
    return out


def perform_audit(api_key: str) -> dict[str, Any]:
    ontology_query = urlencode({"display": ONTOLOGY_FIELDS})
    submission_query = urlencode({"display": SUBMISSION_FIELDS})

    ontology = require_ok(f"/ontologies/{ACRONYM}?{ontology_query}", api_key)
    if not publisher.verify_ontology_record(ontology, "danielberanek"):
        raise AuditError("The DIO-ODI record identity or administrator did not match the expected owner.")

    submission = require_ok(
        f"/ontologies/{ACRONYM}/submissions/{SUBMISSION_ID}?{submission_query}",
        api_key,
    )
    if str(submission.get("submissionId", "")) != SUBMISSION_ID:
        raise AuditError("The requested submission ID did not match the returned record.")

    categories_payload = require_ok(f"/categories?{CATALOGUE_QUERY}", api_key)
    groups_payload = require_ok(f"/groups?{CATALOGUE_QUERY}", api_key)

    ontology_summary = {
        key: ontology.get(key)
        for key in ("acronym", "name", "viewingRestriction", "summaryOnly")
        if key in ontology
    }
    ontology_summary["categories"] = simplify_items(ontology.get("hasDomain"))
    ontology_summary["groups"] = simplify_items(ontology.get("group"))
    ontology_summary["ontology_type"] = item_identifier(ontology.get("ontologyType"))
    ontology_summary["sample_queries_present"] = bool(ontology.get("sampleQueries"))
    admins = ontology.get("administeredBy", [])
    if not isinstance(admins, list):
        admins = [admins]
    ontology_summary["administrator_ids"] = [
        item_identifier(admin) for admin in admins if item_identifier(admin)
    ]

    categories = collection_items(categories_payload)
    groups = collection_items(groups_payload)

    return {
        "provider": "socioportal",
        "operation": "inspect_metadata",
        "read_only": True,
        "write_performed": False,
        "ontology": ontology_summary,
        "submission": summarize_record(submission),
        "catalogue": {
            "category_count": len(categories),
            "categories": [
                {key: item.get(key) for key in ("acronym", "name", "description", "parentCategory") if item.get(key) is not None}
                for item in categories
            ],
            "group_count": len(groups),
            "groups": [
                {key: item.get(key) for key in ("acronym", "name", "description") if item.get(key) is not None}
                for item in groups
            ],
        },
    }


def write_summary(result: dict[str, Any]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    ontology = result["ontology"]
    submission = result["submission"]
    catalogue = result["catalogue"]
    lines = [
        "## SocioPortal metadata audit — DIO-ODI",
        "",
        "- Read-only: **yes**",
        "- Existing record: **verified**",
        f"- Existing submission: {submission.get('submissionId')} / v{submission.get('version')}",
        f"- Current processing status: {', '.join(submission.get('submission_status', [])) or 'not supplied'}",
        f"- Existing categories: {len(ontology.get('categories', []))}",
        f"- Available categories inspected: {catalogue['category_count']}",
        f"- Available groups inspected: {catalogue['group_count']}",
        "",
        "### Current metadata presence",
    ]
    populated = sorted(k for k, v in submission.items() if v not in (None, "", [], {}))
    lines.extend(f"- {key}" for key in populated)
    lines.extend(["", "### Available categories"])
    lines.extend(f"- {item.get('acronym')} — {item.get('name')}" for item in catalogue["categories"])
    lines.extend(["", "### Available groups"])
    lines.extend(f"- {item.get('acronym')} — {item.get('name')}" for item in catalogue["groups"])
    with open(summary_path, "a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def main() -> int:
    api_key = os.environ.get(API_KEY_ENV, "").strip()
    if not api_key:
        print(json.dumps({"provider": "socioportal", "status": "API_KEY_ABSENT", "read_only": True}))
        return 2
    try:
        result = perform_audit(api_key)
    except AuditError as exc:
        print(json.dumps({"provider": "socioportal", "status": "AUDIT_FAILED", "read_only": True, "error": str(exc)}))
        return 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    write_summary(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
