# SocioPortal API integration

## Current scope: read-only authentication check

- API base: `https://api.socioportal.org`
- Documentation: https://api.socioportal.org/documentation
- Credential: repository secret `SOCIOPORTAL_API_KEY`
- Authentication header: `Authorization: apikey token=<key>`
- Smoke-test request: `GET /ontologies?page=1&pagesize=1&display=acronym,name`
- Workflow: `.github/workflows/socioportal-api-check.yml`
- Script: `scripts/socioportal_api_check.py`

The check is deliberately read-only. It verifies that the API accepts the configured credential, returns a parseable JSON ontology collection, and checks whether the planned acronym `DIO-ODI` already exists. A 404 from the exact ontology lookup is recorded as `AVAILABLE`; a 200 is recorded as `IN_USE`. It does not create an ontology, create a submission, upload a vocabulary, or modify metadata.

The API key is read from the runner environment, sent in the Authorization header, and never printed, persisted, or passed as a query parameter. The report contains only the authentication outcome and minimal collection counts.

## Publication workflow and submission contract

The OntoPortal API implementation documents two distinct write operations:

- `POST /ontologies` creates the ontology record. The model requires a unique acronym, unique name, and at least one existing `administeredBy` user.
- `POST /ontologies/{acronym}/submissions` creates a version submission. The submission requires a syntax/language identifier, release date, contact object, description, and either an uploaded file or a remotely retrievable `pullLocation`.

The adapter will use `pullLocation` rather than multipart upload. The server validates that the remote URL is reachable and queues the submission parser. The two operations will remain separate so that failure during parsing does not trigger a second ontology record creation.

### DIO/ODI target profile

- Acronym: `DIO-ODI` (verified available by read-only API lookup).
- Name: `DIO/ODI Reference Vocabulary`.
- Ontology URI: `https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary`.
- Preferred namespace URI: `https://vocab.danielberanek.cz/dio-odi/#`.
- Preferred namespace prefix: `dio-odi`.
- Landing page: `https://vocab.danielberanek.cz/dio-odi/`.
- Turtle distribution / submission `pullLocation`: `https://vocab.danielberanek.cz/vocabulary/dio-odi-skos.ttl`.
- Version: `0.2.2`; release date: `2026-11-09`.
- Format: SKOS, serialized as Turtle. The live instance's format identifier must be read back before submission.
- License: CC BY 4.0, `https://creativecommons.org/licenses/by/4.0/`.
- Administrator: the SocioPortal user mapped to the author's ORCID `0009-0004-0050-0264`; email match is only a fallback if the account has not stored the ORCID.
- Contact: Daniel Beránek, using the public contact address published on the author's own website.

The source URL is the DCAT distribution URL from the canonical vocabulary metadata, not a guessed path below the landing page. The canonical SKOS source remains authoritative. The adapter must not mint replacement concept URIs, rewrite the vocabulary hierarchy, or transform resolver links into identity-equivalence statements.

### Preflight and publication workflow

- Read-only preflight: `.github/workflows/socioportal-publication-preflight.yml`.
- Publisher: `.github/workflows/socioportal-publish.yml`.
- Adapter: `scripts/socioportal_publish.py`.

The preflight checks API access, acronym and name availability, administrator identity, GET and HEAD reachability of the source URL, SKOS concept count/version/ConceptScheme structure, and availability of the live OpenAPI document. It never writes to SocioPortal and does not print contact e-mail values.

The publication workflow runs unit tests first. On a pull request, it runs tests only. On merge to `main` or a manual dispatch, it performs the two publication steps in order:

1. Create the public ontology record using `POST /ontologies`, assigning it to the SocioPortal account matched by ORCID.
2. Submit version 0.2.2 using `POST /ontologies/DIO-ODI/submissions`, `hasOntologyLanguage=SKOS`, the canonical `URI`, release metadata, the public author contact and the canonical `pullLocation`.

Each step verifies the resource with a subsequent GET. The submission step checks for an existing version 0.2.2 before posting and polls the parser status for `RDF`. The workflow never changes or deletes an existing record and never repeats a POST blindly after an indeterminate response.

The live `/openapi.json` endpoint responds successfully but does not expose route-level path definitions. The request contract is therefore pinned in the adapter from the OntoPortal API implementation and its controller tests; the live workflow independently verifies the actual instance behavior.

## Safety boundary

The publisher has only two write operations: create the new ontology record and create its first version submission. There is no update or delete operation. If a submission fails during parsing, the workflow reports the failure and leaves the original submission available for inspection rather than creating a duplicate version.

A separate read-only workflow, `.github/workflows/socioportal-submission-status.yml`, runs `python scripts/socioportal_publish.py inspect_submission`. It reads the exact version 0.2.2 record and returns its current parser statuses without creating, changing, or deleting anything. When the status is not yet `RDF`, it also attempts to read the ontology administrator log (`GET /ontologies/DIO-ODI/admin/log?severity=ERROR,INFO`) to distinguish a queued parser from a reported error. Log messages are redacted for e-mail addresses and credential-like values before being written to Actions output. Use it to re-check a pending submission later.
