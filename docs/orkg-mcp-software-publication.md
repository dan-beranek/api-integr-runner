# ORKG — DIO/ODI MCP software record

## Scope and identity model

The publisher adds a structured ORKG representation of the DIO/ODI MCP software work and its archived releases. It keeps two identity levels separate:

- **Concept DOI** — 10.5281/zenodo.24123228 identifies the software work across versions.
- **Version DOIs** — identify fixed, archived release snapshots.

The public ORKG Software class is used for the persistent software record and each separately archived release. The publisher does not create a generic “Model Context Protocol” concept node: that would conflate the protocol with this particular DIO/ODI software implementation.

## Archived releases

Only the three confirmed, published Zenodo software records are projected:

| Version | Version DOI | Publication date | Zenodo record |
|---|---|---|---:|
| 0.1.1 | 10.5281/zenodo.24123229 | 2026-11-11 | 24123229 |
| 0.1.5 | 10.5281/zenodo.24883911 | 2026-12-06 | 24883911 |
| 0.1.6 | 10.5281/zenodo.25073686 | 2026-12-10 | 25073686 |

The publisher verifies every Zenodo record before authenticating to ORKG: publication state, title, version, version DOI, Concept DOI, concept record ID, publication date, Software resource type, and creator ORCID. A metadata change stops the run before any graph write.

## ORKG resources and metadata

One persistent software resource is identified by the Concept DOI URI:

- **DIO/ODI MCP (concept DOI)** — https://doi.org/10.5281/zenodo.24123228

Three version resources use their version-specific DOI URIs and labels that distinguish each archived release.

The persistent software resource receives:

- P26 — Concept DOI;
- P49000 — code repository (xsd:anyURI);
- url — service homepage, MCP endpoint, and RFC 9727 API Catalog;
- description — concise service description.

Each release resource receives its version, DOI, DOI URL, publication date, and Author relation to the existing ORKG Author resource R2000438 (Daniel Beránek).

The v0.9.0 Reference Model record R2001055 is deliberately verified as an existing **classless** resource. The publisher does not add a Software class to it.

## Graph projection

The release graph contains 19 expected edges:

| Relationship | Direction | Count |
|---|---|---:|
| has published version | MCP concept DOI → each archived release | 3 |
| isNewVersionOf | v0.1.5 → v0.1.1; v0.1.6 → v0.1.5 | 2 |
| isSupplementTo | each release → Reference Model v0.9.0 (R2001055) | 3 |
| Cites | each release → Reference Model v0.9.0, Taxonomic Note (R2000524), and Commit-Boundary paper (R2001008) | 9 |
| related to | v0.1.6 → Reference Vocabulary (R2001050) and Agentic ER architecture mapping (R2001010) | 2 |
| **Total** | | **19** |

The two additional links are deliberately limited to v0.1.6: this release's MCP service exposes both canonical data resources. They use ORKG's existing **related to** predicate (P15001), already used for the Commit-Boundary paper's link to the architecture mapping. The publisher validates both target identities and checks for duplicate edges before writing. Earlier archived releases are not retroactively assigned these relationships.

The isSupplementTo relation is retained separately from the explicit Cites relations; one does not replace the other.

## Preflight, idempotency, and verification

Before the first write, the publisher:

1. Verifies all three Zenodo records and their shared Concept DOI.
2. Verifies the Software class, the required ORKG predicates, and all pinned target resources.
3. Resolves existing MCP resources by exact DOI URI and checks their label and Software class. A label-only match is never adopted.
4. Resolves all required literals and checks existing property values for conflicts.
5. Checks every relationship whose two endpoints already exist and rejects duplicate expected edges.

The publisher then creates only missing resources, literals, and statements. Every new resource, literal, and statement is read back. A final integrity pass verifies the exact resource identities, all metadata values, and one unique statement for every expected edge.

It does not delete or rewrite unrelated graph content, run automatically on push, or retry a failed write. If a run fails after the first write, inspect the ORKG graph before retrying; the publisher is designed to reuse verified resources and exact existing edges.

## Manual production run

GitHub Actions workflow: **ORKG Publish DIO/ODI MCP Software**.

The workflow is triggered only through workflow_dispatch. It runs the publisher tests and then the production publication using the repository secrets ORKG_EMAIL and ORKG_PASSWORD.

CI validates syntax and mocked behavior only. It never authenticates to ORKG or writes to the production graph.
