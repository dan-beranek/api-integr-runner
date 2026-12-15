# DIO-MF canonical URI strategy for ORKG projection

**Status:** proposal; no ORKG writes and no DIO-MF source-repository changes.

## 1. Version-pinned metric specifications

The DIO-MF repository publishes release `v0.1.0`. The tag currently resolves to immutable Git commit:

`03f20fe5c7134b239a028db68aa83cc9f251b4b9`

The 12 metric specifications each have a separate canonical JSON source file under `data/metrics/`. Therefore each v0.1.0 metric specification can use a unique, dereferenceable, commit-pinned GitHub permalink as its ORKG resource URI:

`https://github.com/dan-beranek/dio-measurement-framework/blob/03f20fe5c7134b239a028db68aa83cc9f251b4b9/data/metrics/{slug}.json`

This avoids mutable `main` URLs and gives each specification a stable source identity tied to the published release. The machine-readable import plan now stores these per-metric URIs. The GitHub permalink is the identity of the versioned specification source, not a claim that the metric is empirically validated.

Release evidence: https://github.com/dan-beranek/dio-measurement-framework/releases/tag/v0.1.0

## 2. Method resources: no unique URI yet

The 12 method records currently live in one aggregate file, `data/methods.json`. The website publishes a single methods catalogue at:

- https://method.danielberanek.cz/methods/
- https://method.danielberanek.cz/data/methods.json

The rendered methods catalogue currently emits headings for each method but does not assign individual fragment IDs. Assigning the same aggregate file or catalogue URL to all 12 method resources would create non-unique identifiers. A JSON Pointer by array index would be tied to order and is not the preferred identity scheme.

**Decision:** keep canonical URIs unresolved for newly created method resources. Four existing ORKG method resources remain reuse candidates pending final semantic approval; they already have ORKG resource IDs, but these are not substitutes for a DIO-MF-owned canonical URI.

## 3. Smallest future change to make methods addressable

Preferred additive option: give each method section a deterministic HTML anchor derived from its existing stable catalogue ID, for example:

`https://method.danielberanek.cz/methods/#method-cosine-similarity`

The site build would need to emit the corresponding `id` on each method section and expose the canonical method URI in its structured metadata. This requires a separate DIO-MF repository change and deployment before the URI is used in ORKG.

Alternative: split the canonical method catalogue into individual JSON source records while preserving `data/methods.json` as a generated aggregate. This is a larger source-architecture change and is not required for the initial ORKG graph projection if the existing ORKG IDs are reused.

## 4. Import impact

- Metric Specification resources: 12 proposed new nodes, each with a unique immutable v0.1.0 source URI.
- Method resources: 4 context-reviewed ORKG reuse candidates, still pending approval; remaining method resources need a stable unique URI before creation.
- Metric class and custom predicates remain unresolved and uncreated.
- No ORKG writes have been performed.
