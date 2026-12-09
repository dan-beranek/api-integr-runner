# ORKG Entity Resolution Anomalies and Reconstruction Failure Modes

This manual production workflow publishes the later Taxonomic Note as its own ORKG Paper and creates the shared conceptual lineage. It is separate from the MVDIO publisher: the Taxonomic Note is later work and is not added to MVDIO's bibliography.

## Conceptual model

- **Entity Resolution Anomalies** is the original group addressed by the Crisis of Entity Resolution Paper, subsequently subjected to adversarial reduction in MVDIO, and later taxonomically reframed by the Taxonomic Note. Its four original members are Identity Collapse, Semantic Fragmentation, Temporal Discontinuity, and Semantic Vulnerability. Semantic Fragmentation and Temporal Discontinuity are reused as concepts in the later failure taxonomy; Identity Collapse and Semantic Vulnerability remain outside that taxonomy.
- **Reconstruction Failure Modes** is the taxonomy introduced by the Taxonomic Note. The ORKG `has subcategory` predicate expresses its hierarchy (parent → child).
  - Referential Reconstruction Failures: Entity Substitution, Merge Failure, Split Failure, Entity Omission.
  - Semantic Coherence Failures: Semantic Fragmentation.
  - Temporal Reconstruction Failures: Temporal Discontinuity, Temporal Misalignment.
  - Contextual Adequacy Failures: Contextual Displacement.
- Semantic Vulnerability and Semantic Robustness are represented as robustness properties outside the failure-mode hierarchy.
- Identity Collapse remains a distinct phenomenon-level concept and an original anomaly-group member. No hierarchy, causal, constitutive, or diagnostic edge from Identity Collapse to the failure modes is asserted.

## Graph semantics

The Crisis Paper, MVDIO Paper, and Taxonomic Note each use the existing ORKG `addresses` predicate to point to Entity Resolution Anomalies. The original anomaly group uses `has subcategory` to retain its four historical members. The Taxonomic Note also addresses the Reconstruction Failure Modes taxonomy and its two robustness-related concepts. The hierarchy itself uses the exact ORKG predicate label `has subcategory`; the workflow aborts during preflight if either required predicate is missing or ambiguous.

The workflow creates the Taxonomic Note Paper with its Zenodo, SSRN, ResearchGate, and Figshare DOI identifiers, author, and research fields. It does not fabricate bibliography/citation edges: those require a separately reviewed reference list. It does not add a retroactive citation from MVDIO to the later Taxonomic Note.

## Execution

Manual-only: GitHub Actions → ORKG Publish Reconstruction Failure Taxonomy → Run workflow. Merge does not trigger publication. The workflow performs production read-back verification and is idempotent for already-existing resources and statements.
