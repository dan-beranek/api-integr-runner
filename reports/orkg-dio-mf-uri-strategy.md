# DIO-MF canonical URI strategy for ORKG projection

**Status:** metric and method identifiers are published; no ORKG writes.

## 1. Version-pinned metric specifications

The initial DIO-MF v0.1.0 release commit (`03f20fe5c7134b239a028db68aa83cc9f251b4b9`) predates the JSON-first publishing architecture. It contains no `data/metrics/*.json` files and must not be used as the source permalink for individual metric specifications.

The canonical JSON source files were introduced in commit:

`558f8d76614641589ae791d9dda5a83b2ce8ed5b`

This commit's tree was checked directly. It contains all twelve individual metric JSON files under `data/metrics/`. Each proposed ORKG Metric Specification resource therefore uses a commit-pinned permalink to the corresponding source file:

`https://github.com/dan-beranek/dio-measurement-framework/blob/558f8d76614641589ae791d9dda5a83b2ce8ed5b/data/metrics/{slug}.json`

This is an immutable source-snapshot permalink, not a claim that the JSON-first data files were included in the original v0.1.0 release archive. The JSON catalogue declares schema version 1.0.0; this is distinct from the DIO-MF framework release version. The import plan records the correction explicitly.

Source commit: https://github.com/dan-beranek/dio-measurement-framework/commit/558f8d76614641589ae791d9dda5a83b2ce8ed5b

## 2. Method resources: stable identifiers published

The 12 method records remain in the aggregate canonical catalogue `data/methods.json`. PR [#48](https://github.com/dan-beranek/dio-measurement-framework/pull/48) was merged and the GitHub Pages deployment completed successfully.

Each method now has a deterministic HTML fragment identifier and a matching JSON-LD `DefinedTerm` identifier in both English and Czech catalogue views. Canonical URI pattern:

`https://method.danielberanek.cz/methods/#method-{method-id}`

The machine-readable ORKG import plan records all 12 individual method URIs. The import preview validates that each URI matches its stable method ID and that all 12 are unique.

## 3. Import impact

- Metric Specification resources: 12 proposed nodes, each with a unique immutable permalink to the actual JSON-first source snapshot.
- Method resources: 12 method specifications have unique canonical URIs.
- Four existing ORKG Method resources remain context-reviewed reuse candidates pending final semantic approval: Cosine Similarity `R182151`, Shannon Entropy `R325619`, Clustering `R285709`, Sensitivity Analysis `R371149`.
- Additional duplicate candidates for Euclidean Distance, Eigenvector Centrality, and Personalized PageRank are being resolved by record-level review.
- Metric class and custom predicates remain unresolved and uncreated.
- No ORKG writes have been performed.

## 2. DIO-MF vocabulary term namespace

The Metric Specification class and its four custom predicates use the dedicated DIO-MF application vocabulary namespace:

`https://method.danielberanek.cz/dio-mf/`

The term definitions are prepared in [DIO-MF vocabulary PR #49](https://github.com/dan-beranek/dio-measurement-framework/pull/49). The PR remains a draft, so these term URIs are proposed and are not yet published or verified:

- `https://method.danielberanek.cz/dio-mf/#MetricSpecification`
- `https://method.danielberanek.cz/dio-mf/#hasMetricSpecification`
- `https://method.danielberanek.cz/dio-mf/#hasSpecificationStatus`
- `https://method.danielberanek.cz/dio-mf/#usesMethod`
- `https://method.danielberanek.cz/dio-mf/#relatedMetric`

The canonical DIO/ODI concept vocabulary remains separate at `vocab.danielberanek.cz`. Method instances continue to use their existing stable identifiers under `/methods/#method-{method-id}`, represented as Schema.org `DefinedTerm` resources. In ORKG, those method resources are typed with the existing generic `Method` class.

**Write gate:** no ORKG class or predicate creation until PR #49 is reviewed, merged, deployed, and the HTTPS vocabulary page plus Turtle and JSON-LD serializations are verified at the canonical endpoint.
