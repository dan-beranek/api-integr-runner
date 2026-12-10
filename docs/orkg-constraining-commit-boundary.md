# ORKG publication plan: Constraining the Commit Boundary (arXiv v2)

## Publication identity

- **Title:** Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution
- **Author:** Daniel Beránek
- **Primary DOI:** 10.48550/arXiv.2610.37407
- **Selected version:** v2
- **Version-specific URL:** https://arxiv.org/abs/2610.37407v2
- **Initial submission:** 2026-10-27
- **v2 date:** 2026-11-05
- **Selected ORKG publication date:** 2026-11-05
- **arXiv record:** https://arxiv.org/abs/2610.37407

The DOI identifies the arXiv work record, not a version-specific snapshot. The ORKG Paper must therefore carry the explicit version value **v2** and link to the immutable version URL ending in **2610.37407v2**. The publication date stored in this version-specific Paper record is the v2 date (2026-11-05); the initial arXiv submission date (2026-10-27) is preserved separately in the publisher verification output and this documentation.

The arXiv API preflight verifies the title, versioned identifier, first-submission date, and latest version date before any ORKG write. If the returned record is no longer v2, the publisher fails closed.

External catalogues and mirrors which still display v1 are not treated as distributions of v2. The publisher does not add v1 as a parallel copy or silently substitute another version.

## Independent research contribution

This Paper is not modeled as a sequential continuation or a derivative of the previously published DIO/ODI Papers. Its own research problem is the authorization of persistent identity-changing mutations in Agentic Entity Resolution.

The central risk is a possible feedback-path effect: an erroneous identity hypothesis conditions evidence retrieval, and the resulting observations may then appear to confirm the hypothesis without independently establishing the intended referent. The paper calls this analytical construct **Apparent Verification**.

The paper's contribution is not a new entity-matching algorithm, generic authorization gate, provenance mechanism, transaction-versioning primitive, or end-to-end agent controller. Its principal contribution is a **DIO/ODI diagnostic-to-constraint mapping**: selected reconstruction-failure distinctions are translated into explicit, domain-configured constraints and mutation-specific propositions. An abstract two-phase Supervisor then separates evidence available for Planner reasoning from evidence eligible to authorize a protected persistent mutation.

The two phases are:

1. **Pre-execution authorization:** derive required propositions from the proposed mutation and versioned policy, bind operation scope and relevant state versions, and authorize only the permitted action class.
2. **Post-execution validation and commit:** assess the candidate against the bound propositions, evidence roles, conflicts, scope, and versions; commit only if the protected invariant passes at the commit point.

The paper distinguishes READ, STAGE_LOCAL, REVERSIBLE_WRITE, and IRREVERSIBLE_WRITE. Reversible writes may only stage into a positively isolated shadow graph; they do not authorize production publication.

## Version-specific change from v1 to v2

The paper retains the same ten-section structure, but v2 makes substantive changes:

- Section 5 tightens the formal contract around claim-specific evidence eligibility, proposition derivation, temporal and policy scope, evidence validation records, and the seven assumptions supporting the conditional guarantee.
- Section 6 expands operation-specific version binding, snapshot consistency, action classification, shadow isolation, and the abstract pre-/post-execution algorithms.
- Section 8 is the largest change. The evaluation protocol adds independent author-team replication, blinding and prior-exposure controls, a taxonomy-neutral evaluation stratum, independent outcome adjudication, fixed counting rules, undefined-metric handling, and a prespecified two-route decision rule with uncertainty calibration.

The expansion of the evaluation protocol is material. v2 should not be treated as a cosmetic revision of v1.

## Terminology and subject selection

### Canonical DIO/ODI concepts

The Paper publisher reuses canonical URIs in the DIO/ODI Reference Vocabulary. The selected set has 19 concepts:

