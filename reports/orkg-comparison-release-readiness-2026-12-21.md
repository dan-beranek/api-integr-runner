# ORKG Comparison release-readiness dossier

**Snapshot date:** 2026-12-21  
**Comparison:** [R2004571 — SEO, AIO, and DIO as Characterized in Beránek (2026), Chapter 2](https://orkg.org/resource/R2004571)  
**Status:** technically and semantically verified; unpublished; awaiting human final review.

## 1. Comparison record

The ORKG Comparison is a RESOURCE_COMPARISON with three source-scoped Contribution profiles, in this order:

| Approach | ORKG profile | Canonical concept |
|---|---|---|
| SEO | [R2004568](https://orkg.org/resource/R2004568) | [R2004566 — Search Engine Optimization (SEO)](https://orkg.org/resource/R2004566) |
| AIO | [R2004569](https://orkg.org/resource/R2004569) | [R2004567 — AI Optimization (AIO)](https://orkg.org/resource/R2004567) |
| DIO | [R2004570](https://orkg.org/resource/R2004570) | [R2000483 — Digital Identity Optimization](https://orkg.org/resource/R2000483) |

All three profiles are attached to the source Paper [R2000437](https://orkg.org/resource/R2000437), “Digital Identity Optimization (DIO): A Conceptual Framework for Entity-Based Visibility in the Age of AI-Mediated Search”, version 1.1.0, DOI [10.5281/zenodo.23305929](https://doi.org/10.5281/zenodo.23305929).

The structured Comparison has **10 dimensions and 30 values** (3 approaches × 10 dimensions). Each cell carries an individual section/page locator and evidence classification:
- **P** — close paraphrase;
- **I** — interpretation or synthesis.

The dimensions are: primary optimization object; visibility locus; optimization objective; approach; boundedness; transparency; measurability; intervention scope; correction of the failure described; skill requirements.

The latest strict release gate checked that all 30 Comparison cells exactly match the corresponding literals in the three source Contributions, that every cell has a section/page locator and P/I marker, and that source order, concepts, citations and authorship are correct.

## 2. Semantic safeguards already encoded

The Comparison description and profile descriptions explicitly guard against common interpretation errors:

- The three profiles are source-scoped characterizations, not universal definitions of SEO, AIO or DIO.
- DIO optimizes an entity’s distributed digital identity, **not the entity itself**.
- AIO is an editorial umbrella **within this Comparison only**; GEO and AEO remain distinct related terms, not synonyms.
- First-, second- and third-generation labels are editorial positioning, not historical periods, maturity levels or replacements.
- The Section 2.3 complexity argument is summarized separately and is explicitly not represented as a formal or measured ordinal scale.
- The Comparison is a conceptual synthesis, not a systematic literature review, empirical benchmark or superiority assessment.

The Comparison is linked to its source Paper through a directional “based on” relation, and has machine-readable subject links to SEO, AIO, DIO, GEO, AEO, Information Science, Entity Resolution and Knowledge Graph. It directly compares the three source Contributions.

## 3. Wider DIO/ODI graph reachable from the Comparison

### DIO and ODI

- [DIO concept R2000483](https://orkg.org/resource/R2000483) — **P234002 operationalizes** → [ODI concept R2001034](https://orkg.org/resource/R2001034). This is an explicitly directional, authorial interpretation of the applied-discipline / theoretical-meta-layer distinction.
- The canonical Semantic Connectome [R2000486](https://orkg.org/resource/R2000486) has six parts: Entity, Representation, Interpretation, Trust, Relationship and Reconstruction. The six parent→child and six child→parent edges use ORKG P17 “has part” and P49028 “is part of”.
- The DIO profile R2004570 retains seven recommended readings and is directly classified under Entity Resolution and Knowledge Graph, concepts expressly named in its Approach value.

### Intellectual lineage in media studies

The 2011 thesis [R2005069](https://orkg.org/resource/R2005069), “Reartikulace konceptů ideologie a hegemonie v rámci mediálních studií”, has 19 unique Cites targets. Its distinct contribution [R2005070](https://orkg.org/resource/R2005070) is linked to DIO through **P234001 conceptual precursor of** as a retrospective, author-attributed provenance relation—not as a formal citation, identity or exclusive derivation.

The graph contains URI-identified nodes for Ideology, Cultural Hegemony, Discourse, Cultural Representation and Semiotics. Hall’s three separately cited chapters—Introduction, The Work of Representation and The Spectacle of the Other—are chapter resources linked to the edited volume with Stuart Hall represented as editor, not falsely as sole author. The Cultural Representation concept is kept distinct from the DIO dimension called Representation.

### Reconstruction failure and RAG

The Reconstruction Failure Mode taxonomy [R2000526](https://orkg.org/resource/R2000526) has a verified **1→4→8** hierarchy: one root, four branches, eight leaf failures, twelve “has subcategory” edges.

The RAG application mapping [R2005099](https://orkg.org/resource/R2005099) has:
- seven URI-identified process stages;
- eight DIO reconstruction-failure targets;
- all **26** stage→failure relations read-back verified using ORKG-local predicate **P234004 “may contribute to”**.

MayContributeTo is deliberately non-deterministic: a stage may contribute to circumstances in which a failure becomes possible or more likely. It does not assert necessary or sufficient causation, entailment or deterministic production of a failure.

### Measurement methodology and agentic ER

- DIO Measurement Methodology [R2003153](https://orkg.org/resource/R2003153) is classified against DIO, Entity, Representation, Referential Continuity, Distributed Digital Representational State and Entity Resolution.
- Agentic ER architecture mapping [R2001010](https://orkg.org/resource/R2001010) is linked to its source paper [R2001008](https://orkg.org/resource/R2001008) with **P234003 “formalizes architecture specified in”**.
- The Agentic ER paper and mapping are classified under Entity Resolution, Reconstruction Failure Mode and Identity-Preserving Constraints.

## 4. Integration and validation

The DIO/ODI Reference Model’s ORKG integration registry now distinguishes:
- canonical RDF property correspondences (hasPart, isPartOf, narrower);
- ORKG-local conceptual extensions (P234002, P234003);
- application relation-type mappings, including map:MayContributeTo → ORKG-local P234004.

The latter is recorded separately as an application relation-type mapping because the source is a SKOS Concept describing a relation type, not an RDF property. It is not treated as part of the canonical DIO/ODI Reference Vocabulary or as an owl:equivalentProperty assertion.

Relevant successful validations:

- [Comparison publication-readiness audit](https://github.com/dan-beranek/api-integr-runner/actions/runs/50705550056) — all 30 cells and three source profiles.
- [Strict Comparison release gate](https://github.com/dan-beranek/api-integr-runner/actions/runs/50706302953) — **34/34 checks passed**, including direct Entity Resolution and Knowledge Graph subjects on the DIO profile and Comparison.
- [Full cross-branch graph integrity audit](https://github.com/dan-beranek/api-integr-runner/actions/runs/50706881578) — **43/43 checks passed** across Comparison, DIO/ODI, Semantic Connectome, reconstruction-failure taxonomy, RAG, media-theory lineage, Hall chapter/editor records, DIO-MF and Agentic ER.
- [RAG mapping materialization](https://github.com/dan-beranek/api-integr-runner/actions/runs/50704687036) — 26/26 assertions read-back verified; a second idempotent run also succeeded.
- [Reference Model validation](https://github.com/dan-beranek/dio-odi-reference-model/actions/runs/50706258288) — source/unit tests, projection reproducibility, release integrity and public endpoint/MIME checks passed.
- [Reference Model GitHub Pages deployment](https://github.com/dan-beranek/dio-odi-reference-model/actions/runs/50706256649) — successful build and deployment.

## 5. Publication state and remaining human decision

The Comparison currently remains **unpublished** (published=false; no published versions; no DOI assigned). No publish endpoint has been called.

The technical release gate recommends:

**READY FOR HUMAN FINAL REVIEW — DO NOT PUBLISH AUTOMATICALLY.**

The prepared publication metadata is stored in [orkg-comparison-publish-metadata-2026-12-21.json](orkg-comparison-publish-metadata-2026-12-21.json). It provides the proposed subject, the exact existing Comparison description, author identity and ORCID, and a DOI recommendation; the `assign_doi` value intentionally remains undecided pending explicit human choice.

The ORKG workflow documented by the Academy is: open the Comparison, choose **Actions → Publish**, enter the required metadata (subject, description and authors), optionally assign a DOI, then publish. After publication, a Comparison is permanent; revisions require a newer version. See the [ORKG Comparison Course](https://academy.orkg.org/courses/comparison-course.html) and the [ORKG Comparisons API documentation](https://orkg.readthedocs.io/en/latest/client/comparisons.html).

The remaining human step is an editorial sign-off on the Comparison’s source-attributed wording and the intended use of its generational framing, followed by the explicit choice to assign a DOI and the publication action in ORKG. The graph, table structure, source provenance and semantic guardrails are already in place and read-back verified.
