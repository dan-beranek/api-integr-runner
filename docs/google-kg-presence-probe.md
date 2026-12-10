# Google Knowledge Graph — author control and Manifest verification

## Purpose

This is a manual, read-only verification sequence for the Manifest entity observed in Google Search. It first validates the query method against the known person entity Daniel Beránek, then reuses the same API, query structure, response capture and identity-assessment rules for the Manifest.

The workflow offers two targets:

1. **author-control** — positive control. Queries Daniel Beránek independently by name, ORCID and homepage. This must be run first.
2. **manifest** — target entity. Queries the Manifest independently by full title, Zenodo DOI, Zenodo record URL, a distinctive title phrase, DIO and ODI.

Do not run the Manifest stage as a successful verification of the method unless the author control returns a verified Person candidate.

## Independent queries

### Daniel Beránek — positive control

Each request contains one identifying element:

1. Full name with diacritic: Daniel Beránek
2. Full name without diacritic: Daniel Beranek
3. ORCID: 0009-0004-0050-0264
4. ORCID URL: https://orcid.org/0009-0004-0050-0264
5. Homepage URL: https://danielberanek.cz/
6. Homepage domain: danielberanek.cz

Each query is constrained to Schema.org `Person`. A candidate is verified only when its name matches, it is typed as a Person, and it has a matching ORCID or canonical homepage.

### Manifest — target entity

Each request contains one identifying element:

1. Complete canonical title: Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition
2. Zenodo Concept DOI: 10.5281/zenodo.21610934
3. Zenodo record URL: https://zenodo.org/records/21610934
4. Distinctive title phrase: Canonical Multilingual Edition
5. DIO concept name: Digital Identity Optimization
6. ODI concept name: Ontology of Digital Identity

The Google Search URL previously supplied for the Manifest contains `kgmid=/g/11nvyf2y1y`. This is retained as an externally observed identifier. It is **not** submitted as an API query and is not required for a candidate match. If Google returns the observed MID either in the entity `@id` or an identifier with `propertyID=googleKgMID`, the snapshot captures and compares it. A match can corroborate an otherwise matching title even when the API result omits the Zenodo URL. The MID is never submitted as a lookup parameter.

## Credential

The workflow reads the repository secret `GOOGLE_KG_API_KEY`. The value is not accepted as a workflow input, printed, committed, or written into the snapshot. Do not send the key in chat.

## Run

Open Actions → Google Knowledge Graph — Entity Verification (Author Control / Manifest) → Run workflow.

Choose `author-control` first. The workflow compiles the probe, runs unit tests, performs six separate GET requests, stores every unmodified JSON response, and uploads a 90-day artifact.

Only after the author control verifies the Person identity should the same workflow be run with `manifest`.

No write operations are performed against Google or any other service.

## Identity assessment

For Daniel Beránek, the positive control requires:
- normalized name match (accented and unaccented spelling);
- Schema.org `Person` type;
- canonical homepage or ORCID match.

For the Manifest, identity verification requires:
- normalized complete title match;
- canonical Zenodo, DOI or ORKG reference.

Google's returned entity ID and MID are recorded as returned metadata. They are not used to retrieve or decide the identity of the candidate.

## Relationship evidence

The snapshot preserves the complete raw entity object and explicitly captures relationship-like properties when Google includes them, including `author`, `creator`, `about`, `mentions`, `subjectOf`, `isPartOf`, `hasPart`, `sameAs`, `affiliation`, `worksFor`, `memberOf`, `alumniOf`, and `knowsAbout`.

It separately records linked identifiers such as ORCID, Wikidata IDs and `googleKgMID`. An identifier is not automatically classified as a semantic relationship. A link to the Manifest is flagged only when the returned property value actually contains its title, DOI or canonical URL.

Important limitation: the Knowledge Graph Search API returns individual matching entities, not a complete graph of interconnected entities. If no relationship property is returned, this means only that the search response did not expose one; it does not prove that no relationship exists in Google's internal graph.

## Interpretation

| Status | Meaning |
| --- | --- |
| VERIFIED_CONTROL_ENTITY | One Daniel Beránek candidate matches name, Person type and a canonical reference. |
| VERIFIED_MANIFEST | One Manifest candidate matches its complete title and canonical reference. |
| MULTIPLE_VERIFIED_CANDIDATES | Multiple candidate identifiers satisfy the selected target's identity test; review them. |
| NAME_MATCH_NEEDS_MANUAL_REVIEW | A name/title candidate exists but lacks sufficient corroboration. |
| RELATED_CANDIDATES_NEED_REVIEW | Related results were returned but none satisfies the identity threshold. |
| NO_CANDIDATE_RETURNED_BY_INDEPENDENT_QUERIES | The independent API queries returned no candidate. This is not proof of absence from Google Knowledge Graph. |

The full response bodies are retained per query together with query provenance, result counts, candidate identifiers, matching signals, returned relationship properties and observation timestamp.

## Interpretation boundary

A verified match confirms that the API returned an entity with the specified identity signals at the observation time. It does not establish when Google first created or ingested the entity, which signals caused its inclusion, or that a DIO intervention caused the result. Those are separate causal and longitudinal questions.

Google's documentation states that the Search API returns individual matching entities rather than graphs of interconnected entities. It also documents `@id`, `identifier`, `@type`, `description`, `detailedDescription` and `url` as entity fields. See the [Knowledge Graph Search API documentation](https://developers.google.com/knowledge-graph/reference/rest/v1/).
