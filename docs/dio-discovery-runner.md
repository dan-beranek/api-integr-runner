# Central DIO/ODI evidence discovery

## Purpose

Run the existing DIO/ODI discovery collector from this private API Integration Runner so provider credentials remain in one repository. The canonical discovery code, query profile, metadata, review rules, and rotation state remain in `dan-beranek/dio-odi-reference-model`.

This is a central execution migration, not a rewrite of the discovery engine.

## Workflow

Workflow: `.github/workflows/dio-discovery-runner.yml`

Discovery is manually dispatched and has three operations: validation, general discovery, and the focused Bing/Answers pilot. A pull request or push to `main` that changes this workflow, the central pilot script or its test, or this document runs `validate` automatically; these events do not call any provider:

### `validate` (default)

- Mints a short-lived GitHub App installation token.
- Checks out this central `api-integr-runner` repository into the workspace root, then checks out `dan-beranek/dio-odi-reference-model` into its own subdirectory using the repository-scoped GitHub App token. The central orchestrator and its tests therefore run from the actual central checkout; canonical metadata and provider adapters are read from the separate source checkout.
- Runs the seven source-repository test suites:
  - `test_scf_discovery_candidates.py`
  - `test_scf_query_rotation.py`
  - `test_bing_webmaster_backlinks.py`
  - `test_brave_admin_usage.py`
  - `test_brave_answers.py`
  - `test_serper_one_off.py`
  - `test_deduplicate_serper_review.py`
- Makes no Tavily, Brave, or Bing API calls.
- Does not modify or persist query rotation state.

A pull request or push to `main` that changes this workflow, the central pilot script or its test, or this document also runs the validation operation.

### `answers-bing` (focused manual pilot)

- Runs the pilot orchestrator from this central repository: `scripts/dio_bing_answers_pilot.py`.
- Checks out the canonical Reference Model repository only to read metadata and reuse its existing, tested `run_brave_answers.py` and `bing_webmaster_backlinks.py` adapters. The pilot itself, provider calls, workflow execution, credentials, and report handling stay in `api-integr-runner`.
- Sends eight fixed DIO/ODI questions to Brave Answers, one user message per request, sequentially, with citations enabled and Research Mode disabled. Each question includes a compact, query-specific baseline from the current External Reception Registry, Corpus Metadata Registry, Distribution Registry, and Semantic Change Feed. The prompt asks for new records, changes, or conflicts rather than a fresh unscoped inventory.
- Uses the dedicated `BRAVE_ANSWERS_API_KEY` secret for the Answers endpoint. It is separate from `BRAVE_SEARCH_API_KEY`, which remains reserved for the general discovery operation. The key must be assigned to the Answers plan. The first request verifies entitlement; authentication, plan, or quota failures stop the remaining question requests.
- Uses per-question geographic localization: `country=US` for the seven broad/global prompts and `country=CZ` for the multilingual / Central European prompt. The API's country parameter localizes the underlying search; it does not set the answer language. The response-language parameter is left unspecified, so Brave Answers can detect the language from each English prompt.
- Uses Bing Webmaster JSON/HTTP `GetUserSites`, `GetQueryStats`, and `GetUrlLinks` through the verified `BING_WEBMASTER_API_KEY`. Query statistics are limited to verified first-party properties matching canonical DIO/ODI URLs. Inbound-link reports are limited to canonical first-party target pages.
- Bing Webmaster data is not a general Bing search index: query statistics describe searches that generated traffic to verified sites; inbound-link reports describe links into canonical pages.
- Does not call Tavily, standard Brave Web Search, or Brave Admin usage telemetry. The Admin key is not a search credential.
- Compares every cited URL/DOI deterministically against the canonical baseline and classifies it as already in External Reception, already in SCF, a known corpus/distribution reference, author-controlled, or a new external URL candidate. The report also emits conservative rule-based consistency flags for selected stale-version and omission patterns; these flags require human review.
- Produces JSON and Markdown review-only reports as 30-day artifacts. It does not write SCF, External Reception, or query-rotation state.

### `discover`

- Runs `scripts/prepare_scf_discovery_candidates.py` from the checked-out Reference Model repository.
- Passes the central secrets into that single step only:
  - `TAVILY_API_KEY`
  - `BRAVE_SEARCH_API_KEY`
  - `BING_WEBMASTER_API_KEY`
  - `BRAVE_ADMIN_API_KEY` (optional usage telemetry)
- Uses the canonical `discovery/query-profile.json`, metadata files, SCF feed, and `discovery/rotation-state.json` from the source repository.
- Commits only `discovery/rotation-state.json` back to the source repository when it changes.
- Uploads `scf-discovery-candidates.json` and `scf-discovery-candidates.md` as a 30-day Actions artifact and appends the Markdown report to the workflow summary.
- Keeps the existing review-only boundary: it does not edit `semantic-change-feed/events.json`, External Reception metadata, or any other canonical registry.

The optional `force_full_sweep` input bypasses the normal query rotation and selects the full query inventory. Leave it false for routine runs.

## Provider authentication smoke test

Workflow: `.github/workflows/dio-discovery-provider-check.yml`

This separate read-only workflow checks the two credentials that were not available to the original source-repository workflow:

- `BING_WEBMASTER_API_KEY`: calls only `GetUserSites` and reports the number of visible and verified properties. It does not request inbound-link details.
- `BRAVE_ADMIN_API_KEY`: calls the Admin API month-to-date usage endpoint and reports the usage period, bucket count, endpoint/plan group count, and aggregate request total. Brave usage is account/organization-wide and cannot be attributed to this key alone.

Neither test invokes Tavily or Brave Search, writes discovery state, or creates candidate artifacts. The smoke-test workflow can be started manually; a change to its workflow file on `main` also triggers it automatically.

## GitHub App and permissions

The workflow uses repository secrets `DIO_DISCOVERY_APP_ID` and `DIO_DISCOVERY_APP_PRIVATE_KEY` to mint a short-lived installation token.

The `DIO Discovery Runner` App is installed only on `dan-beranek/dio-odi-reference-model`, with:

- Repository permission: `Contents: Read and write`
- All other permissions: `No access`

The token is scoped to the single source repository and is used for checkout plus persistence of the rotation-state file. It does not need `Actions` permission. Provider keys are not copied into the Reference Model repository.

## Migration and scheduling

The central workflow deliberately has no discovery `schedule` trigger yet. The `answers-bing` pilot is manual-only and independent of the scheduled general discovery. The `push` trigger is validation-only; it never runs provider searches. The original daily schedule in `dio-odi-reference-model/.github/workflows/scf-discovery-intake.yml` remains in place until the central workflow has passed its validation run and one controlled discovery run.

Do not enable both schedules. The cutover should be one coordinated change:

1. Validate the central workflow.
2. Run one normal central discovery and inspect its report, provider coverage, and rotation-state commit.
3. Disable the old source-repository schedule.
4. Add the approved schedule to this central workflow.
5. Confirm the next scheduled run and only then treat the migration as complete.

Manual source-repository runs should also be avoided during a central discovery run because both workflows share the same canonical rotation-state file.

## Failure behaviour

The collector tracks provider rotation independently. A failed provider batch does not advance that provider's cursor, while a successful provider may advance even if another provider fails. The workflow therefore attempts to persist the resulting state and upload any generated report even when the collector reports an incomplete scan. A failed overall run must still be reviewed; an artifact or state commit does not imply complete provider coverage.

The source-repository workflow is not disabled automatically by this migration PR. That separation prevents loss of the known-good scheduled collection before the central replacement is verified.
