#!/usr/bin/env python3
"""Build a non-writing ORKG import preview from the reviewed DIO-MF plan.

This module deliberately has no ORKG client, credentials, or write operations.
It is a transaction-plan validator, not a publisher.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


class PlanError(ValueError):
    pass


def build_preview(plan: dict[str, Any]) -> dict[str, Any]:
    if plan.get("schema") != "orkg-dio-mf-import-plan/0.1.0":
        raise PlanError("Unsupported import-plan schema.")
    if plan.get("status") != "proposed_not_written_to_orkg":
        raise PlanError("Import plan must remain explicitly marked as not written to ORKG.")

    requirements = plan.get("schema_requirements") or {}
    metric_class = requirements.get("resource_class") or {}
    method_class = requirements.get("method_class") or {}
    component_predicate = requirements.get("component_predicate") or {}
    method_predicate = requirements.get("method_predicate") or {}

    if metric_class.get("label") != "Metric Specification" or metric_class.get("orkg_id"):
        raise PlanError("Metric Specification class must remain unresolved in preview.")
    if method_class.get("orkg_id") != "Method":
        raise PlanError("Expected reuse of the existing ORKG Method class.")
    if component_predicate.get("label") != "has metric specification" or component_predicate.get("orkg_id"):
        raise PlanError("The has metric specification predicate must remain unresolved.")
    if method_predicate.get("label") != "uses method" or method_predicate.get("orkg_id"):
        raise PlanError("The uses method predicate must remain unresolved.")

    namespace = "https://method.danielberanek.cz/dio-mf/"
    expected_term_uris = {
        "resource_class": namespace + "#MetricSpecification",
        "component_predicate": namespace + "#hasMetricSpecification",
        "status_predicate": namespace + "#hasSpecificationStatus",
        "method_predicate": namespace + "#usesMethod",
        "related_metric_predicate": namespace + "#relatedMetric",
    }
    for key, expected_uri in expected_term_uris.items():
        if (requirements.get(key) or {}).get("external_uri") != expected_uri:
            raise PlanError(f"Expected canonical external RDF URI for {key}.")
    if method_predicate.get("range") != "schema:DefinedTerm" or method_predicate.get("orkg_range_class") != "Method":
        raise PlanError("uses method must map schema:DefinedTerm to the existing ORKG Method class.")
    if metric_class.get("external_uri_namespace") != namespace:
        raise PlanError("Metric Specification must use the dedicated method.danielberanek.cz namespace.")

    metrics = plan.get("metric_resources")
    methods = plan.get("method_resources")
    edges = plan.get("edges") or {}
    if not isinstance(metrics, list) or len(metrics) != 12:
        raise PlanError("Expected exactly 12 metric specifications.")
    if not isinstance(methods, list) or len(methods) != 12:
        raise PlanError("Expected exactly 12 method specifications.")

    metric_ids = {item.get("source_id") for item in metrics}
    method_ids = {item.get("source_id") for item in methods}
    if None in metric_ids or len(metric_ids) != 12:
        raise PlanError("Metric source IDs must be present and unique.")
    if None in method_ids or len(method_ids) != 12:
        raise PlanError("Method source IDs must be present and unique.")

    source_commit = "558f8d76614641589ae791d9dda5a83b2ce8ed5b"
    for metric in metrics:
        slug = (metric.get("properties") or {}).get("slug")
        expected_uri = (
            f"https://github.com/dan-beranek/dio-measurement-framework/"
            f"blob/{source_commit}/data/metrics/{slug}.json"
        )
        if not slug or metric.get("source_uri") != expected_uri or metric.get("canonical_uri") != expected_uri:
            raise PlanError("Metric source URI must resolve to its JSON-first source file at the verified immutable commit.")

    template = (((plan.get("schema_assessment") or {}).get("template_proposal")) or {})
    if template.get("target_class") != "Metric Specification":
        raise PlanError("Metric Specification template proposal must target the proposed Metric Specification class.")
    property_map = {x.get("label"): x for x in template.get("properties", [])}
    required_mapping = {
        "Metric identifier": "P37134",
        "Summary": "description",
    }
    for label, predicate_id in required_mapping.items():
        item = property_map.get(label) or {}
        if item.get("predicate_candidate_id") != predicate_id or item.get("predicate_resolution") != "validated_reuse_candidate":
            raise PlanError(f"Expected validated predicate mapping for {label}.")
    if template.get("writes_performed") is not False:
        raise PlanError("Schema template proposal must remain non-writing.")

    methodology_edges = edges.get("methodology_to_metric") or {}
    metric_method_edges = edges.get("metric_to_method") or {}
    cross_edges = edges.get("cross_metric") or []
    if methodology_edges.get("count") != 12:
        raise PlanError("Expected 12 methodology-to-metric relations.")
    if metric_method_edges.get("count") != 21:
        raise PlanError("Expected 21 metric-to-method relations.")
    if len(cross_edges) != 44:
        raise PlanError("Expected 44 catalogue-declared cross-metric relations.")

    for edge in cross_edges:
        if edge.get("source_metric_id") not in metric_ids or edge.get("target_metric_id") not in metric_ids:
            raise PlanError("Cross-metric edge references an unknown metric ID.")
        if edge.get("causal") is not False:
            raise PlanError("Cross-metric relations must remain explicitly non-causal.")

    for metric in metrics:
        if metric.get("orkg_resource_id") is not None:
            raise PlanError("No new metric ORKG IDs may be preassigned.")
    for method in methods:
        if method.get("class_id") != "Method":
            raise PlanError("Every method must use the existing ORKG Method class.")
        expected_uri = f"https://method.danielberanek.cz/methods/#method-{method.get('source_id')}"
        if method.get("canonical_uri") != expected_uri:
            raise PlanError("Every method must use its published stable catalogue URI.")
        if method.get("canonical_uri_status") != "published_stable_method_identifier":
            raise PlanError("Method canonical URI status must confirm the published identifier.")
        if method.get("orkg_resource_id") and method.get("context_review", {}).get("status") != "context_reviewed_reuse_candidate":
            raise PlanError("Only context-reviewed method candidates may carry a candidate ORKG ID.")

    return {
        "schema": "orkg-dio-mf-import-preview/0.1.0",
        "mode": "dry_run_only",
        "orkg_writes_performed": False,
        "authorization_to_publish": False,
        "blocked_on": [
            "approval and creation of Metric Specification class",
            "approval and creation of has metric specification predicate",
            "approval and creation of has specification status predicate",
            "approval and creation of uses method predicate",
            "approval and creation of related metric predicate",
            "final semantic approval of method reuse and duplicate candidates",
            "final review of ORKG template field mapping",
            "publish and verify stable DIO-MF RDF term URIs for the custom class and predicates",
        ],
        "schema_api_contract": {
            "documentation_version": (((plan.get("schema_assessment") or {}).get("orkg_api_contract") or {}).get("documentation_version")),
            "external_term_uri_gate": (((plan.get("schema_assessment") or {}).get("orkg_api_contract") or {}).get("external_term_uri_gate") or {}),
            "writes_performed": False,
        },
        "metric_template_projection": {
            "target_class": template.get("target_class"),
            "properties": [
                {
                    "label": item.get("label"),
                    "source": item.get("source"),
                    "predicate_candidate_id": item.get("predicate_candidate_id"),
                    "predicate_label": item.get("predicate_label"),
                    "range_class": item.get("range_class"),
                    "value_shape": item.get("value_shape"),
                    "min_count": item.get("min_count"),
                    "max_count": item.get("max_count"),
                }
                for item in template.get("properties", [])
            ],
            "canonical_json_remains_authoritative": True,
            "writes_performed": False,
        },
        "summary": {
            "metric_specifications": len(metrics),
            "method_specifications": len(methods),
            "existing_method_reuse_candidates": sum(bool(m.get("orkg_resource_id")) for m in methods),
            "new_method_resources": sum(not bool(m.get("orkg_resource_id")) for m in methods),
            "method_class_assignments_required": sum(bool(m.get("class_assignment_required")) for m in methods),
            "method_uri_assignments_required": sum(bool(m.get("uri_assignment_required")) for m in methods),
            "methodology_to_metric_edges": methodology_edges["count"],
            "metric_to_method_edges": metric_method_edges["count"],
            "cross_metric_edges": len(cross_edges),
            "cmpa_is_separate_component": bool((plan.get("cmpa") or {}).get("separate_component", True)),
        },
        "resource_actions": {
            "metric_specifications": [
                {
                    "source_id": m["source_id"],
                    "label": m["label"],
                    "action": "create_after_schema_approval",
                    "class_id": None,
                    "orkg_resource_id": None,
                    "source_uri": m.get("source_uri"),
                    "canonical_uri": m.get("canonical_uri"),
                } for m in metrics
            ],
            "methods": [
                {
                    "source_id": m["source_id"],
                    "label": m["label"],
                    "action": (
                        "reuse_candidate_pending_final_approval"
                        if m.get("orkg_resource_id")
                        else "create_after_dedup_and_schema_approval"
                    ),
                    "class_id": "Method",
                    "class_assignment_required": bool(m.get("class_assignment_required", False)),
                    "uri_assignment_required": bool(m.get("uri_assignment_required", False)),
                    "candidate_orkg_resource_id": m.get("orkg_resource_id"),
                    "source_uri": m.get("source_uri"),
                    "canonical_uri": m.get("canonical_uri"),
                } for m in methods
            ],
        },
        "relation_actions": {
            "methodology_to_metric": {
                "predicate": "has metric specification",
                "predicate_id": None,
                "count": methodology_edges["count"],
                "source": "R2003156",
            },
            "metric_to_method": {
                "predicate": "uses method",
                "predicate_id": None,
                "count": metric_method_edges["count"],
            },
            "cross_metric": {
                "predicate": "related metric",
                "predicate_id": None,
                "count": len(cross_edges),
                "semantics": "catalogue-declared, directed, non-causal",
                "assertions": cross_edges,
            },
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        default="reports/orkg-dio-mf-import-plan.json",
        help="Reviewed machine-readable import plan.",
    )
    parser.add_argument("--output", help="Optional path for the preview JSON.")
    args = parser.parse_args()

    plan = json.loads(Path(args.input).read_text(encoding="utf-8"))
    preview = build_preview(plan)
    rendered = json.dumps(preview, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