- Digital Identity Optimization; Ontology of Digital Identity; Minimum Viable Digital Identity Optimization.
- Observation Domain; Identity-Preserving Constraints; Referential Continuity.
- Reconstruction Failure Mode and its four branches: Referential Reconstruction Failure, Semantic Coherence Failure, Temporal Reconstruction Failure, and Contextual Adequacy Failure.
- Entity Substitution, Merge Failure, Split Failure, Semantic Fragmentation, Temporal Discontinuity, Temporal Misalignment, Contextual Displacement, and Entity Omission.

The 18 concepts reused by the companion architecture mapping are retained. Entity Omission is added as a Paper subject because the v2 diagnostic analysis discusses it, although the mapping does not use it as an input to its selected constraint-binding relations.

### Selected local architecture concepts

The Paper also exposes seven central constructs from the mapping's own namespace:

| Local term | Role in the paper |
| --- | --- |
| Apparent verification | Analytical construct describing a possible hypothesis-conditioned feedback-path effect |
| Domain-governed constraint-binding function μΩ | Partial design-time mapping from selected diagnostics to domain-configured constraints |
| Domain-configured identity-preserving constraints V_E | Conditions evaluated for a declared entity class, observation context, temporal scope, and mutation class |
| Required proposition set q_m | Mutation-specific identity or continuity propositions derived by the Supervisor |
| Claim-specific evidence promotion | Auditable assessment of evidence eligibility for a particular proposition and context |
| Claim-specific authorization-eligible evidence P_auth(q_m, ω) | Proposition- and context-specific evidence eligibility, not a separate physical repository |
| Protected commit boundary | Enforcement point for the mutation-specific authorization invariant |

These local terms use the namespace https://vocab.danielberanek.cz/mappings/agentic-er-architecture/#. They must not be added to the canonical DIO/ODI Reference Vocabulary merely because they occur in this Paper.

### Why the 120 mapping nodes are not all Paper subjects

The coordinated JSON-LD mapping contains 120 local architecture nodes and 206 qualified relation assertions. The 120 nodes are heterogeneous. They include architecture and context nodes, processes, policy and constraint objects, operations, evidence sets and roles, graph states, variables, assumptions, guarantees, evaluation designs, controls, resources, outcomes, and decision rules. Many are operational state or interface elements, not general research concepts.

The ORKG graph therefore gives subject status only to the 7 selected local constructs above. The full machine-readable model remains the authoritative source for the remaining nodes and relations. Each of its 206 qualified relation assertions carries a source section, interpretation note, epistemic status, and source reference. The map distinguishes specified, assumed, illustrative, canonical-reference, proposed-evaluation, and future-research assertions.

## Native ORKG Contribution for the Paper frontend

The Paper resource's 73 existing direct statements do not by themselves populate the
native `contributions` collection returned by the ORKG Paper API. ORKG's Paper
structure uses the `P31` (`contribution`) edge to attach a resource typed as
`Contribution`. This publisher therefore adds one explicit native Contribution:

- Contribution label: **Commit-Boundary Authorization Guardrail**
- Contribution class: `Contribution`
- Paper edge: `R2001008 --P31--> Contribution`
- Description predicate: `P14`
- Research-problem predicate: `P32`
- Research-problem resource: **Authorization of Persistent Identity-Changing Mutations in Agentic Entity Resolution**, class `Problem`.

The Contribution description summarizes the paper's DIO/ODI-informed diagnostic-to-constraint
mapping and the abstract two-phase Supervisor, while preserving the paper's stated
epistemic limit: this is a conceptual architecture and conditional commit guarantee,
not an implemented runtime system or empirical validation.

This is an additive frontend-structure repair. It does **not** copy or move the 37
citation edges, 26 `hasSubject` edges, author metadata, research fields, or other
existing Paper statements. The only new Paper-level edge is the single `P31`
Contribution link; the summary and research-problem statements live on the separate
Contribution resource. The publisher verifies both the contribution graph and the
`contributions` collection returned by `/api/papers/{paper_id}` before reporting
success.

The native Contribution publication is pending a manual production workflow run
after this publisher change is merged. Until that run succeeds, the public Paper
frontend should not be assumed to have been repaired.

