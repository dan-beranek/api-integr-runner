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

### Preflight

Workflow: `.github/workflows/socioportal-publication-preflight.yml`.

The preflight is read-only. It checks API access, acronym and name availability, administrator identity, source URL reachability, SKOS concept count/version/ConceptScheme structure, and the live OpenAPI document. It never writes to SocioPortal and does not print contact e-mail values.

## Safety boundary

No write operation is part of the preflight. Ontology creation and version submission are separate explicit operations, each followed by a GET read-back. If an operation succeeds but its response is lost, the adapter must discover the existing resource before retrying; it must not blindly POST a duplicate.
