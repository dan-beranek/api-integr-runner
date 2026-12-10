# ORKG historical Entity Resolution Anomaly and Reconstruction Failure Mode taxonomy

This manual production workflow publishes the later Taxonomic Note as its own ORKG Paper and creates the canonical URI-identified concept graph. It is separate from the MVDIO publisher: the Taxonomic Note is later work and is not added to MVDIO's bibliography.

## Conceptual model

- **Entity Resolution Anomaly** is retained as a historical grouping concept with its own canonical Vocabulary URI. It is addressed by the Crisis Paper and the later Taxonomic Note, but it is **not** a parent in the current failure taxonomy.
- **Identity Collapse** remains a distinct phenomenon-level concept. It is addressed by the Crisis Paper and Taxonomic Note, but is outside the failure-mode hierarchy.
- **Reconstruction Failure Mode** is the taxonomy root introduced by the Taxonomic Note. The ORKG `has subcategory` predicate expresses its hierarchy (parent → child).
  - Referential Reconstruction Failure: Entity Substitution, Merge Failure, Split Failure, Entity Omission.
  - Semantic Coherence Failure: Semantic Fragmentation.
  - Temporal Reconstruction Failure: Temporal Discontinuity, Temporal Misalignment.
  - Contextual Adequacy Failure: Contextual Displacement.
- Semantic Vulnerability and Semantic Robustness are represented as robustness properties outside the failure-mode hierarchy.
- Shared concepts are resolved using their canonical Reference Vocabulary URIs. A matching label without the expected URI is a conflict requiring manual identity resolution.

## Graph semantics

The Taxonomic Note addresses the historical Entity Resolution Anomaly, Identity Collapse, the Reconstruction Failure Mode taxonomy, Semantic Vulnerability and Semantic Robustness. The Crisis Paper is linked to the historical anomaly and Identity Collapse. No historical anomaly-to-member hierarchy is asserted, and Identity Collapse is not made a failure-mode parent.

The hierarchy uses the explicitly directional ORKG predicate `has subcategory` for parent → child edges. The workflow reuses it only when exactly one match exists. If it is absent, the workflow creates a custom predicate with that label as its first production write and verifies the returned predicate ID by read-back. If creation has an ambiguous outcome, the workflow warns that ORKG must be checked before retry; POST is never automatically retried. Duplicate predicates fail preflight. ORKG's existing `Sub-category` predicate is not substituted because its label alone does not establish the required parent → child direction. All concept resources are created or reused only when their ORKG `uri` exactly matches the corresponding canonical Vocabulary URI.

The workflow creates the Taxonomic Note Paper with its Zenodo, SSRN, ResearchGate, and Figshare DOI identifiers, author, and research fields. It does not fabricate bibliography/citation edges: those require a separately reviewed reference list. It does not add a retroactive citation from MVDIO to the later Taxonomic Note.

## Execution

Manual-only: GitHub Actions → ORKG Publish Reconstruction Failure Taxonomy → Run workflow. Merge does not trigger publication. The workflow performs production read-back verification and is idempotent for already-existing resources and statements.