## Coordinated architecture mapping

The paper and mapping form a coordinated research artefact, not one merged ontology:

- The Paper specifies the architecture.
- The mapping formalizes selected internal concepts and qualified functional relations.
- Mapping version: **0.3.1**.
- Landing page: https://vocab.danielberanek.cz/mappings/agentic-er-architecture/
- JSON-LD: https://vocab.danielberanek.cz/mappings/agentic-er-commit-boundary-architecture-mapping.jsonld
- Turtle/RDF: https://vocab.danielberanek.cz/mappings/agentic-er-commit-boundary-architecture-mapping.ttl

The mapping is represented as a separate ORKG **CreativeWork** resource identified by its landing-page URI. The Paper links to it using the neutral ORKG predicate **related to** (P15001). This does not claim that the mapping is derived from, contained in, or identical to the Paper.

The mapping's v0.3.1 metadata aligns public-source provenance to arXiv v2. Its 120 local nodes and 206 qualified relation assertions are unchanged; it reuses the canonical DIO/ODI namespace and explicitly does not modify the Reference Vocabulary.

## ORKG bibliography reconciliation (live API snapshot: 2026-12-10)

The 37 citation entries were checked against the ORKG Resources API before publication. The check used exact URI lookup and title search; records without a URI were additionally checked by their known ORKG resource IDs. The snapshot found **14 existing resources** and **23 references with no matching ORKG resource by URI or title**. The latter may be created by URI only after the publisher repeats its live preflight.

The citation string in the arXiv References section is kept separately from the ORKG resource identity. Existing ORKG labels are not corrected or renamed by this publisher.

| ORKG ID | arXiv citation entry | Actual ORKG label | Actual resource URI | Classes |
| --- | --- | --- | --- | --- |
| R2000464 | Ayoola & Fisher (2022) | `Ayoala & Fisher (2022) — Improving "entity linking" between texts and knowledge bases` | `https://www.amazon.science/blog/improving-entity-linking-between-texts-and-knowledge-bases` | none |
| R2000472 | Cemri et al. (2025) | `Cemri et al. (2025) — Why Do Multi-Agent LLM Systems Fail?` | `https://neurips.cc/virtual/2025/poster/121528` | none |
| R2000514 | Christophides et al. (2020) | `Christophides et al. (2020) — An Overview of End-to-End Entity Resolution for Big Data` | `https://doi.org/10.1145/3418896` | none |
| R2000518 | ISO/IEC (2025) | `ISO/IEC (2025) — ISO/IEC 24760-1:2025: Information security, cybersecurity and privacy protection — A framework for identity management — Part 1: Core concepts and terminology` | `https://www.iso.org/standard/24760-1` | none |
| R2000520 | Lee & See (2004) | `Lee & See (2004) — Trust in Automation: Designing for Appropriate Reliance` | `https://doi.org/10.1518/hfes.46.1.50_30392` | none |
| R2000465 | Provatorova et al. (2021) | `Provatorova et al. (2021) — Robustness Evaluation of Entity Disambiguation Using Prior Probes: the Case of Entity Overshadowing` | `https://doi.org/10.18653/v1/2021.emnlp-main.820` | none |
| R2000521 | Talburt & Zhou (2015) | `Talburt & Zhou (2015) — Entity Information Life Cycle for Big Data` | `https://doi.org/10.1016/C2013-0-18748-X` | none |
| R2000467 | Wang et al. (2025) | `Wang et al. (2025) — Match, Compare, or Select? An Investigation of Large Language Models for Entity Matching` | `https://aclanthology.org/2025.coling-main.8/` | none |
| R2000522 | Weick, Sutcliffe & Obstfeld (2005) | `Weick, Sutcliffe & Obstfeld (2005) — Organizing and the Process of Sensemaking` | `https://doi.org/10.1287/orsc.1050.0133` | none |
| R2000468 | Zaporojets et al. (2022) | `Zaporojets et al. (2022) — TempEL: Linking Dynamically Evolving and Newly Emerging Entities` | `https://doi.org/10.52202/068431-0135` | none |
| R2000463 | Crisis of Entity Resolution | `The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions` | null | Paper |
| R2000442 | Manifest Dataset | `Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition` | null | Dataset |
| R2000482 | MVDIO | `Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity` | null | Paper |
| R2000524 | Taxonomic Note | `From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)` | null | Paper |

