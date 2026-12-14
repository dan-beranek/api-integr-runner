# ORKG DIO-MF resource duplicate check

**Mode:** public ORKG API GET only. No resources were created or changed.

## Metric specification labels

The read-only resource search found no exact resource-label matches for the twelve DIO-MF metric names. Two searches returned lexical false positives:
- “Local Cluster Density” returned a paper about density-based clustering (`R192229`).
- “Layer Coverage” returned three papers about thin-film step coverage.

These are not DIO-MF metric specifications and must not be reused. The twelve metric records therefore remain proposed new resources, conditional on approval and creation of a dedicated class/template.

## Method labels and candidate reuse targets

The method catalogue contains twelve method specifications. Label equality alone does not establish semantic identity. A second read-only pass inspected inbound and outbound statements for the candidate resources (workflow run [49423016065](https://github.com/dan-beranek/api-integr-runner/actions/runs/49423016065)).

| DIO-MF method | Candidate ORKG resource(s) | Context review |
|---|---|---|
| Cosine Similarity | `R182151` (Method); `R143882` (untyped) | `R182151`: seven inbound contribution statements use it as a method. Preferred reuse candidate; final mapping approval remains. |
| Euclidean Distance | `R155190` (untyped); `R1585509` (evaluation metric class) | No reuse: sampled context for `R155190` is GIS distance-raster / remote-sensing; `R1585509` is an evaluation metric. |
| Shannon Entropy | `R325619` (Method); `R6062` (untyped) | `R325619`: one inbound contribution statement uses it as a method. Preferred reuse candidate; final mapping approval remains. |
| Eigenvector Centrality | `R691945`, `R691943` (Method) | `R691945` has no sampled statements; `R691943` occurs only in a broader combined centrality-method label. No exact reuse. |
| Personalized PageRank | `R205032` (untyped); `R582005` (Method, broader combined method) | No reuse: the typed record is a broader algorithm/embedding combination; the exact-label record is untyped. |
| Graph Neural Network Message Passing | No exact method-label hit | Potential new resource after schema review. |
| Graph Density | No exact method-label hit | Potential new resource after schema review. |
| Nearest-Neighbor Search / HNSW | No exact method-label hit | Potential new resource after schema review. |
| Clustering | `R285709` (Method) | One inbound analysis statement uses it as a method. Preferred reuse candidate; confirm exact scope before import. |
| Statistical Association | No exact method-label hit | Potential new resource after schema review. |
| Attention-Weight Extraction | No exact method-label hit | Potential new resource after schema review. |
| Sensitivity Analysis | `R371149`, `R583892` (Method) | `R371149`: two inbound analysis statements use it as a method. `R583892` has no sampled statements; prefer `R371149`. |

### Current disposition

Four resources are context-reviewed reuse candidates: `R182151`, `R325619`, `R285709`, and `R371149`. This is not yet a final authorization to link them: confirm the DIO-MF method definition and scope against each record before import. Do not create duplicates for these four unless that final comparison identifies a material semantic mismatch.

All other candidate resources remain unapproved. No exact resource IDs are assigned to new method resources.

## Import implications

- Twelve metric specification resources remain proposed new records.
- Four existing method resources are preferred reuse candidates, pending final mapping approval.
- Remaining method resources should be created only after class/template review and another duplicate check.
- The machine-readable import plan records the context-review outcome while leaving new ORKG IDs unresolved.
- No class, predicate, template, metric, method, or relation has been written to ORKG.
