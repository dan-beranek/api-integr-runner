# API Integration Runner

Private, reusable infrastructure for API integrations shared across Daniel Beranek's projects.

The repository is the **execution and integration layer**, not a public API-key directory or a general-purpose secrets vault.

## Initial scope

- Keep provider API credentials in this repository's GitHub Actions repository secrets.
- Run provider integrations from this repository's GitHub Actions workflows.
- Keep provider adapters independent, with normalized outputs.
- Let project repositories and external systems submit small, non-secret task requests.
- Keep credentials out of source files, workflow inputs, artifacts, logs, issues, and pull requests.

## Current implementation status

| Capability | Status |
|---|---|
| Private repository | Set |
| Central secret naming convention | Documented |
| Secret-presence preflight | Implemented, including Zenodo secret presence |
| DIO-MF Zenodo preprint publisher | Manual draft creation/update and separately confirmed publication; PDF only |
| DIO-MF Figshare publisher | API v3; persistent account/project profiles; taxonomy source-ID category resolution; private PDF-only draft and separately confirmed publication |
| Live provider authentication checks | ecosyste.ms Science authenticated (HTTP 200); SocioPortal API key and DIO-ODI acronym verified; extended publication preflight includes ORCID, source and HEAD checks; Google Knowledge Graph probe pending |
| OpenAI adapter | Not implemented yet |
| Geekflare adapter (Google AI Overviews) | Not implemented yet |
| Perplexity adapter | Not implemented yet |
| Google Knowledge Graph Manifest probe | Manual read-only MID lookup and JSON-LD snapshot implemented |
| Reference Model CodeMeta ingestion | Repos metadata refreshed; Science project 1667772 reports `has_codemeta: true`; `search_context` exposes `codemeta.description` (2026-12-11) |
| MCP Science catalogue lookup | Exact repository URL matched existing project 1682484; read-only lookup only |
| DIO/ODI external evidence discovery | Central manual runner implemented; validation passed; controlled discovery pending |
| Focused Bing Webmaster + Brave Answers pilot | Central manual operation prepared; eight Answers questions; review-only; execution pending Answers-plan verification |
| DIO/ODI provider credential check | Read-only smoke test for Bing Webmaster and Brave Admin API keys |
| Central task dispatch from other repositories | Design documented; not enabled |
| Dispatch from systems outside GitHub | Design documented; gateway not implemented |

**Important:** a secret marked CONFIGURED by the secret-presence preflight only means a non-empty value exists. It does not prove that the key is valid, funded, unexpired, or authorized. That particular preflight makes no external API calls. Live provider checks are separate, explicitly scoped operations; the SocioPortal check performs only read-only GET requests.

## Repository secrets

Add secrets under **Settings → Secrets and variables → Actions → Repository secrets**.

| Secret name | Provider / purpose | Initial status |
|---|---|---|
| OPENAI_API_KEY | OpenAI API | Awaiting setup |
| GEEKFLARE_API_KEY | Geekflare SERP / AI Overview API | Awaiting setup |
| PERPLEXITY_API_KEY | Perplexity API | Awaiting setup |
| SERPER_API_KEY | Serper classic SERP API (not a confirmed AI Overview source) | Optional / migration decision |
| GOOGLE_KG_API_KEY | Google Knowledge Graph Search API (exact MID lookup) | Configured per repository owner; live authentication pending |
| ECOSYSTEMS_API_KEY | ecosyste.ms Science API (research software metadata) | Authenticated by one read-only project lookup |
| TAVILY_API_KEY | Tavily Search | General-web evidence discovery | Configured in central runner |
| BRAVE_SEARCH_API_KEY | Brave Search | Second general-web evidence discovery index | Configured in central runner |
| BING_WEBMASTER_API_KEY | Bing Webmaster API | Optional inbound-link discovery for verified first-party properties | Configured in central runner |
| BRAVE_ADMIN_API_KEY | Brave Admin API | Optional read-only usage telemetry; separate from the Search API key | Configured in central runner |
| ZENODO_API_TOKEN | Zenodo Deposit API (DIO-MF preprint only) | User-reported configured; authentication not yet tested |
| FIGSHARE_API_KEY | Figshare personal-account API v2 (article deposits); v3 used for category/type catalogs | Authenticated by read-only account inspection on 2026-12-13 |
| SOCIOPORTAL_API_KEY | SocioPortal OntoPortal REST API | User-reported configured; read-only authentication check pending |

Do not paste key values into chat, issues, pull requests, commits, workflow inputs, or logs. Add them directly in GitHub Settings. Do not commit .env files.

## First operation

1. Add whichever provider keys have been obtained.
2. Open **Actions → API integration preflight**.
3. Select a provider or all.
4. Run the workflow.
5. Read the result: CONFIGURED means only that the secret is present.

