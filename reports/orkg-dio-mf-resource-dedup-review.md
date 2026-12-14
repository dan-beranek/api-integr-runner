# ORKG DIO-MF resource duplicate check

**Mode:** public ORKG API GET only. No resources were created or changed.

## Metric specification labels

The read-only resource search found no exact resource-label matches for the twelve DIO-MF metric names. Two searches returned lexical false positives:
- “Local Cluster Density” returned a paper about density-based clustering (`R192229`).
- “Layer Coverage” returned three papers about thin-film step coverage.

These are not DIO-MF metric specifications and must not be reused. The twelve metric records therefore remain proposed new resources, conditional on approval and creation of a dedicated class/template.

## Method labels and candidate reuse targets

The method catalogue contains twelve method specifications. ORKG label search found existing records for several methods, but label equality alone does not establish semantic identity.

| DIO-MF method | Candidate ORKG resource(s) | Preliminary disposition |
|---|---|---|
| Cosine Similarity | `R182151` (Method); `R143882` (untyped) | Review `R182151` first |
| Euclidean Distance | `R155190` (untyped); `R1585509` (evaluation metric class) | No approved reuse |
| Shannon Entropy | `R325619` (Method); `R6062` (untyped) | Review `R325619` first |
| Eigenvector Centrality | `R691945`, `R691943` (Method) | Review descriptions and scope |
| Personalized PageRank | `R205032` (untyped); `R582005` (Method, broader combined method) | No approved reuse |
| Graph Neural Network Message Passing | No exact method-label hit | Potential new resource |
| Graph Density | No exact method-label hit | Potential new resource |
| Nearest-Neighbor Search / HNSW | No exact method-label hit | Potential new resource |
| Clustering | `R285709` (Method) | Review `R285709` first |
| Statistical Association | No exact method-label hit | Potential new resource |
| Attention-Weight Extraction | No exact method-label hit | Potential new resource |
| Sensitivity Analysis | `R371149`, `R583892` (Method) | Review one canonical candidate |

The method-to-resource mapping remains provisional. Before reuse, inspect each candidate's full definition, source/provenance, class and existing graph context. Where multiple equivalent resources exist, select one canonical record and preserve links to alternatives rather than creating another duplicate.

## Import implications

- Twelve metric specification resources are proposed new records.
- Method resources should be reused where a semantically equivalent, typed ORKG Method exists; otherwise create a resource only after class review.
- The import plan records candidate IDs but intentionally leaves all ORKG IDs unresolved.
- No class, predicate, template, metric, method, or relation has been written to ORKG.
