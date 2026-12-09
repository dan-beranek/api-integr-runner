# MVDIO ORKG publication

Manual production workflow for the MVDIO preprint. The publisher validates the Zenodo record and all existing ORKG identities before the first write, then creates/reuses the Paper, DOI literals, 12 bibliography targets, and verifies each statement by production read-back.

It models the Manifest as both the explicit `based on` target and a bibliographic `cites` target because those are distinct relations declared by the work's metadata and References section.

Vocabulary concept identity is resolved solely through ORKG's exact resource-URI filter. The canonical URI selects the resource; the expected label and ORKG concept class are integrity checks. Same-label legacy resources without the requested URI are neither reused nor treated as blockers: a distinct URI-identified concept resource is created. URI collisions or mismatched read-back data still fail closed.

It also creates/reuses the shared `Identity Collapse` concept resource and links both MVDIO and the existing Crisis of Entity Resolution Paper to it using the ORKG `addresses` predicate. This is a conceptual relation, not a citation or derivation relation.

The three secondary identifiers (SSRN, ResearchGate, Figshare) are recorded as DOI literals. The Zenodo related-identifier metadata is preflighted for the three `is identical to` records and the Manifest `is derived from` record. No unsupported ORKG equivalence predicate is guessed.

Run only from GitHub Actions → ORKG Publish MVDIO → Run workflow. The workflow is manual-only and never starts on merge.
