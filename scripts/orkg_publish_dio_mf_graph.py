#!/usr/bin/env python3
"""Idempotently extend ORKG with the DIO-MF metric specification graph.

Pull-request runs are read-only. Production writes require --write and are
triggered only after a reviewed change reaches the main branch, or explicitly
through workflow_dispatch with write=true.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlencode

import orkg_publish_manifest_dataset as common

ORKG_BASE = common.ORKG_BASE.rstrip("/")
SOURCE_REPOSITORY = "dan-beranek/dio-measurement-framework"
SOURCE_COMMIT = "4ce97b93df727e95aa44f843b8d4ef18656b2e20"
SOURCE_BASE = f"https://github.com/{SOURCE_REPOSITORY}/blob/{SOURCE_COMMIT}"
METHOD_CATALOGUE_URI = f"{SOURCE_BASE}/data/methods.json"
PARENT_RESOURCE_ID = "R2003156"
PARENT_RESOURCE_LABEL = "DIO Measurement Methodology (DIO-MF), version 0.1.0"
PAPER_ID = "R2003153"
CONCEPT_DOI = "10.5281/zenodo.25141903"
VERSION_DOI = "10.5281/zenodo.25141904"
PAPER_MEDIA_TYPE = "application/vnd.orkg.paper.v2+json"

# Reuse decisions from the reviewed ORKG graph mapping. No existing resource
# labels, classes or canonical URIs are rewritten by this importer.
REUSED_METHODS = {
    "cosine-similarity": {
        "id": "R182151",
        "label": "Cosine similarity",
        "required_class": "Method",
    },
    "shannon-entropy": {
        "id": "R325619",
        "label": "Shannon Entropy",
        "required_class": "Method",
    },
    "eigenvector-centrality": {
        "id": "R691945",
        "label": "Eigenvector centrality measurements",
        "required_class": "Method",
    },
    "personalized-pagerank": {
        "id": "R205032",
        "label": "Personalized PageRank",
        "required_class": None,
    },
    "clustering": {
        "id": "R285709",
        "label": "clustering",
        "required_class": "Method",
    },
    "sensitivity-analysis": {
        "id": "R371149",
        "label": "sensitivity analysis",
        "required_class": "Method",
    },
}

# Distinguish the DIO-MF vector-space operation from unrelated Euclidean
# distance resources in GIS and quantity-kind branches of ORKG.
RESOURCE_LABEL_OVERRIDES = {
    "euclidean-distance": "Euclidean Distance (Vector Space)",
}

METHOD_CLASS_ID = "Method"
BUILTIN_PREDICATES = {
    "identifier": "P37134",
    "description": "description",
    "url": "url",
}
EXPECTED_CUSTOM_TERMS = {
    "MetricSpecification",
    "hasMetricSpecification",
    "hasSpecificationStatus",
    "usesMethod",
    "relatedMetric",
}
EXPECTED_DOIS = {CONCEPT_DOI, VERSION_DOI}
ALLOWED_PAPER_PUBLICATION_URLS = {
    f"https://doi.org/{CONCEPT_DOI}",
    "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/",
    "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/",
}


def fail(message: str) -> None:
    raise common.SafeFailure(message)


def request_headers(token: str | None) -> dict[str, str]:
    if token:
        return common.api_headers(token)
    return {"Accept": "application/json"}


def get_json(token: str | None, url: str) -> dict:
    return common.get_json(url, headers=request_headers(token))


def page_items(payload: dict, context: str) -> list[dict]:
    return common.page_content(payload, context)


def find_by_label(
    token: str | None,
    endpoint: str,
    label: str,
) -> list[dict]:
    query = urlencode({
        "q": label,
        "exact": "true",
        "page": 0,
        "size": 100,
    })
    result = get_json(token, f"{ORKG_BASE}/api/{endpoint}?{query}")
    return [
        item for item in page_items(result, f"ORKG {endpoint} lookup")
        if item.get("label") == label
    ]


def find_by_uri(
    token: str | None,
    endpoint: str,
    uri: str,
) -> list[dict]:
    query = urlencode({"uri": uri, "page": 0, "size": 100})
    result = get_json(token, f"{ORKG_BASE}/api/{endpoint}?{query}")
    return [
        item for item in page_items(result, f"ORKG {endpoint} URI lookup")
        if item.get("uri") == uri
    ]


def get_entity(token: str | None, endpoint: str, entity_id: str) -> dict:
    return get_json(token, f"{ORKG_BASE}/api/{endpoint}/{entity_id}")


def metric_source_uri(metric: dict) -> str:
    return f"{SOURCE_BASE}/data/metrics/{metric['slug']}.json"


def metric_page_url(metric: dict) -> str:
    return f"https://method.danielberanek.cz/metrics/{metric['slug']}/"


def method_page_url(method: dict) -> str:
    return f"https://method.danielberanek.cz/methods/#method-{method['id']}"


def load_and_validate_source(source_root: Path) -> dict:
    metrics_dir = source_root / "data" / "metrics"
    metrics = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(metrics_dir.glob("*.json"))
    ]
    catalogue = json.loads(
        (source_root / "data" / "metrics.json").read_text(encoding="utf-8")
    )
    method_catalogue = json.loads(
        (source_root / "data" / "methods.json").read_text(encoding="utf-8")
    )
    vocabulary = json.loads(
        (source_root / "data" / "dio-mf-vocabulary.json").read_text(encoding="utf-8")
    )

    methods = method_catalogue.get("methods")
    catalogue_metrics = catalogue.get("metrics")
    terms = vocabulary.get("terms")
    if not isinstance(methods, list) or not isinstance(catalogue_metrics, list):
        fail("DIO-MF canonical catalogues do not contain the expected arrays.")
    if not isinstance(terms, list):
        fail("DIO-MF application vocabulary does not contain a terms array.")
    if len(metrics) != 12 or len(methods) != 12 or len(catalogue_metrics) != 12:
        fail(
            "Expected 12 individual metric specifications and 12 method records; "
            f"found {len(metrics)}, {len(methods)} and {len(catalogue_metrics)}."
        )

    metric_ids = [item.get("id") for item in metrics]
    catalogue_ids = [item.get("id") for item in catalogue_metrics]
    method_ids = [item.get("id") for item in methods]
    if (
        len(metric_ids) != len(set(metric_ids))
        or len(method_ids) != len(set(method_ids))
        or set(metric_ids) != set(catalogue_ids)
    ):
        fail("Metric or method identifiers are duplicated or inconsistent across catalogues.")
    if not all(isinstance(value, str) and value for value in metric_ids + method_ids):
        fail("A DIO-MF metric or method record has a missing identifier.")

    term_ids = {item.get("id") for item in terms}
    if term_ids != EXPECTED_CUSTOM_TERMS or len(terms) != len(EXPECTED_CUSTOM_TERMS):
        fail("DIO-MF application vocabulary differs from its five published terms.")
    if vocabulary.get("namespace") != "https://method.danielberanek.cz/dio-mf/":
        fail("DIO-MF application vocabulary namespace changed unexpectedly.")
    term_by_id = {item["id"]: item for item in terms}

    statuses = set(term_by_id["hasSpecificationStatus"].get("allowed_values", []))
    metric_id_set = set(metric_ids)
    method_id_set = set(method_ids)
    relation_pairs = []
    method_associations = []
    for metric in metrics:
        metric_id = metric["id"]
        if metric.get("status") not in statuses:
            fail(f"Metric {metric_id} has a status outside the published vocabulary.")
        if not isinstance(metric.get("summary"), str) or not metric["summary"]:
            fail(f"Metric {metric_id} has no summary.")
        if not set(metric.get("methods", [])).issubset(method_id_set):
            fail(f"Metric {metric_id} references a method absent from methods.json.")
        related = metric.get("related_metrics", [])
        if not set(related).issubset(metric_id_set):
            fail(f"Metric {metric_id} references an unknown related metric.")
        if metric_id in related:
            fail(f"Metric {metric_id} declares a self-relation.")
        relation_pairs.extend((metric_id, target) for target in related)
        method_associations.extend((metric_id, method_id) for method_id in metric["methods"])

    if len(relation_pairs) != 44 or len(relation_pairs) != len(set(relation_pairs)):
        fail(
            "Expected 44 unique, directed, non-self related-metric assertions; "
            f"found {len(relation_pairs)}."
        )

    return {
        "metrics": metrics,
        "methods": methods,
        "vocabulary": vocabulary,
        "terms": term_by_id,
        "relation_pairs": relation_pairs,
        "method_associations": method_associations,
        "metric_catalogue_version": catalogue.get("schema_version"),
        "method_catalogue_version": method_catalogue.get("schema_version"),
        "vocabulary_version": vocabulary.get("vocabulary_version"),
    }


def ensure_vocabulary_entity(
    token: str | None,
    endpoint: str,
    prefix: str,
    term: dict,
    write: bool,
) -> tuple[str | None, bool]:
    label = term["label"]
    uri = "https://method.danielberanek.cz/dio-mf/#" + term["id"]
    label_matches = find_by_label(token, endpoint, label)
    uri_matches = find_by_uri(token, endpoint, uri)
    if len(label_matches) > 1 or len(uri_matches) > 1:
        fail(f"Multiple ORKG {endpoint} entries conflict with DIO-MF term {term['id']}.")
    if label_matches or uri_matches:
        if not label_matches or not uri_matches:
            fail(
                f"ORKG {endpoint} entry for {term['id']} has a label/URI mismatch; "
                "manual identity resolution is required."
            )
        item = label_matches[0]
        if (
            item.get("id") != uri_matches[0].get("id")
            or item.get("uri") != uri
            or item.get("label") != label
        ):
            fail(f"ORKG {endpoint} identity for DIO-MF term {term['id']} is conflicting.")
        entity_id = item.get("id")
        if not isinstance(entity_id, str) or not entity_id.startswith(prefix):
            fail(f"ORKG {endpoint} entry for {term['id']} has no valid identifier.")
        return entity_id, False

    if not write:
        return None, False
    entity_id = common.post_entity(
        token,
        endpoint,
        {"label": label, "uri": uri},
        prefix,
        f"ORKG DIO-MF {endpoint} creation",
    )
    created = get_entity(token, endpoint, entity_id)
    if (
        created.get("id") != entity_id
        or created.get("label") != label
        or created.get("uri") != uri
    ):
        fail(f"New ORKG {endpoint} entry {entity_id} failed read-back verification.")
    return entity_id, True


def resolve_vocabulary(token: str | None, source: dict, write: bool) -> tuple[dict, dict]:
    terms = source["terms"]
    class_id, class_created = ensure_vocabulary_entity(
        token, "classes", "C", terms["MetricSpecification"], write
    )
    predicate_ids = {}
    created = {"class": class_created, "predicates": {}}
    for term_id in (
        "hasMetricSpecification",
        "hasSpecificationStatus",
        "usesMethod",
        "relatedMetric",
    ):
        entity_id, was_created = ensure_vocabulary_entity(
            token, "predicates", "P", terms[term_id], write
        )
        predicate_ids[term_id] = entity_id
        created["predicates"][term_id] = was_created
    return {
        "metric_specification_class": class_id,
        "predicates": predicate_ids,
    }, created


def resolve_parent_and_paper(token: str | None) -> dict:
    parent = get_entity(token, "resources", PARENT_RESOURCE_ID)
    if (
        parent.get("id") != PARENT_RESOURCE_ID
        or parent.get("label") != PARENT_RESOURCE_LABEL
    ):
        fail("ORKG DIO-MF parent methodology resource no longer matches its approved identity.")
    if parent.get("modifiable") is False:
        fail("ORKG DIO-MF parent methodology resource is not modifiable.")

    paper_headers = request_headers(token)
    paper_headers["Accept"] = PAPER_MEDIA_TYPE
    paper = common.get_json(
        f"{ORKG_BASE}/api/papers/{PAPER_ID}",
        headers=paper_headers,
    )
    identifiers = paper.get("identifiers") or {}
    dois = identifiers.get("doi") or []
    publication_info = paper.get("publication_info") or {}
    if paper.get("id") != PAPER_ID:
        fail("ORKG DIO-MF Paper identifier does not match the approved record.")
    actual_publication_url = publication_info.get("url")
    if actual_publication_url not in ALLOWED_PAPER_PUBLICATION_URLS:
        fail(
            "ORKG Paper has an unrecognized publication URL; refusing to overwrite or "
            f"reclassify it ({actual_publication_url!r})."
        )
    if not EXPECTED_DOIS.issubset(set(dois)):
        fail("ORKG DIO-MF Paper is missing the Zenodo Concept or Version DOI.")
    return {
        "parent_resource": {"id": PARENT_RESOURCE_ID, "label": parent["label"]},
        "paper": {
            "id": PAPER_ID,
            "concept_doi": CONCEPT_DOI,
            "version_doi": VERSION_DOI,
            "concept_doi_identifier_verified": True,
            "publication_info_url_preserved": actual_publication_url,
        },
    }


def resolve_builtins(token: str | None) -> dict:
    method_class = get_entity(token, "classes", METHOD_CLASS_ID)
    if method_class.get("id") != METHOD_CLASS_ID or method_class.get("label") != "Method":
        fail("ORKG built-in Method class is unavailable or has changed.")
    for predicate_id in BUILTIN_PREDICATES.values():
        predicate = get_entity(token, "predicates", predicate_id)
        if predicate.get("id") != predicate_id:
            fail(f"ORKG standard predicate {predicate_id} is unavailable.")
    return {
        "method_class": METHOD_CLASS_ID,
        "predicates": dict(BUILTIN_PREDICATES),
    }


def resolve_method_resource(
    token: str | None,
    method: dict,
    write: bool,
) -> tuple[str | None, bool, bool]:
    method_id = method["id"]
    if method_id in REUSED_METHODS:
        mapping = REUSED_METHODS[method_id]
        resource = get_entity(token, "resources", mapping["id"])
        if resource.get("id") != mapping["id"] or resource.get("label") != mapping["label"]:
            fail(
                f"Reviewed ORKG method resource {mapping['id']} no longer matches "
                f"the approved mapping for {method_id}."
            )
        if (
            mapping["required_class"]
            and mapping["required_class"] not in (resource.get("classes") or [])
        ):
            fail(f"Reviewed ORKG method resource {mapping['id']} lost its Method class.")
        if resource.get("modifiable") is False:
            fail(f"Reviewed ORKG method resource {mapping['id']} is not modifiable.")
        return mapping["id"], False, True

    uri = method_page_url(method)
    label = RESOURCE_LABEL_OVERRIDES.get(method_id, method["name"])
    uri_matches = find_by_uri(token, "resources", uri)
    label_matches = find_by_label(token, "resources", label)
    if len(uri_matches) > 1 or len(label_matches) > 1:
        fail(f"Multiple ORKG resources conflict with DIO-MF method {method_id}.")
    if uri_matches:
        resource = uri_matches[0]
        if (
            resource.get("id") != label_matches[0].get("id") if label_matches else True
        ):
            fail(f"ORKG method URI {uri} is associated with a different label or identity.")
        if resource.get("label") != label or METHOD_CLASS_ID not in (resource.get("classes") or []):
            fail(f"ORKG method URI {uri} has a conflicting label or class.")
        return resource["id"], False, False
    if label_matches:
        fail(
            f"ORKG already has a resource labelled {label!r} without the canonical DIO-MF "
            "method URI; manual identity resolution is required."
        )
    if not write:
        return None, False, False

    resource_id = common.post_entity(
        token,
        "resources",
        {"label": label, "classes": [METHOD_CLASS_ID], "uri": uri},
        "R",
        "ORKG DIO-MF method resource creation",
    )
    resource = get_entity(token, "resources", resource_id)
    if (
        resource.get("id") != resource_id
        or resource.get("label") != label
        or resource.get("uri") != uri
        or METHOD_CLASS_ID not in (resource.get("classes") or [])
    ):
        fail(f"New ORKG method resource {resource_id} failed read-back verification.")
    return resource_id, True, False


def resource_has_class(resource: dict, class_id: str | None) -> bool:
    """Check ORKG class membership by identifier, never by display label."""
    return bool(class_id) and class_id in (resource.get("classes") or [])


def resolve_metric_resource(
    token: str | None,
    metric: dict,
    metric_class_id: str | None,
    write: bool,
) -> tuple[str | None, bool]:
    uri = metric_source_uri(metric)
    label = metric["name"]
    uri_matches = find_by_uri(token, "resources", uri)
    label_matches = find_by_label(token, "resources", label)
    if len(uri_matches) > 1 or len(label_matches) > 1:
        fail(f"Multiple ORKG resources conflict with metric specification {metric['id']}.")
    if uri_matches:
        resource = uri_matches[0]
        if (
            resource.get("id") != label_matches[0].get("id") if label_matches else True
        ):
            fail(f"ORKG metric source URI {uri} is associated with a different identity.")
        if (
            resource.get("label") != label
            or not resource_has_class(resource, metric_class_id)
        ):
            fail(f"ORKG metric resource {resource.get('id')} has a conflicting class or label.")
        return resource["id"], False
    if label_matches:
        fail(
            f"ORKG already has a resource labelled {label!r} without the immutable DIO-MF "
            "source URI; manual identity resolution is required."
        )
    if not write:
        return None, False
    if not metric_class_id:
        fail("Metric Specification class ID is missing in write mode.")

    resource_id = common.post_entity(
        token,
        "resources",
        {"label": label, "classes": [metric_class_id], "uri": uri},
        "R",
        "ORKG DIO-MF metric specification creation",
    )
    resource = get_entity(token, "resources", resource_id)
    if (
        resource.get("id") != resource_id
        or resource.get("label") != label
        or resource.get("uri") != uri
        or metric_class_id not in (resource.get("classes") or [])
    ):
        fail(f"New ORKG metric resource {resource_id} failed read-back verification.")
    return resource_id, True


def select_canonical_literal_statement(
    statements: list[dict],
    value: str,
    datatype: str,
) -> tuple[dict | None, int]:
    """Reuse an existing subject/predicate literal assertion before literal search.

    The literal search endpoint may not return a literal created by an earlier
    interrupted import immediately. Checking the already-linked objects first
    prevents a recovery run from creating a second literal and a redundant
    statement for the same subject, predicate, label and datatype.
    """
    matches = []
    for statement in statements:
        obj = statement.get("object") or {}
        if obj.get("label") != value or obj.get("datatype") != datatype:
            continue
        statement_id = statement.get("id")
        literal_id = obj.get("id")
        if (
            not isinstance(statement_id, str)
            or not statement_id.startswith("S")
            or not statement_id[1:].isdigit()
        ):
            raise common.SafeFailure(
                "An existing matching ORKG literal statement has no valid numeric ID."
            )
        if (
            not isinstance(literal_id, str)
            or not literal_id.startswith("L")
            or not literal_id[1:].isdigit()
        ):
            raise common.SafeFailure(
                "An existing matching ORKG literal object has no valid numeric ID."
            )
        matches.append(statement)

    if not matches:
        return None, 0
    matches.sort(key=lambda item: int(item["id"][1:]))
    return matches[0], len(matches) - 1


def add_literal_statement(
    token: str,
    subject_id: str,
    predicate_id: str,
    value: str,
    datatype: str,
    summary: dict,
) -> str:
    existing_statements = common.get_statements(
        token,
        subject_id=subject_id,
        predicate_id=predicate_id,
    )
    existing_match, duplicate_count = select_canonical_literal_statement(
        existing_statements,
        value,
        datatype,
    )
    if existing_match is not None:
        statement_id = existing_match["id"]
        literal_id = existing_match["object"]["id"]
        common.verify_statement(
            token, statement_id, subject_id, predicate_id, literal_id
        )
        summary["literal_statements_reused"] += 1
        summary["duplicate_literal_statements_detected"] += duplicate_count
        summary["statements_verified"] += 1
        if duplicate_count:
            print(
                f"EXISTING_DUPLICATE_LITERAL_STATEMENTS: {subject_id} "
                f"--{predicate_id}--> {value!r} "
                f"({duplicate_count} redundant statement(s); reusing {statement_id})"
            )
        return statement_id

    literal_id, literal_created = common.ensure_literal(token, value, datatype)
    statement_id, statement_created = common.ensure_statement(
        token, subject_id, predicate_id, literal_id
    )
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, literal_id
    )
    summary["literals_created"] += int(literal_created)
    summary["statements_created"] += int(statement_created)
    summary["statements_verified"] += 1
    return statement_id


def add_resource_statement(
    token: str,
    subject_id: str,
    predicate_id: str,
    object_id: str,
    summary: dict,
) -> str:
    statement_id, statement_created = common.ensure_statement(
        token, subject_id, predicate_id, object_id
    )
    common.verify_statement(
        token, statement_id, subject_id, predicate_id, object_id
    )
    summary["statements_created"] += int(statement_created)
    summary["statements_verified"] += 1
    return statement_id


def execute(source: dict, write: bool) -> dict:
    token = common.obtain_token() if write else None
    anchors = resolve_parent_and_paper(token)
    builtins = resolve_builtins(token)
    vocabulary, vocabulary_created = resolve_vocabulary(token, source, write)

    metrics_by_id = {item["id"]: item for item in source["metrics"]}
    metric_ids: dict[str, str | None] = {}
    metric_created: dict[str, bool] = {}
    for metric in source["metrics"]:
        resource_id, created = resolve_metric_resource(
            token,
            metric,
            vocabulary["metric_specification_class"],
            write,
        )
        metric_ids[metric["id"]] = resource_id
        metric_created[metric["id"]] = created

    method_ids: dict[str, str | None] = {}
    method_created: dict[str, bool] = {}
    method_reused: dict[str, bool] = {}
    for method in source["methods"]:
        resource_id, created, reused = resolve_method_resource(token, method, write)
        method_ids[method["id"]] = resource_id
        method_created[method["id"]] = created
        method_reused[method["id"]] = reused

    report = {
        "schema": "dio-orkg-metric-graph-import-result/0.1.0",
        "mode": "written_and_readback_verified" if write else "read_only_preflight",
        "source": {
            "repository": SOURCE_REPOSITORY,
            "commit": SOURCE_COMMIT,
            "metric_catalogue_version": source["metric_catalogue_version"],
            "method_catalogue_version": source["method_catalogue_version"],
            "application_vocabulary_version": source["vocabulary_version"],
        },
        "anchors": anchors,
        "vocabulary": vocabulary,
        "vocabulary_created": vocabulary_created,
        "metrics": [],
        "methods": [],
        "summary": {
            "metric_count": len(source["metrics"]),
            "method_count": len(source["methods"]),
            "directed_related_metric_assertions": len(source["relation_pairs"]),
            "method_usage_assertions": len(source["method_associations"]),
            "metric_specifications_created": sum(metric_created.values()),
            "methods_created": sum(method_created.values()),
            "methods_reused": sum(method_reused.values()),
            "literals_created": 0,
            "literal_statements_reused": 0,
            "duplicate_literal_statements_detected": 0,
            "statements_created": 0,
            "statements_verified": 0,
        },
    }

    if not write:
        report["planned_operations"] = {
            "classes_to_create": int(vocabulary["metric_specification_class"] is None),
            "predicates_to_create": sum(
                value is None for value in vocabulary["predicates"].values()
            ),
            "metric_resources_to_create": sum(value is None for value in metric_ids.values()),
            "method_resources_to_create": sum(value is None for value in method_ids.values()),
            "parent_metric_links": len(source["metrics"]),
            "status_literals": len(source["metrics"]),
            "identifier_literals": len(source["metrics"]) + len(source["methods"]),
            "description_literals": len(source["metrics"]) + sum(
                1 for method in source["methods"] if method["id"] not in REUSED_METHODS
            ),
            "url_literals": len(source["metrics"]) + 2 * len(source["methods"]),
            "uses_method_links": len(source["method_associations"]),
            "related_metric_links": len(source["relation_pairs"]),
        }
        report["metrics"] = [
            {
                "metric_id": metric["id"],
                "label": metric["name"],
                "source_uri": metric_source_uri(metric),
                "page_url": metric_page_url(metric),
                "orkg_resource_id": metric_ids[metric["id"]],
                "method_ids": metric["methods"],
                "related_metric_ids": metric["related_metrics"],
            }
            for metric in source["metrics"]
        ]
        report["methods"] = [
            {
                "method_id": method["id"],
                "label": RESOURCE_LABEL_OVERRIDES.get(method["id"], method["name"]),
                "orkg_resource_id": method_ids[method["id"]],
                "reuse_existing_resource": method_reused[method["id"]],
                "canonical_uri": method_page_url(method),
            }
            for method in source["methods"]
        ]
        return report

    if not vocabulary["metric_specification_class"] or any(
        not value for value in vocabulary["predicates"].values()
    ):
        fail("DIO-MF class or predicate IDs are incomplete after write preflight.")
    if any(not value for value in metric_ids.values()) or any(
        not value for value in method_ids.values()
    ):
        fail("Not all DIO-MF metric and method resource IDs were resolved.")

    summary = report["summary"]
    for metric in source["metrics"]:
        metric_id = metric["id"]
        subject_id = metric_ids[metric_id]
        assert subject_id is not None
        links = {
            "parent": add_resource_statement(
                token, PARENT_RESOURCE_ID,
                vocabulary["predicates"]["hasMetricSpecification"],
                subject_id, summary,
            ),
            "identifier": add_literal_statement(
                token, subject_id, builtins["predicates"]["identifier"],
                metric_id, "xsd:string", summary,
            ),
            "description": add_literal_statement(
                token, subject_id, builtins["predicates"]["description"],
                metric["summary"], "xsd:string", summary,
            ),
            "status": add_literal_statement(
                token, subject_id, vocabulary["predicates"]["hasSpecificationStatus"],
                metric["status"], "xsd:string", summary,
            ),
            "page_url": add_literal_statement(
                token, subject_id, builtins["predicates"]["url"],
                metric_page_url(metric), "xsd:anyURI", summary,
            ),
        }
        method_links = []
        for method_id in metric["methods"]:
            target_id = method_ids[method_id]
            assert target_id is not None
            statement_id = add_resource_statement(
                token, subject_id, vocabulary["predicates"]["usesMethod"],
                target_id, summary,
            )
            method_links.append({
                "method_id": method_id,
                "resource_id": target_id,
                "statement_id": statement_id,
            })
        related_links = []
        for related_id in metric["related_metrics"]:
            target_id = metric_ids[related_id]
            assert target_id is not None
            statement_id = add_resource_statement(
                token, subject_id, vocabulary["predicates"]["relatedMetric"],
                target_id, summary,
            )
            related_links.append({
                "metric_id": related_id,
                "resource_id": target_id,
                "statement_id": statement_id,
            })
        report["metrics"].append({
            "metric_id": metric_id,
            "label": metric["name"],
            "source_uri": metric_source_uri(metric),
            "page_url": metric_page_url(metric),
            "orkg_resource_id": subject_id,
            "created": metric_created[metric_id],
            "status": metric["status"],
            "literal_statement_ids": links,
            "method_links": method_links,
            "related_metric_links": related_links,
        })

    for method in source["methods"]:
        method_id = method["id"]
        subject_id = method_ids[method_id]
        assert subject_id is not None
        links = {
            "identifier": add_literal_statement(
                token, subject_id, builtins["predicates"]["identifier"],
                method_id, "xsd:string", summary,
            ),
            "page_url": add_literal_statement(
                token, subject_id, builtins["predicates"]["url"],
                method_page_url(method), "xsd:anyURI", summary,
            ),
            "catalogue_url": add_literal_statement(
                token, subject_id, builtins["predicates"]["url"],
                METHOD_CATALOGUE_URI, "xsd:anyURI", summary,
            ),
        }
        if not method_reused[method_id]:
            links["description"] = add_literal_statement(
                token, subject_id, builtins["predicates"]["description"],
                method["description"], "xsd:string", summary,
            )
        report["methods"].append({
            "method_id": method_id,
            "label": RESOURCE_LABEL_OVERRIDES.get(method_id, method["name"]),
            "orkg_resource_id": subject_id,
            "created": method_created[method_id],
            "reused_existing_resource": method_reused[method_id],
            "canonical_uri": method_page_url(method),
            "literal_statement_ids": links,
        })

    if (
        len(report["metrics"]) != 12
        or len(report["methods"]) != 12
        or sum(len(item["related_metric_links"]) for item in report["metrics"]) != 44
        or sum(len(item["method_links"]) for item in report["metrics"])
        != len(source["method_associations"])
    ):
        fail("Final DIO-MF graph mapping does not match the pinned source catalogue.")
    report["summary"]["graph_readback"] = "verified"
    report["summary"]["parent_metric_links"] = len(source["metrics"])
    report["summary"]["related_metric_links"] = len(source["relation_pairs"])
    report["summary"]["method_usage_links"] = len(source["method_associations"])
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=Path("dio-measurement-framework"))
    parser.add_argument("--output", type=Path, default=Path("artifacts/orkg-dio-mf-import-result.json"))
    parser.add_argument(
        "--write",
        action="store_true",
        help="Create missing DIO-MF ORKG vocabulary, resources and graph statements.",
    )
    args = parser.parse_args()
    source = load_and_validate_source(args.source_root)
    report = execute(source, write=args.write)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report.get("summary", {}), ensure_ascii=False, indent=2))
    print(f"REPORT: {args.output}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except common.SafeFailure as exc:
        print(f"SAFE_FAILURE: {exc}", file=sys.stderr)
        raise SystemExit(2)
