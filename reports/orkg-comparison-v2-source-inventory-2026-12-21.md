# ORKG Comparison v2 — source inventory report

**Date:** 2026-12-21  
**Workflow run:** [#50883213150](https://github.com/dan-beranek/api-integr-runner/actions/runs/50883213150)  
**Mode:** read-only; writes_performed = false  
**Status:** completed successfully (READ_ONLY_INVENTORY_COMPLETE)

## 1. Summary

The run checked 25 source/version identifiers against ORKG Paper records, read six known DIO/ODI Paper records by ID, and inspected three known non-Paper resources.

| Check | Result |
|---|---:|
| Source/version candidates checked | 25 |
| Exact DOI matches | 6 |
| Title-only matches | 2 |
| No DOI/title match in the query | 17 |
| Known DIO/ODI Paper records read | 6 |
| Known Paper titles matching the script's initial expected titles | 5 |
| Known non-Paper resources read | 3 |
| Non-Paper labels matching the script's initial expected labels | 1 |

**Important interpretation:** “No DOI/title match” was not proof that no existing work record exists. The first run used an obsolete expected title for DIO-MF and therefore missed the already-existing Paper R2003153 in the title lookup. The script has since been corrected on main to use the exact title returned by ORKG. Similarly, two Reference Model resource labels were more explicit than the script's initial expectation. These were expectation mismatches, not evidence of duplicate or missing Reference Model resources.

## 2. Existing DIO/ODI Paper records

| ORKG Paper | Observed title | DOI identifiers observed | Use in v2 |
|---|---|---|---|
| [R2000437](https://orkg.org/paper/R2000437) | Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search | 10.13140/RG.2.2.17127.41120; 10.5281/zenodo.23305929 | Reuse for the existing SEO/AIO/DIO profiles; five Contributions are already attached |
| [R2000463](https://orkg.org/paper/R2000463) | The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions | 10.2139/ssrn.7396398; 10.5281/zenodo.22257503; 10.5281/zenodo.22257504; 10.5281/zenodo.22416026; 10.6084/m9.figshare.33420025 | Reuse for entity-resolution and identity reconstruction claims |
| [R2000482](https://orkg.org/paper/R2000482) | Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity | 10.13140/RG.2.2.10967.43682; 10.2139/ssrn.7582778; 10.5281/zenodo.23226205; 10.6084/m9.figshare.34231965 | Reuse for MVDIO, Referential Continuity and Identity-Preserving Constraints |
| [R2000524](https://orkg.org/paper/R2000524) | From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO) | 10.13140/RG.2.2.12094.65603; 10.2139/ssrn.7590979; 10.5281/zenodo.23269323; 10.6084/m9.figshare.34327851 | Reuse for the Reconstruction Failure Mode taxonomy |
| [R2001008](https://orkg.org/paper/R2001008) | Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution | 10.48550/arXiv.2610.37407 | Optional application context; no need to create a second Paper for the historical Zenodo v1 title match |
| [R2003153](https://orkg.org/paper/R2003153) | From Metric Values to Configurations: A Multi-Metric Methodology for Observing Digital Identity Representations within Digital Identity Optimization (DIO) | 10.13140/RG.2.2.13999.37285 | Existing DIO-MF Paper; use this ID, not a duplicate Paper |

### DIO-MF metadata reconciliation

The current repository identifies DIO Measurement Methodology v0.1.0 with:
- Concept DOI: [10.5281/zenodo.25141903](https://doi.org/10.5281/zenodo.25141903)
- Version DOI: [10.5281/zenodo.25141904](https://doi.org/10.5281/zenodo.25141904)

ORKG Paper R2003153 currently exposes only the ResearchGate DOI 10.13140/RG.2.2.13999.37285 in its DOI identifier array. Its publication URL points to the methodology full-text page. The first inventory script searched for the obsolete title “DIO Measurement Framework”; the actual Paper title returned by ORKG is the longer title shown above. The inventory script has now been corrected to match this exact Paper title.

**Recommended correction, not yet performed:** update only the identifiers.doi array of Paper R2003153 to include the verified DIO-MF Concept DOI and v0.1.0 Version DOI while retaining the existing ResearchGate DOI. Do not create another Paper and do not replace the publication URL with a DOI. The candidate DOI 10.5281/zenodo.25264409 remains unverified and must not be added.

## 3. Existing non-Paper DIO/ODI resources

| ORKG resource | Actual label | URI | Interpretation |
|---|---|---|---|
| [R2000442](https://orkg.org/resource/R2000442) | Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition | — | Existing Dataset resource; correct source artifact, not a Paper |
| [R2001013](https://orkg.org/resource/R2001013) | DIO/ODI Reference Model (concept DOI) | https://doi.org/10.5281/zenodo.23272897 | Existing work-level Reference Model resource |
| [R2001055](https://orkg.org/resource/R2001055) | Daniel Beránek (2026) — DIO/ODI Reference Model (Version 0.9.0, software release) | https://doi.org/10.5281/zenodo.24085589 | Existing version-level software release resource |

These resources should be reused as typed artifacts / references. They must not be converted into Paper records solely to fit a comparison reference list.

## 4. Independent literature not yet represented in ORKG

The read-only inventory did not find Paper records by DOI or exact title for these independent sources:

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
| Vishwakarma, Kumar & Jamidar (2026), What Gets Cited: Competitive GEO in AI Answer Engines | [10.1145/3805712.3808445](https://doi.org/10.1145/3805712.3808445) | Citation selection in controlled competitive retrieval |
| Moslemi et al. (2026), Heterogeneity in Entity Matching: A Survey and Experimental Analysis | [10.1016/j.datak.2026.102575](https://doi.org/10.1016/j.datak.2026.102575) | Independent entity-matching taxonomy and evidence |
| Li et al. (2023), Entity Alignment for Temporal Knowledge Graphs via Adaptive Graph Networks | [10.1016/j.knosys.2023.110631](https://doi.org/10.1016/j.knosys.2023.110631) | Temporal entity alignment context |
| Noy et al. (2019), Industry-Scale Knowledge Graphs: Lessons and Challenges | [10.1145/3329781.3332266](https://doi.org/10.1145/3329781.3332266) | Industry-scale knowledge-graph integration context |
| Classifying and Addressing the Diversity of Errors in Retrieval-Augmented Generation Systems (2025) | [arXiv:2510.13975](https://arxiv.org/abs/2510.13975) | Independent RAG error taxonomy; not interchangeable with DIO failure modes |

The two GEO identifiers (KDD DOI and arXiv DOI) refer to the same scholarly work and should normally be consolidated into one ORKG Paper with both DOI identifiers, not entered as two independent comparison profiles.

## 5. Recommended ORKG build strategy

1. Reuse existing DIO/ODI Paper records and artifacts above.
2. Reconcile R2003153's DOI identifiers as a separate guarded metadata update.
3. Create ORKG Paper records only for independent sources that will be used in the final 15×5 comparison or its long source description. Prefer one Paper per scholarly work, retaining multiple version/publication DOIs when appropriate.
4. Create only five profile Contributions for the five visible comparison columns: SEO, GEO, Answer Engine Optimization, source-scoped AIO*, DIO. Additional papers support cell-level claims; they do not automatically become columns.
5. Keep all source-specific citations and locators in the comparison cells / contribution descriptions and Comparison reference list.
6. Run read-back verification after every write. Do not publish a new Comparison until the 75 cells have exact locators and the full source matrix passes editorial review.

## 6. Write boundary

This inventory run performed GET requests only. No Papers, Contributions, resources, statements, Comparisons, DOI identifiers or publication metadata were created or modified. Published Comparison v1 remains unchanged.
