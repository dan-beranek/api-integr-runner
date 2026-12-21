# ORKG Comparison v2 — source inventory report

**Date:** 2026-12-21  
**Latest read-only inventory run:** [#50892964108](https://github.com/dan-beranek/api-integr-runner/actions/runs/50892964108) — after DIO-MF DOI reconciliation and addition of preprint DOI lineage for the SIGIR competitive-GEO study  
**Zenodo DIO-MF DOI verification:** guarded preflight [#50884289794](https://github.com/dan-beranek/api-integr-runner/actions/runs/50884289794) (read-only; confirms Concept DOI and v0.1.0/v0.1.1 version records)  
**Initial run (before expected-title correction):** [#50883213150](https://github.com/dan-beranek/api-integr-runner/actions/runs/50883213150)  
**Mode:** read-only; writes_performed = false  
**Status:** completed successfully (READ_ONLY_INVENTORY_COMPLETE; run #13)

## 1. Summary

The latest run checked 27 source/version identifiers against ORKG Paper records, read six known DIO/ODI Paper records by ID, and inspected three known non-Paper resources. It incorporates the completed DIO-MF DOI reconciliation, the EACL DOI plus earlier arXiv DOI for the RAG-error-taxonomy work, and the SIGIR DOI plus earlier arXiv DOI for the competitive-GEO citation study.

| Check | Result |
|---|---:|
| Source/version identifiers checked | 27 |
| Exact DOI matches | 9 |
| Title-only matches | 2 |
| No DOI/title match in the query | 16 |
| Unique unmatched independent scholarly works | 13 |
| Known DIO/ODI Paper records read | 6 |
| Known Paper titles matching corrected expected titles | 6 |
| Known non-Paper resources read | 3 |
| Non-Paper labels matching corrected expected labels | 3 |

**Interpretation:** the first run used an obsolete expected title for DIO-MF and two overly generic expected labels for the Reference Model artifacts. The script was corrected on main. The second run then matched all six existing DIO/ODI Papers and all three existing non-Paper resources. The 16 unmatched identifiers represent 13 independent external works, not missing DIO/ODI records. Three works account for paired publication/preprint identifiers: Aggarwal et al. (KDD plus arXiv), Vishwakarma et al. (SIGIR plus arXiv), and Leung et al. (EACL plus arXiv).

The two remaining title-only matches are historical version identifiers whose underlying works already have a current ORKG Paper: the older DIO Conceptual Framework version DOI `10.5281/zenodo.21839423` resolves by title to `R2000437`, and the earlier Agentic ER Zenodo v1 DOI `10.5281/zenodo.23580733` resolves by title to `R2001008`. Neither historical DOI is present in the respective Paper's current DOI array; the current-version DOI remains registered. The three DIO-MF Zenodo identifiers now match `R2003153` by exact DOI.

## 2. Existing DIO/ODI Paper records

| ORKG Paper | Observed title | DOI identifiers observed | Use in v2 |
|---|---|---|---|
| [R2000437](https://orkg.org/paper/R2000437) | Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search | 10.13140/RG.2.2.17127.41120; 10.5281/zenodo.23305929 | Reuse for the existing SEO/AIO/DIO profiles; five Contributions are already attached |
| [R2000463](https://orkg.org/paper/R2000463) | The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions | 10.2139/ssrn.7396398; 10.5281/zenodo.22257503; 10.5281/zenodo.22257504; 10.5281/zenodo.22416026; 10.6084/m9.figshare.33420025 | Reuse for entity-resolution and identity reconstruction claims |
| [R2000482](https://orkg.org/paper/R2000482) | Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity | 10.13140/RG.2.2.10967.43682; 10.2139/ssrn.7582778; 10.5281/zenodo.23226205; 10.6084/m9.figshare.34231965 | Reuse for MVDIO, Referential Continuity and Identity-Preserving Constraints |
| [R2000524](https://orkg.org/paper/R2000524) | From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO) | 10.13140/RG.2.2.12094.65603; 10.2139/ssrn.7590979; 10.5281/zenodo.23269323; 10.6084/m9.figshare.34327851 | Reuse for the Reconstruction Failure Mode taxonomy |
| [R2001008](https://orkg.org/paper/R2001008) | Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution | 10.48550/arXiv.2610.37407 | Optional application context; no need to create a second Paper for the historical Zenodo v1 title match |
| [R2003153](https://orkg.org/paper/R2003153) | From Metric Values to Configurations: A Multi-Metric Methodology for Observing Digital Identity Representations within Digital Identity Optimization (DIO) | 10.13140/RG.2.2.13999.37285; 10.5281/zenodo.25141903; 10.5281/zenodo.25141904; 10.5281/zenodo.25264409 | Existing DIO-MF Paper; all verified Zenodo identifiers now registered; use this ID, not a duplicate Paper |

### DIO-MF metadata reconciliation

The current scholarly methodology release registry identifies v0.1.0 with:
- Concept DOI: [10.5281/zenodo.25141903](https://doi.org/10.5281/zenodo.25141903)
- Version DOI: [10.5281/zenodo.25141904](https://doi.org/10.5281/zenodo.25141904)

Zenodo independently confirms the later v0.1.1 Version DOI [10.5281/zenodo.25264409](https://doi.org/10.5281/zenodo.25264409), linked to the same Concept DOI. ORKG Paper R2003153 initially exposed only the ResearchGate DOI 10.13140/RG.2.2.13999.37285; the guarded reconciliation described below has now added all three Zenodo identifiers. Its publication URL remains the existing v0.1.0 methodology full-text route. No new Paper was created and no publication URL was replaced.

The repository's `data/publication.json` and candidate metadata still do not fully align with the deposited Zenodo v0.1.1 record. That is a repository release-registry/route reconciliation task separate from the ORKG identifier update.



### Guarded DOI metadata reconciliation — completed

- Pre-update preflight: [#50884518753](https://github.com/dan-beranek/api-integr-runner/actions/runs/50884518753) — `PREFLIGHT_PASSED_NO_WRITES`.
- Authorized update and read-back: [#50886517766](https://github.com/dan-beranek/api-integr-runner/actions/runs/50886517766) — `UPDATED_AND_READBACK_VERIFIED`.
- Post-update read-only preflight: [#50887000040](https://github.com/dan-beranek/api-integr-runner/actions/runs/50887000040) — `PREFLIGHT_PASSED_NO_WRITES`, `already_reconciled: true`.
- Paper: [R2003153](https://orkg.org/paper/R2003153); exact title and single-author record verified.
- DOI array now contains the existing ResearchGate DOI `10.13140/RG.2.2.13999.37285`, Concept DOI `10.5281/zenodo.25141903`, v0.1.0 Version DOI `10.5281/zenodo.25141904`, and v0.1.1 Version DOI `10.5281/zenodo.25264409`.
- Duplicate checks confirm the three Zenodo DOIs are assigned to this Paper and no other Paper.
- Existing publication URL preserved: `https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/`.
- Exactly one PUT was verified. No new Paper was created and unrelated metadata was retained.

## 3. Existing non-Paper DIO/ODI resources

| ORKG resource | Actual label | URI | Interpretation |
|---|---|---|---|
| [R2000442](https://orkg.org/resource/R2000442) | Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition | — | Existing Dataset resource; correct source artifact, not a Paper |
| [R2001013](https://orkg.org/resource/R2001013) | DIO/ODI Reference Model (concept DOI) | https://doi.org/10.5281/zenodo.23272897 | Existing work-level Reference Model resource |
| [R2001055](https://orkg.org/resource/R2001055) | Daniel Beránek (2026) — DIO/ODI Reference Model (Version 0.9.0, software release) | https://doi.org/10.5281/zenodo.24085589 | Existing version-level software release resource |

These resources should be reused as typed artifacts / references. They must not be converted into Paper records solely to fit a comparison reference list.

## 4. Independent literature not yet represented in ORKG

The latest read-only inventory did not find Paper records by DOI or exact title for these 13 independent scholarly works (16 identifier records):

| Source | DOI / identifier | Intended role |
|---|---|---|
| Veglis & Giomelakis (2020), Search Engine Optimization | [10.3390/fi12010006](https://doi.org/10.3390/fi12010006) | Conventional SEO baseline |
| Alcaraz-Martínez (2024), Identification of Positioning Factors in Academic SEO (ASEO) through a Scoping Review | [10.1344/bid2024.53.02](https://doi.org/10.1344/bid2024.53.02) | SEO factor taxonomy and scope distinction |
| Aggarwal et al. (2024), GEO: Generative Engine Optimization | KDD DOI [10.1145/3637528.3671900](https://doi.org/10.1145/3637528.3671900); arXiv DOI [10.48550/arXiv.2311.09735](https://doi.org/10.48550/arXiv.2311.09735) | Foundational GEO profile |
| Zurmühlen & Weber (2026), Positioning SEO in the Research Field of AI in Web Search | [10.3390/fi18110610](https://doi.org/10.3390/fi18110610) | Current research-field map; terminology caveat |
| Zhang, He & Yao (2026), From Citation Selection to Citation Absorption | [arXiv:2604.25707](https://arxiv.org/abs/2604.25707) | Citation versus answer-level absorption distinction |
| Schulte, Bleeker & Kaufmann (2026), Don't Measure Once | [arXiv:2604.07585](https://arxiv.org/abs/2604.07585) | Repeated measurement and variability |
| Watanabe & Nakayashiki (2026), Disentangling Answer Engine Optimization from Platform Growth | [arXiv:2606.04362](https://arxiv.org/abs/2606.04362) | AEO field study; qualified treatment-effect evidence |
| Martinez (2026), Optimizing Visibility in Generative Engines: A Critical Survey of GEO (2023–2026) | [arXiv:2607.14035](https://arxiv.org/abs/2607.14035) | Critical GEO synthesis and evidence boundaries |
| Vishwakarma, Kumar & Jamidar (2026), What Gets Cited: Competitive GEO in AI Answer Engines | SIGIR DOI [10.1145/3805712.3808445](https://doi.org/10.1145/3805712.3808445); earlier arXiv DOI [10.48550/arXiv.2605.25517](https://doi.org/10.48550/arXiv.2605.25517) | Citation selection in controlled competitive retrieval; one Paper with two identifiers |
| Moslemi et al. (2026), Heterogeneity in Entity Matching: A Survey and Experimental Analysis | [10.1016/j.datak.2026.102575](https://doi.org/10.1016/j.datak.2026.102575) | Independent entity-matching taxonomy and evidence |
| Li et al. (2023), Entity Alignment for Temporal Knowledge Graphs via Adaptive Graph Networks | [10.1016/j.knosys.2023.110631](https://doi.org/10.1016/j.knosys.2023.110631) | Temporal entity alignment context |
| Noy et al. (2019), Industry-Scale Knowledge Graphs: Lessons and Challenges | [10.1145/3329781.3332266](https://doi.org/10.1145/3329781.3332266) | Industry-scale knowledge-graph integration context |
| Leung et al. (2026), Classifying and Addressing the Diversity of Errors in Retrieval-Augmented Generation Systems | EACL 2026 DOI [10.18653/v1/2026.eacl-long.147](https://doi.org/10.18653/v1/2026.eacl-long.147); earlier arXiv preprint DOI [10.48550/arXiv.2510.13975](https://doi.org/10.48550/arXiv.2510.13975) | Independent RAG pipeline-stage taxonomy; one scholarly work with two identifiers, not interchangeable with DIO reconstruction-failure modes |

The three paired identifier sets refer to one scholarly work each and must not generate duplicate ORKG Papers: Aggarwal et al. (KDD DOI plus arXiv preprint DOI), Vishwakarma et al. (SIGIR DOI plus arXiv preprint DOI), and Leung et al. (EACL 2026 DOI plus arXiv preprint DOI). Use the published venue DOI as the primary identifier where available and retain the earlier arXiv DOI as an additional identifier on the same Paper.

## 5. Recommended ORKG build strategy

1. Reuse existing DIO/ODI Paper records and artifacts above.
2. DIO-MF Paper R2003153 DOI reconciliation is complete and verified; no further update is required.
3. Create ORKG Paper records only for independent sources that will be used in the final 15×5 comparison or its long source description. Prefer one Paper per scholarly work, retaining multiple version/publication DOIs when appropriate.
4. Create only five profile Contributions for the five visible comparison columns: SEO, GEO, Answer Engine Optimization, source-scoped AIO*, DIO. Additional papers support cell-level claims; they do not automatically become columns.
5. Keep all source-specific citations and locators in the comparison cells / contribution descriptions and Comparison reference list.
6. Run read-back verification after every write. Do not publish a new Comparison until the 75 cells have exact locators and the full source matrix passes editorial review.

## 6. Write boundary

This latest inventory run performed GET requests only. No Papers, Contributions, resources, statements or Comparisons were created or modified in the run. The separate, previously authorized DOI update to existing Paper R2003153 is documented above. Published Comparison v1 remains unchanged.
