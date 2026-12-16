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

## Submission workflow: not enabled yet

The OntoPortal API family documents separate operations for creating an ontology resource and creating a version submission:

- `POST /ontologies`
- `POST /ontologies/{acronym}/submissions`

These are write operations. They remain intentionally outside the authentication check. Before implementing them for SocioPortal, verify the instance-specific request fields, multipart upload semantics versus URL-based loading, permissions, and the actual asynchronous parsing/status lifecycle from the live SocioPortal API documentation.

The initial DIO/ODI target profile is expected to use:
- Acronym: `DIO-ODI` (subject to account-side availability check before creation).
- Canonical ontology URI: `https://vocab.danielberanek.cz/dio-odi/#ReferenceVocabulary`
- Authoritative source: `https://vocab.danielberanek.cz/dio-odi/`
- Source serialization: `https://vocab.danielberanek.cz/dio-odi/dio-odi-skos.ttl` (verify the live content URL before submission).
- Version: `0.2.2`
- Format: SKOS / Turtle.
- License: CC BY 4.0.

The canonical SKOS source remains authoritative. The adapter must not mint replacement concept URIs, rewrite the vocabulary hierarchy, or transform resolver links into identity equivalence statements.

## Safety boundary

No automatic POST, PUT, PATCH, or DELETE request is part of the current workflow. Publication will require a separate, explicit operation after read-only discovery confirms that the acronym is unused and the final metadata/source URL have been reviewed.