Four URI-identified records have a label different from the citation wording (Ayoola & Fisher, ISO/IEC 24760-1, Provatorova et al., and Talburt & Zhou). The Crisis, Manifest, MVDIO, and Taxonomic Note resource records have `uri: null`; their DOI identifiers are stored in the work metadata, not in the generic ORKG resource URI field. The Crisis resource currently reports `visibility: UNLISTED`; this publisher treats that as existing ORKG state and does not change it.

The other 23 references returned no match in the API's exact-URI and title searches at the time of this audit. In the absence of an exact URI match, the publisher creates a neutral bibliography resource using the citation label and source URI. It does not adopt a title-only match, because a label is not a stable identity key.

The 23 references without a match at this snapshot are: Altman (1999), Barlaug (2023), DIO/ODI Reference Vocabulary, DIO/ODI Reference Model, Brunner & Stockinger (2020), Li et al. (2024) / BoostER, Li et al. (2020) / Deep Entity Matching, Papadakis et al. (2026) / AgenticER, Weng et al. (2026) / ARGUS, Xian et al. (2025), Zeakis et al. (2023), ISO 17442-1:2020, GLEIF / LEI, Zhu & Wang (2026), Zhu et al. (2026), W3C SHACL, W3C PROV-O, Santos-Grueiro (2026), Aldinucci et al. (2026) / Hard-KLAIM, Zhang et al. (2026) / AGATE, Wu et al. (2026) / EBL-Core, Zheng & Yang (2026) / CONTINUITY, and Arasu, Ré & Suciu (2009) / Dedupalog.

## ORKG graph policy

The publisher creates or reuses one Paper resource and one separate mapping **CreativeWork** resource.

Paper metadata:
- DOI: 10.48550/arXiv.2610.37407
- URL: https://arxiv.org/abs/2610.37407v2
- Version: **v2**
- Publication/version date: **2026-11-05**
- Native Paper author metadata: existing Author resource **R2000438**
- Research fields: Artificial Intelligence (R133), Information Science (R278), Semantic Web (R141823).
- Bibliographic citations: exactly the 37 entries in the v2 References section.
- Subjects: 19 canonical DIO/ODI concepts plus 7 selected mapping-local concepts.
- Coordinated mapping: one **related to** edge to the mapping **CreativeWork**.

For every pre-existing bibliography resource, the publisher verifies the recorded ORKG ID, actual label, actual URI (including `null`), and actual class set. The citation label remains the source-paper wording; the ORKG label is preserved as returned by the API. URI-identified resources discovered during a later live preflight are reused by exact URI even if their ORKG label differs; duplicate URI matches fail closed. No existing resource is renamed or otherwise mutated.

The four existing DIO/ODI works appearing in the bibliography are cited using existing ORKG resources:
- Crisis of Entity Resolution: **R2000463**
- Manifest Dataset: **R2000442**
- MVDIO: **R2000482**
- Taxonomic Note: **R2000524**

They are citations, not automatically derivation sources. In particular, the publisher must not create **based on** (wikidata:P144) or **is part of** (P49028) relations from the Paper to those works or to the mapping. The relationship to prior DIO/ODI work is represented by the actual bibliography and the explicit mapping's reuse of canonical concepts, not by an unsupported derivation claim.

## Claims, assumptions, and limitations to preserve

The architecture is conceptual, not implemented or empirically validated. Its conditional commit property depends on seven stated assumptions:

1. Domain-policy adequacy.
2. Correctness of claim-specific evidence promotion.
3. Fail-closed authorization.
4. Enforced and conservative mutation classification.
5. Supervisor-derived authorization propositions.
6. Scope and version integrity.
7. Integrity of recorded evidence basis and eligibility.

