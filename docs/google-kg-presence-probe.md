# Google Knowledge Graph — Manifest attribute verification

## Purpose

This is a manual, read-only evidence capture for the Manifest entity observed in Google Search. The probe deliberately does **not** rely on the MID found in the Google Search URL and does not send any MID to the API.

The probe performs six independent Google Knowledge Graph Search API requests, one identifying element per request:

1. Complete canonical title: Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition
2. Zenodo Concept DOI: 10.5281/zenodo.21610934
3. Zenodo record URL: https://zenodo.org/records/21610934
4. Distinctive title phrase: Canonical Multilingual Edition
5. DIO concept name: Digital Identity Optimization
6. ODI concept name: Ontology of Digital Identity

The returned candidates are deduplicated by the identifier actually returned by Google. Their attributes are assessed independently:

- exact normalized title;
- canonical Zenodo, DOI or ORKG reference;
- DOI visible in identifiers, links or description;
- Schema.org work types such as CreativeWork or Dataset;
- description text mentioning DIO and ODI.

The candidate's returned Google identifier is captured as an observed attribute, not used as a lookup key or a prerequisite for a match.

## Credential

The workflow reads the repository secret GOOGLE_KG_API_KEY. The value is not accepted as a workflow input, printed, committed, or written into the snapshot. Do not send the key in chat.

## Run

Open Actions → Google Knowledge Graph — Manifest Presence Snapshot → Run workflow.

The workflow compiles the probe, runs isolated unit tests, performs six separate GET requests, stores every unmodified JSON response, and uploads the evidence file as a 90-day GitHub Actions artifact.

No write operations are performed against Google or any other service.

## Interpretation

| Status | Meaning |
| --- | --- |
| VERIFIED_ATTRIBUTE_MATCH | One candidate has the exact canonical title and a matching Zenodo, DOI or ORKG reference. |
| MULTIPLE_VERIFIED_CANDIDATES | Multiple candidate identifiers independently satisfy the title/reference test; review them. |
| TITLE_MATCH_NEEDS_MANUAL_REVIEW | Exact title returned, but reference evidence is insufficient or ambiguous. |
| RELATED_CANDIDATES_NEED_REVIEW | Related results returned, but no candidate satisfies the identity threshold. |
| NO_CANDIDATE_RETURNED_BY_INDEPENDENT_QUERIES | These six queries returned no candidate. This is not proof of absence from Google Knowledge Graph. |

The full response bodies are retained per query, together with each query's result count, candidate provenance, matching signals, observed timestamp, and candidate attributes.

A successful attribute match confirms that the API returned a candidate with the specified identity signals at the observation time. It does not establish when Google first created or ingested the entity, which signals caused its inclusion, or that a DIO intervention caused the result. Those are separate causal and longitudinal questions.

## API lifecycle note

Google documents this as a read-only Knowledge Graph Search API and notes that it is not intended as a production-critical dependency. Google recommends Cloud Enterprise Knowledge Graph for new production integrations. This bounded probe uses the legacy endpoint to inspect the entity represented in Google Search; it does not depend on a pre-supplied MID.