The secret-presence workflow is intentionally manual-only and makes no provider calls. The DIO-MF Zenodo publisher is separate: it calls the DIO-MF reusable PDF build workflow, creates a draft containing only the full-text PDF, and exposes publication as a separate explicitly confirmed operation. The ecosyste.ms Science metadata-refresh workflow is manual-only. It refreshes the Repos file inventory first, then queues the existing Science project sync; a read-only exact-URL lookup checks the MCP record without creating or changing it. Raw evidence is retained as a short-lived artifact. The separate Google Knowledge Graph probe is also manual-only; it performs one read-only entity lookup and saves a JSON-LD evidence snapshot.

## DIO/ODI external evidence discovery

- Workflow: `.github/workflows/dio-discovery-runner.yml`
- `operation=validate` checks out the canonical Reference Model repository and runs the discovery-intake unit tests. It makes no search-provider calls and changes no rotation state.
- `operation=discover` runs the existing canonical `scripts/prepare_scf_discovery_candidates.py` collector from `dan-beranek/dio-odi-reference-model`; the discovery implementation and query inventory are not duplicated here.
- Provider credentials remain repository secrets in this runner: `TAVILY_API_KEY`, `BRAVE_SEARCH_API_KEY`, `BING_WEBMASTER_API_KEY`, and optional `BRAVE_ADMIN_API_KEY`.
- The GitHub App credentials `DIO_DISCOVERY_APP_ID` and `DIO_DISCOVERY_APP_PRIVATE_KEY` mint a short-lived installation token restricted to `dio-odi-reference-model`. That token checks out the source repository and persists its rotation state.
- `discovery/rotation-state.json` remains canonical in the Reference Model repository. Successful provider batches advance independently; failed providers do not advance their state. The workflow commits only this state file when it changes.
- Candidate JSON and Markdown reports are retained as 30-day Actions artifacts and the Markdown report is added to the run summary. The collector remains review-only: it does not write to SCF events or External Reception.
- The discovery operation is intentionally manual-only during migration; pushes that change the workflow/documentation run validation only. The existing scheduled workflow in `dio-odi-reference-model` remains active until the central workflow has passed validation and a controlled discovery run. Do not enable both schedules.

## DIO/ODI provider credential check

- Workflow: `.github/workflows/dio-discovery-provider-check.yml`
- Independently tests `BING_WEBMASTER_API_KEY` with Bing Webmaster `GetUserSites` and `BRAVE_ADMIN_API_KEY` with the Brave Admin monthly usage endpoint.
- Both requests are read-only. It does not call Tavily Search or Brave Web Search, does not submit search queries, and does not change discovery rotation state.
- The test reports only authentication outcome and aggregate counts; it does not print API keys or individual Bing site URLs. Brave usage is account/organization-wide, not attributable to one key.

## Architecture principles

1. **Central execution:** provider keys stay in this repository; consumers send task parameters, not provider credentials.
2. **Least privilege:** workflows receive only the permissions they need.
3. **No secret echo:** logs must never contain credential values or headers.
4. **No arbitrary code execution:** task inputs are validated against a strict schema; never use eval, shell interpolation, or user-supplied scripts.
5. **Explicit spend:** live smoke tests and production runs must be deliberate, metered, and separately identifiable.
6. **Provider truthfulness:** distinguish API access, API authentication, product/UI equivalence, and actual user-facing availability.
7. **Raw-data retention:** define retention and access before storing client prompts or full provider responses.

## Cross-repository and external callers

GitHub Actions secrets are scoped; a secret in this repository is not automatically exposed to other repositories. A caller in another repository cannot read this repository's secrets merely because it can read a reusable workflow.

The preferred design is for this repository to execute the job itself. Same-owner GitHub repositories and external services will eventually submit a narrowly scoped request to a central dispatcher. The dispatcher will authenticate the caller, validate the request, and start an allow-listed workflow here. Provider credentials will never be passed back to callers.

Do not enable private reusable-workflow sharing as a substitute for central secret access. It has different semantics and can expose workflow logs to collaborators of calling repositories.

See:
- [Architecture and dispatch model](docs/architecture.md)
- [DIO/ODI evidence discovery runner](docs/dio-discovery-runner.md)
- [Dispatching from GitHub and external systems](docs/dispatch.md)
- [Secrets and credential operations](docs/secrets.md)
- [Provider catalog](providers/catalog.yml)
- [Google Knowledge Graph presence probe](docs/google-kg-presence-probe.md)
- [Security policy](SECURITY.md)

## Zenodo preprint publisher