A successful PASS means that the configured contract was satisfied; it does not prove that the underlying evidence is semantically true or that the policy is universally adequate.

The architecture does not prevent an erroneous Planner hypothesis or hypothesis-conditioned retrieval. Dependency-aware evidence lineage and broader feedback-flow control are future research, not delivered capabilities.

The proposed evaluation compares unconstrained Agentic ER, conventional identifier/default-deny rules, a generic authorization boundary, and the DIO/ODI-informed Challenger. Its outcome measures include Policy-Enforcement Violation Rate (PEVR), Referentially False Commit Rate (RFCR), Safe Resolution Coverage (SRC), Unwarranted Abstention Rate (UAR), False Positive Intervention Rate (FPIR), Precision/Recall/F1, commit-integrity measures, and Cost per Correct Resolution (CCR). These are proposed measures, not reported empirical results.

## Interrupted publication and resumable recovery (10 December 2026)

The first production attempt (GitHub Actions run [48554275088](https://github.com/dan-beranek/api-integr-runner/actions/runs/48554275088)) stopped during version-literal resolution after creating the Paper and companion mapping resources. The run did not complete the publication graph and must not be blindly repeated.

The observed ORKG state was inspected through the public API:

- **Paper:** `R2001008`, with the exact approved title and `Paper` class.
- **Native author metadata:** Paper statement `S6839106` points through `hasAuthors` to List `R2001009`; the List contains exactly one `hasListElement` statement (`S6839105`) to the configured author `R2000438` (Daniel Beránek).
- **Paper DOI:** statement `S6839107` uses literal `L4128011` with `10.48550/arXiv.2610.37407`.
- **Paper version URL:** statement `S6839108` uses literal `L4128012` with `https://arxiv.org/abs/2610.37407v2`.
- **Companion mapping:** `R2001010`, typed `CreativeWork`, with the exact canonical landing-page URI. It had no statements at the time of inspection.
- **Version literal collision:** ORKG returned two existing literals with the exact value `v2` and datatype `xsd:string`: `L1073422` (created 22 July 2023) and `L1269027` (created 6 September 2024). Both were already used as ordinary description values on unrelated resources. They have the same RDF literal value; the resumed publisher verifies both read-backs and deterministically reuses the earliest existing literal, rather than creating a third copy.

The publisher's resumable preflight now explicitly validates the native `hasAuthors → List → hasListElement` structure before accepting an existing Paper. This preserves the native ORKG Paper author metadata and prevents a retry from treating its own prior partial write as an unexpected graph edge. Existing DOI and URL statements are reused through normal exact-value and statement checks. The already-created Paper, mapping, bibliography resources, and URI-identified subjects are resolved again rather than recreated.

No resource is deleted, renamed, relabeled, or assigned an inferred `based on` or `is part of` relation as part of recovery. The workflow remains a manually dispatched production publisher; a new run is appropriate only after the recovery code passes CI and the PR is merged.

## Publisher behavior

The publisher is manual (workflow_dispatch) and production-writing only when explicitly run by the repository owner.

Before the first write it:
1. Verifies the arXiv Atom record still identifies the expected v2 and dates.
2. Authenticates to ORKG and verifies Paper, CreativeWork, concept, author, research-field and predicate identities.
3. Checks title and DOI collisions.
4. Resolves all 37 citations by their audited ORKG resource ID or exact URI; it preserves actual ORKG labels separately from the source citation labels and reuses exact-URI matches without renaming them.
5. Resolves all 26 subject concepts by canonical URI.
6. Checks that an existing Paper or mapping resource contains only the approved partial graph and no conflicting based-on or is-part-of edge.

The publisher then writes idempotently and verifies every statement by read-back. It preserves the native ORKG Paper author metadata through the shared author helper. If execution fails after the first write, inspect the Paper and mapping resources before any retry; the publisher does not perform destructive cleanup or automatic retries.
