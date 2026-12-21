# ORKG Comparison v2 — controlled execution plan

**Status:** preparation complete for the 75-cell evidence matrix; public writes not authorized or performed.

## Preserved graph state

- Mutable Comparison head: [R2004571](https://orkg.org/resource/R2004571)
- Published v1 snapshot: [R2005107](https://orkg.org/resource/R2005107)
- Published v1 DOI: [10.48366/R2005107](https://doi.org/10.48366/R2005107)

The published v1 snapshot and DOI are immutable for this task. All v2 changes must target the mutable head and create a new published version. The v2 DOI must be returned by ORKG at publication; it must never be guessed or reused from v1.

## Completed read-only preparation

- 5 profile concepts verified and reused: SEO `R2004566`, GEO `R2004579`, AEO `R2004580`, AIO `R2004567`, DIO `R2000483`.
- 10 existing table predicates verified on the mutable Comparison head: `P233014`, `P233015`, `P228003`, `P33`, `P233016`, `P233017`, `P233018`, `P233019`, `P233020`, `P233021`.
- 5 additional comparison predicates preflighted. No exact/equivalent labels were found; generic `P197089` was rejected as semantically non-equivalent to diagnostic coverage.
- 13 unmatched external scholarly works and 16 DOI/version identifiers inventoried; same-work conference/preprint identifiers remain grouped on one Paper.
- 75/75 cells are source-locator-complete and checked against full text. The original 30 SEO/AIO*/DIO cells were verified against the exact DIO Conceptual Framework v1.1.0 PDF. Its MD5 matches the Zenodo file checksum.
- The 5 profile Contribution plan is drafted. Each profile has 16 literal records (description + 15 values) and 17 planned statements (description + canonical concept relation + 15 values). The current output deliberately has `payload: null` for every profile until its blockers are resolved.
- Source Papers used as supporting evidence do not receive their own Contributions. There are exactly five comparison-profile Contributions.

## Proposed write batches

### A. Create or reuse source Paper records

Manifest: `data/orkg-comparison-v2-source-paper-payloads-draft.json`.

- Re-run exact DOI/title duplicate checks immediately before any POST.
- Create only source works still absent after that final preflight, one Paper per scholarly work.
- Keep 16 DOI/version identifiers grouped across 13 unique works. Do not create separate Papers for the same work's preprint and conference version.
- Read back every created Paper; verify title, DOI set and bibliographic metadata.
- Required profile anchor Papers: GEO `geo_foundational_kdd_2024`; AEO `aeo_field_study`. The SEO, AIO* and DIO Contributions reuse existing Paper `R2000437`.

**Stop condition:** any exact DOI/title collision, conflicting metadata, or unverified create response pauses the batch for reconciliation. No Contribution is created for non-profile supporting Papers.

### B. Create or reuse the five v2 dimension predicates

Definitions and payload drafts: `data/orkg-comparison-v2-predicate-definitions-draft.json`.

- Re-run exact-label and semantic-equivalence GET checks immediately before each POST.
- Create only if no exact/equivalent Property exists.
- Read back each resulting Property and verify its exact label and description.
- Do not reuse `P197089` as a substitute for reconstruction-failure coverage and diagnosis.
- Recheck fixed predicates `P14` (description) and `P15001` (related to) immediately before Contribution creation.

**Stop condition:** an exact or equivalent candidate is found, the created Property does not read back as expected, or a duplicate is detected. Do not silently mint a duplicate.

### C. Build and create exactly five profile Contributions

Builder: `scripts/orkg_comparison_v2_build_contribution_payloads.py`.

Draft plan: `data/orkg-comparison-v2-contribution-payloads-draft.json`.

- Supply the five verified dimension predicate IDs, the resolved GEO/AEO Paper IDs, and confirm the final read-only check for P14/P15001.
- Re-run the builder; it must produce five complete v2 payloads and no unresolved predicate/Paper placeholders.
- Create one Contribution for each of SEO, GEO, AEO, AIO* and DIO, using `POST /api/papers/{paper_id}/contributions` with ORKG v2 Contribution media type.
- Read back every Contribution; require exactly 17 statements, 16 literals and one relation to the correct canonical concept.
- Record the created Contribution IDs in a separate write-result manifest.

**Stop condition:** any payload has unresolved IDs, wrong predicate labels, incorrect concept relation, missing cell value or read-back mismatch. Do not create a partial substitute Contribution.

### D. Update the mutable Comparison head

Target: `R2004571` only.

- Set the v2 title and long description.
- Set exactly five Comparison sources, in this order: SEO, GEO, AEO, AIO*, DIO.
- Set exactly 15 selected paths and 75 values.
- Add the complete bibliographic references for the source works actually used.
- Read back and verify the full table shape, source order, property IDs, values, long description and references.

**Stop condition:** the published snapshot `R2005107` is touched, the source count is not five, the table is not 15 × 5, or any read-back differs from the intended manifest.

### E. Publish v2 and assign its DOI

- Publish the new version from `R2004571` using the API's explicit DOI-assignment option (`assign_doi=true`).
- Capture the published version ID and DOI from the response; do not predict the identifier.
- Read back the published version and DOI, verify the comparison content and ensure the v1 DOI remains unchanged.

**Stop condition:** no DOI returned, wrong version ID, or any mismatch between the published snapshot and the verified mutable head. Do not claim publication success without read-back verification.

## Authorization boundary

The following operations remain unauthorized:

- Paper creation/reconciliation writes;
- creation of the five new predicates;
- creation of the five profile Contributions;
- update of Comparison head `R2004571`;
- publication of v2 with DOI assignment.

The user must explicitly authorize the public write batch(es) before they are executed. Repository drafts, local validation and read-only ORKG checks do not constitute permission to modify the public graph.
