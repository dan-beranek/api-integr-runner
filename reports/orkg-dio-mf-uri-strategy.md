# DIO-MF canonical URI strategy for ORKG projection

**Status:** metric and method identifiers are published; no ORKG writes.

## 1. Version-pinned metric specifications

The DIO-MF repository publishes release `v0.1.0`. The tag resolves to immutable Git commit:

`03f20fe5c7134b239a028db68aa83cc9f251b4b9`

The 12 metric specifications each have a separate canonical JSON source file under `data/metrics/`. Each v0.1.0 metric specification uses a unique, dereferenceable, commit-pinned GitHub permalink as its ORKG resource URI:

`https://github.com/dan-beranek/dio-measurement-framework/blob/03f20fe5c7134b239a028db68aa83cc9f251b4b9/data/metrics/{slug}.json`

This identifies the versioned specification source, not empirical validation of the metric.

Release evidence: https://github.com/dan-beranek/dio-measurement-framework/releases/tag/v0.1.0

## 2. Method resources: stable identifiers published

The 12 method records remain in the aggregate canonical catalogue `data/methods.json`. PR [#48](https://github.com/dan-beranek/dio-measurement-framework/pull/48) was merged and the GitHub Pages deployment completed successfully.

Each method now has a deterministic HTML fragment identifier and a matching JSON-LD `DefinedTerm` identifier in both English and Czech catalogue views. Canonical URI pattern:

`https://method.danielberanek.cz/methods/#method-{method-id}`

The machine-readable ORKG import plan now records all 12 individual method URIs. The import preview validates that each URI matches its stable method ID and that all 12 are unique.

## 3. Import impact

- Metric Specification resources: 12 proposed nodes, each with a unique immutable v0.1.0 source URI.
- Method resources: 12 method specifications now have unique canonical URIs.
- Four existing ORKG Method resources remain context-reviewed reuse candidates pending final semantic approval: Cosine Similarity `R182151`, Shannon Entropy `R325619`, Clustering `R285709`, Sensitivity Analysis `R371149`.
- Remaining method resources may be considered for creation only after deduplication and schema approval.
- Metric class and custom predicates remain unresolved and uncreated.
- No ORKG writes have been performed.
