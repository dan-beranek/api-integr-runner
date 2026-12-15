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

## Final record-level pass (2026-12-15)

Read-only workflow: [run 49529767609](https://github.com/dan-beranek/api-integr-runner/actions/runs/49529767609) (lookup job and artifact upload completed successfully). The pass inspected candidate resource records and sampled inbound/outbound statements, including the near-match Euclidean Distance records.

| DIO-MF method | ORKG evidence | Final disposition |
|---|---|---|
| Euclidean Distance | `R155190` has a GIS raster-distance definition; `R1585509` is class `C20129` (Evaluation metric); `PWC_EUCLIDEAN_DISTANCE_C20041` and `PWC_EUCLIDEAN_DISTANCE_ED_C14024` are used as quantity-kind resources through `P45074` (`hasQuantityKind`); `R789616` is Euclidean Minimum Distance for remote-sensing classification. | **Create a distinct Method resource after schema approval.** None matches the general vector-space distance method in DIO-MF. Use the canonical DIO-MF method URI and a definition that disambiguates it from GIS/remote-sensing variants. |
| Eigenvector Centrality | `R691945` is class `Method` and labelled “Eigenvector centrality measurements”; no sampled statements. `R691943` is a broader combined centrality-method resource. `R568004` is untyped and appears as a keyword object. | **Reuse candidate `R691945`.** Correct type and concept match; no evidence of conflicting scope. Canonical URI assignment remains a separate authorized update. |
| Personalized PageRank | `R205032` has the exact label and one inbound contribution-to-method statement via `P43159` (`Techniques/Methods`), but no class. `R582005` is a combined PageRank-plus-neural-embeddings method. | **Reuse candidate `R205032`.** Requires adding the existing generic `Method` class and assigning the canonical URI, each as a separate authorized update. Do not reuse the broader `R582005`. |

### Updated method disposition

Six method resources are now reuse candidates: Cosine Similarity `R182151`, Shannon Entropy `R325619`, Clustering `R285709`, Sensitivity Analysis `R371149`, Eigenvector Centrality `R691945`, and Personalized PageRank `R205032`. Six are proposed new resources after schema approval: Euclidean Distance, Graph Neural Network Message Passing, Graph Density, HNSW Nearest-Neighbor Search, Statistical Association, and Attention-Weight Extraction.

Reuse candidates are recommendations, not authorization. All six existing resources currently have no DIO-MF canonical URI assigned; `R205032` additionally needs the generic `Method` class assigned. No ORKG writes have been performed.
