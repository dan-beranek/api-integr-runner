# ORKG Comparison v2 — controlled execution record

**Status:** completed and published on 21 December 2026. All public batches A–E were executed with read-back verification.

## Published result

- Mutable lineage head: [R2004571](https://orkg.org/resource/R2004571)
- Published v2 snapshot: [R2005150](https://orkg.org/resource/R2005150)
- Published v2 DOI: [10.48366/R2005150](https://doi.org/10.48366/R2005150)
- Preserved published v1 snapshot: [R2005107](https://orkg.org/resource/R2005107)
- Preserved v1 DOI: [10.48366/R2005107](https://doi.org/10.48366/R2005107)
- Published-version lineage after v2: `R2005150`, `R2005107`.

The new v2 is the second published version in the existing Comparison lineage. The v1 snapshot and its DOI remain unchanged.

## Execution summary

| Batch | Operation | Verified result | Workflow |
|---|---|---|---|
| A | Create/reuse source Papers | 13 Papers; 16 DOI/version identifiers; all Paper records read back | [50907259863](https://github.com/dan-beranek/api-integr-runner/actions/runs/50907259863) |
| B | Create/reuse v2 dimension predicates | 5 predicates, `P234005`–`P234009`; all labels read back | [50908965110](https://github.com/dan-beranek/api-integr-runner/actions/runs/50908965110) |
| C | Create profile Contributions | Exactly 5 Contributions; each has 17 statements and 16 literals; 75 profile values total | [50910356174](https://github.com/dan-beranek/api-integr-runner/actions/runs/50910356174) |
| D | Update mutable Comparison head | 5 sources, 15 dimensions, 75 populated cells, 30 references; v1 snapshot verified unchanged | [50912609928](https://github.com/dan-beranek/api-integr-runner/actions/runs/50912609928) |
| E — preflight | Final read-only release gate | 75/75 cells; 0 empty; author and v1 lineage verified; fingerprint stored | [50913456789](https://github.com/dan-beranek/api-integr-runner/actions/runs/50913456789) |
| E — publish | Publish and assign DOI | New snapshot `R2005150`; DOI `10.48366/R2005150`; published snapshot read back and verified | [50913598284](https://github.com/dan-beranek/api-integr-runner/actions/runs/50913598284) |

Final machine-readable result: [`data/orkg-comparison-v2-execution-results.json`](https://github.com/dan-beranek/api-integr-runner/blob/main/data/orkg-comparison-v2-execution-results.json).

## Batch A — source Papers

The 13 source works were created as 13 Paper records, retaining 16 DOI/version identifiers. Each record passed read-back checks for its title, expected DOI set and bibliographic identity. Same-work preprint and conference manifestations were grouped on one Paper where applicable.

Profile anchors:

- GEO — Paper `R2005120`, *GEO: Generative Engine Optimization*.
- AEO — Paper `R2005129`, *Disentangling Answer Engine Optimization from Platform Growth: A Log-Based Natural Experiment on ChatGPT Referral Traffic*.
- SEO, AIO* and DIO reuse the existing source Paper `R2000437`.

Supporting Papers are bibliographic evidence; they do not receive separate profile Contributions or Comparison columns.

## Batch B — five predicates

The following properties were created and their exact IDs and labels were read back:

| Dimension | Predicate |
|---|---|
| 11. Visibility pathway / mechanism | `P234005` |
| 12. Entity resolution and reference integrity | `P234006` |
| 13. Temporal, relational and contextual continuity | `P234007` |
| 14. Reconstruction-failure coverage and diagnosis | `P234008` |
| 15. Measurement approach and evidence maturity | `P234009` |

The exact-label and semantic candidate preflight rejected generic or partially related existing predicates where their meaning did not match the comparison dimension. In particular, `P197089 — failure mode` was not reused as a substitute for reconstruction-failure coverage and diagnosis. Full definitions and value guidance remain in `data/orkg-comparison-v2-predicate-definitions-draft.json`; the ORKG predicate creation API stores the basic property metadata.

The fixed predicates `P14` (description) and `P15001` (related to) were read back by canonical ID. `P14` has homonymous Properties in ORKG, so the final check verifies the canonical ID rather than requiring global label uniqueness.

## Batch C — five profile Contributions

Exactly five Contributions were created and independently verified:

| Profile | Contribution | Paper | Canonical Concept |
|---|---|---|---|
| SEO | `R2005145` | `R2000437` | `R2004566` |
| GEO | `R2005146` | `R2005120` | `R2004579` |
| AEO | `R2005147` | `R2005129` | `R2004580` |
| AIO* | `R2005148` | `R2000437` | `R2004567` |
| DIO | `R2005149` | `R2000437` | `R2000483` |

Each Contribution has exactly 17 statements: one description, one relation to its canonical Concept, and 15 dimension values. Each has 16 string literals: one description plus 15 cell values. All five Contributions were read back, verified, and independently confirmed as attached to their intended Papers.

## Batch D — update of the mutable Comparison head

Only mutable head `R2004571` was updated. It now contains:

- Title: **SEO vs. GEO vs. AIO: Where DIO Fits**
- Exactly five profile Contributions in the order SEO, GEO, AEO, AIO*, DIO.
- Exactly 15 selected dimensions, using the original ten predicates and the five new predicates.
- Exactly 75 populated cells; no empty cells.
- 30 DOI/canonical vocabulary references.
- Original author metadata preserved.

Both the metadata update and the selected-path update were followed by GET read-back checks. The published v1 snapshot was inspected before and after the head update; its source list, ten dimensions, 30 cells and DOI remained unchanged.

## Batch E — publication and DOI assignment

A separate read-only release gate verified the head, all five profile sources, all 15 dimensions, all 75 cells, the author metadata, and the published-version lineage. Its fingerprint was:

`20361210fb01efa5992c412e403b9507d07c1121ce0e4a00231737bae3f409e9`

Immediately before publication, the executor repeated the release-gate checks and required the same fingerprint. It then called the Comparison publish endpoint once with `assign_doi=true`.

The API returned HTTP 201 and a Location identifying `R2005150`. The executor verified the new snapshot by direct GET, checked its title, description, five sources, 30 references, author, newly assigned DOI and full 15 × 5 table. It then re-read the mutable head and the v1 snapshot.

Final verification:

- V2 snapshot: `R2005150`.
- V2 DOI: `10.48366/R2005150`.
- V2 content: 15 dimensions × 5 profiles = 75 populated cells; 0 empty cells.
- V1 snapshot: `R2005107`, DOI `10.48366/R2005107`, unchanged.
- Published versions: `R2005150` and `R2005107`.

The publish executor is one-shot. It persists a pending-write barrier before the publish POST and does not retry if the response or subsequent read-back is ambiguous.

## Preserved constraints

- Published v1 snapshot `R2005107` and DOI `10.48366/R2005107` were not overwritten or reused.
- No separate Contribution was created for any supporting Paper.
- AIO* remains a source-scoped editorial profile, not a standardized category or synonym for GEO/AEO.
- The Comparison is descriptive and source-attributed; it does not rank approaches or estimate comparative effectiveness.
- DIO Measurement Methodology is a developing non-composite methodology, not a validated universal DIO score.
