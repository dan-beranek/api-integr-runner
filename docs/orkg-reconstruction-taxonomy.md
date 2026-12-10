# ORKG Reconstruction Failure Taxonomy

This manual production workflow publishes the **Reconstruction Failure Modes taxonomy graph** as the target artifact. It does not publish the Taxonomic Note as an ORKG Paper.

## Artifact and provenance

- **Published artifact:** the structured Reconstruction Failure Modes hierarchy, rooted at the Vocabulary concept **Reconstruction Failure Mode**.
- **Documentary source:** [From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)](https://doi.org/10.5281/zenodo.23269323), DOI `10.5281/zenodo.23269323`.
- The publisher verifies the source record's title, DOI and author as a provenance check. It does not create a Paper resource, DOI literals, author/research-field statements or citation edges for that note.
- The workflow's ORKG target is the concept hierarchy itself, not the Taxonomic Note.

An earlier production run created an additional Paper resource `R2000524` while building the taxonomy graph. That Paper is distinct from the taxonomy hierarchy target and is managed by the separate ORKG Publish Taxonomic Note workflow. This taxonomy-only workflow does not mutate or delete the Paper.

## Taxonomy structure

- **Root:** Reconstruction Failure Mode.
- **Referential Reconstruction Failure:** Entity Substitution, Merge Failure, Split Failure, Entity Omission.
- **Semantic Coherence Failure:** Semantic Fragmentation.
- **Temporal Reconstruction Failure:** Temporal Discontinuity, Temporal Misalignment.
- **Contextual Adequacy Failure:** Contextual Displacement.

The hierarchy is non-exclusive and multi-level: one case may instantiate multiple failure modes. The historical Entity Resolution Anomaly grouping is not a parent in the current taxonomy. Identity Collapse remains a distinct phenomenon-level concept. Semantic Vulnerability and Semantic Robustness are robustness properties, not hierarchy members.

## Graph semantics and write policy

- All 13 hierarchy concepts are resolved only by their exact canonical Reference Vocabulary URIs.
- Twelve parent-to-child edges are expressed using the exact ORKG predicate `has subcategory`.
- The publisher reuses this predicate only when exactly one exact match exists. If absent, it creates the explicitly directional predicate and verifies it by read-back. It does not substitute ORKG's differently named `Sub-category` predicate.
- The publisher creates or reuses only the 13 concepts in the hierarchy and writes only the 12 hierarchy statements.
- No Paper, DOI, author, research-field, citation or `addresses` statements are created.

## Execution

Manual-only: GitHub Actions → **ORKG Publish Reconstruction Failure Taxonomy** → Run workflow. Merge does not trigger publication. The workflow performs production read-back verification and is idempotent for already-existing resources and statements.
