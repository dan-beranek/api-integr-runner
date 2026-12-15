# DIO-MF method-resource reuse review

**Status:** read-only semantic review; recommendations are not import authorization.  
**Reviewed:** 2026-12-15.  
**Evidence:** ORKG public API snapshot from workflow [49435970047](https://github.com/dan-beranek/api-integr-runner/actions/runs/49435970047), including resource details and inbound/outbound statement samples. No ORKG writes were performed.

## Findings

All four candidate resources are typed with the generic ORKG class `Method`. Their observed inbound statements use them as objects of method assertions. None of the four resources has an ORKG external URI assigned (`uri: null`). Their reuse is semantically plausible, but their DIO-MF canonical URI must be added to the ORKG resource record as a separate, explicitly authorized update if reuse is approved.

| DIO-MF method | ORKG candidate | Live context | Assessment |
|---|---|---|---|
| Cosine Similarity | `R182151` | Class `Method`; seven inbound statements, including contribution-to-method assertions. No outbound statements in sampled direction. | Strong match. Generic cosine similarity method; no conflicting scope observed. Recommend reuse. |
| Shannon Entropy | `R325619` | Class `Method`; one inbound contribution-to-method assertion. | Strong match. Exact method label and class; recommend reuse. |
| Clustering | `R285709` | Class `Method`; one inbound analysis-to-method assertion. | Plausible match. Generic clustering method; source DIO-MF method is also clustering. Recommend reuse, with broad-scope note retained. |
| Sensitivity Analysis | `R371149` | Class `Method`; two inbound analysis-to-method assertions. Alternative `R583892` had no sampled inbound or outbound statements. | Strongest evidenced candidate. Recommend `R371149`; do not reuse `R583892`. |

## Decision boundary

- These four records can be treated as **recommended reuse candidates** in the proposed import plan.
- They are not yet approved for mutation or import.
- Do not modify their labels, classes, existing statements, or URI fields during this read-only phase.
- If reuse is approved, add each DIO-MF canonical method URI to the selected ORKG resource's URI field, preserving the existing ORKG resource ID and all statements.
- Do not add a second ORKG resource for the same method unless a later identity/scope review establishes that the existing resource is not equivalent.
- The other eight method records remain new-resource candidates, subject to a final duplicate check immediately before import.

## Scope of the review

The observed inbound statements establish that the resources are already used as methods in ORKG. They do not prove that the existing resources carry the DIO-MF-specific definition, formula, considerations, or provenance. Those details remain authoritative in the DIO-MF v0.1.0 method catalogue. Reusing an ORKG method resource therefore means reusing its identity and graph node, not treating its existing statement context as a substitute for the DIO-MF definition.

**No ORKG class, predicate, template, resource, URI, label, or statement was created or modified.**

## RDF identity alignment

The DIO-MF method catalogue now publishes each method as a Schema.org `DefinedTerm` with a stable canonical URI under `https://method.danielberanek.cz/methods/#method-{method-id}`. The proposed DIO-MF `usesMethod` predicate therefore has RDF range `https://schema.org/DefinedTerm`. ORKG's existing generic `Method` class remains the local class used to type the corresponding ORKG resources; the two are aligned through each resource's canonical external URI, not by creating another DIO-MF-specific method class.

The method URIs are already published in the current method catalogue. The custom Metric Specification and predicate URIs are a separate dependency and remain unpublished pending vocabulary PR #49 review and deployment. This distinction does not authorize any ORKG mutation.