- Workflow: `.github/workflows/zenodo-dio-mf-preprint.yml`
- Credential: repository secret `ZENODO_API_TOKEN`, retained only in this private repository.
- Draft operation: rebuilds and verifies DIO-MF preprint `0.1.0`, then uploads exactly `DIO-MF-v0.1.0-Full-Text.pdf` using the pinned Hoyt `zenodo-client`.
- Publication operation: requires the existing draft ID and `confirm_publish=true`; validates the draft title, version, `publication/preprint` type, `open` access, `cc-by-4.0` license, and exact single-file list before calling Zenodo's publish action.
- The client is adapted to send the token through `Authorization: Bearer`, as recommended by Zenodo. The token is never passed to the DIO-MF repository or reusable build workflow.
- No software archive, source snapshot, LaTeX source, Markdown source, JSON specification, or build tooling is deposited.


## Figshare DIO-MF preprint publisher

- Workflow: `.github/workflows/figshare-dio-mf-preprint.yml`
- Credential: repository secret `FIGSHARE_API_KEY`; token values never enter source, workflow inputs, artifacts, or logs.
- Account configuration: `config/figshare/account-profile.json`; the DIO-MF research-area profile is `config/figshare/project-profiles/dio-mf.json`.
- `inspect`: read-only authenticated inventory of selectable item types, category taxonomy, existing account items and category assignments, licenses, and the configured author identity. Verified on 2026-12-13; no item was created or changed.
- `create_draft`: rebuilds the approved DIO-MF v0.1.0 PDF and creates one private Figshare item containing exactly `DIO-MF-v0.1.0-Full-Text.pdf`. The item type and CC BY 4.0 license are resolved by stable names/URLs; category IDs are resolved at runtime from ANZSRC FoR source IDs in the project profile.
- DIO-MF's six FoR categories combine corpus continuity and methodological precision: 460299 (AI; used in 5/5 inspected prior papers), 460599 (data management/data science; 3/5), 460999 (information systems; 3/5), plus 460909 (research methods and theory), 460903 (information modelling and ontologies), and 460206 (knowledge representation and reasoning). The inspected usage counts are retained in the project profile.
- `publish_draft`: requires an existing draft ID and `confirm_publish=true`; validates the private item, metadata, relations, and exact single-file scope before publishing. The returned Figshare DOI is read back from the public item.
- The item description explicitly identifies Zenodo DOI `10.5281/zenodo.25141904` as the canonical archival version. Figshare receives its own DOI intentionally.
- Bibliographic URLs are passed in `references`; DataCite-style typed relations (including `Cites`, `IsDerivedFrom`, `IsIdenticalTo`, `IsDocumentedBy`, and `IsSupplementedBy`) are represented in `related_materials`.
- The current DIO-MF adapter still contains paper metadata in its own module. A shared, source-project-neutral publication manifest is the next architectural step before declaring the publisher reusable across different papers/projects without per-paper code changes.
- This is separate from Figshare's native GitHub repository integration: importing a GitHub release is a repository snapshot/version workflow, not the DIO-MF preprint item's metadata publisher.

## IndexNow project dispatcher

The central IndexNow workflow covers five project hosts only: `concept`, `vocab`, `method`, `apps`, and `mcp` under `danielberanek.cz`. The WordPress root domain is intentionally excluded because its existing WordPress integration owns IndexNow there. Each project hostname has its own public verification key file; the keys are not credentials and must match the key value in `config/indexnow.json`.

- Workflow: `.github/workflows/indexnow-dispatch.yml`
- Host and discovery configuration: `config/indexnow.json`
- Dispatcher and URL discovery: `scripts/indexnow_dispatch.py`
- Manual full inventory: Actions → IndexNow project dispatcher → `mode=full`, `dry_run=true` for a report or `dry_run=false` to submit.
- Daily schedule: changed-URL mode. It compares content hashes and submits only changed URLs, retaining a lightweight URL state in GitHub Actions cache.
- The workflow groups requests by hostname, excludes protocol/health/noindex endpoints, and records a 30-day report artifact. HTTP acceptance confirms submission receipt, not indexing.

GitHub Pages DNS records remain DNS-only; no Cloudflare proxy changes are part of this integration.


## ORKG DIO-MF Paper metadata and graph repair

- Workflow: `.github/workflows/orkg-repair-dio-mf-paper.yml`
- Target: ORKG Paper `R2003153`, DIO-MF preprint v0.1.0.
- Repairs and verifies native Paper metadata (author identity, ORCID and profile identifiers, research field, all three DOI identifiers, and Zenodo as the primary publication record).
- Projects all three DOI identifiers and resolver URLs as separate graph literals, alongside methodology/publication URLs, abstract, author, research field, publication date, and the explicit `based on` relationship to the cited DIO/ODI Reference Model release.
- Resolves all eight external bibliography entries and the ninth Reference Model citation. Existing Paper records are reused by DOI/title; only missing records are created from the exact published bibliography.
- Adds `Cites` links to the nine bibliographic targets and a curated `related to` projection for the DIO/ODI corpus.
- The repair is manual-only, identity-pinned, idempotent, and verifies all expected edges by read-back. Conflicting identities stop the run; no source publication is modified.
