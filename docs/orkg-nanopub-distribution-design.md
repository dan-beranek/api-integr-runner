# ORKG DIO/ODI nanopublication distribution design

## Purpose

Prepare a loss-aware, reproducible transformation of the v2.0.0 ORKG interoperability export into nanopublications. This document defines an offline implementation target; it does not authorize or perform publication to either the nanopublication test network or the production network.

## Source dataset

The source of truth is the validated v2.0.0 TriG dataset, not a flattened serialization. Its six named graphs contain 11,142 quads:

| Source graph | Triples | Intended treatment |
|---|---:|---|
| `orkg-assertions` | 661 | Group assertions by ORKG resource subject; retain each original statement identifier |
| `orkg-provenance` | 9,503 | Attach statement-level provenance and source snapshots to the corresponding assertion nanopublications |
| `identity-crosswalk` | 491 | Publish subject-scoped DIO/ODI vocabulary and crosswalk claims |
| `dio-mf-identities` | 441 | Publish subject-scoped metric/method identity and relationship claims |
| `registry-records` | 30 | Publish one record-scoped nanopublication per external registry entry |
| `export-metadata` | 16 | Use for a release/index nanopublication describing the dataset version and source pins |

The source audit reports 662 ORKG statements and 456 source-node snapshots. The assertion graph contains 103 distinct subjects. The identity-crosswalk graph contains 42 subjects, the DIO-MF identity graph 30, and the registry graph 5. These are source-shape counts, not a final nanopublication count; the generator must detect overlapping subjects and report its output cardinality.

## Proposed nanopublication units

1. **ORKG resource claims:** one nanopublication per ORKG resource subject with its associated assertion triples. Its provenance graph must link every included assertion to the exact ORKG statement IRI and retain statement-level source metadata needed for auditability.
2. **DIO/ODI vocabulary claims:** subject-scoped nanopublications from `identity-crosswalk`. Preserve canonical concept URIs, labels, definitions, semantic relations, source references, and the distinction between current and historical concepts.
3. **DIO-MF identity claims:** subject-scoped nanopublications from `dio-mf-identities`. Preserve metric/method URIs, status, relationships, and pinned source-commit references.
4. **External registry records:** one nanopublication per registry record. Keep the record's own provenance and review status distinct from claims about the underlying vocabulary.
5. **Release/index nanopublication:** a root record that identifies export version 2.0.0, dataset URI, source pins, checksum, licence where explicitly asserted, and links to the component nanopublications. It must not duplicate the complete dataset as one oversized assertion.

The generator must preserve original graph semantics. It must not convert ORKG `SAME_AS` predicate-to-URI literal bindings into `owl:sameAs`, and must not imply OWL equivalence from crosswalk mappings.

## Nanopublication structure

Each generated unit must use the four required named graphs:

- head: identifies the nanopublication and links exactly one assertion, provenance, and publication-info graph;
- assertion: contains only the claims belonging to that unit;
- provenance: refers to the assertion graph and records the relevant ORKG statement/source evidence or pinned source artifact;
- publication info: records creator, creation time, title/type, version context, and licence only where justified.

The graph IRIs and nanopublication IRI must be distinct. The output must be valid TriG and pass the current Nanopublication Guidelines. Signed, content-addressed Trusty URIs are required for eventual network publication; the offline generator may produce unsigned structural fixtures only and must not fabricate signatures or Trusty URIs.

## Offline implementation and acceptance tests

- Read only the canonical TriG, manifest, validation report, and checksums from the v2.0.0 archive.
- Verify every archive checksum before transformation.
- Generate stable, deterministic unit boundaries and deterministic intermediate identifiers; do not generate fake signed identifiers.
- Preserve all 6 source graph roles through explicit mapping metadata and source links.
- Account for all 661 assertion triples and 662 ORKG statement records; report intentional duplicate collapse separately.
- Preserve all 40 verified concept mappings, 12 metrics, 12 methods, and 5 registry records.
- Validate all nanopublication head/provenance/publication-info constraints.
- Round-trip serialize and parse the generated TriG; compare expected assertion and provenance coverage.
- Emit a machine-readable mapping report, validation report, checksums, and a dry-run inventory.
- No network calls, signing-key generation, external submissions, or ORKG writes in the offline workflow.

## Publication gate

After offline validation, the next decision is whether to publish a small representative sample to the nanopublication test network. This requires an explicitly configured author profile and signing key associated with the intended ORCID identity. Production-network publication is a separate approval gate and must not be inferred from successful test publication.

## References

- Nanopublication Guidelines: https://nanopub.net/docs/guidelines/
- Nanopublication handbook: https://nanopub.net/docs/handbook/nanopublication/
- Nanopublication Python client: https://nanopublication.github.io/nanopub-py/
