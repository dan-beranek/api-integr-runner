# Dispatching the central runner

This repository can be triggered from GitHub Actions or an external service through GitHub's workflow-dispatch API. Provider API keys remain in this repository and are never included in the dispatch request.

## Current safe entry point

The implemented workflows currently include:

**DIO/ODI external evidence discovery** (manual, central execution):
- Workflow: `.github/workflows/dio-discovery-runner.yml`
- `operation=validate` checks out the canonical Reference Model repository and runs its discovery unit tests without calling external search providers.
- `operation=discover` runs the existing general discovery collector using provider keys stored only in this repository. It retains the canonical query inventory, source adapters, and `discovery/rotation-state.json` in `dan-beranek/dio-odi-reference-model`.
- `operation=answers-bing` runs the focused eight-question Brave Answers pilot plus Bing Webmaster query-performance and inbound-link collection. The seven broad/global Answers prompts use `country=US`; the multilingual / Central European prompt uses `country=CZ`. The English prompts leave response-language detection to Brave Answers. Orchestration and provider calls run from this central repository; the checked-out Reference Model supplies canonical metadata and the existing tested provider adapters. This operation does not call Tavily, classic Brave Web Search, or Brave Admin, and does not change rotation state.
- A dedicated GitHub App token with `Contents: read and write` is used only for checkout and writing the updated rotation-state file back to the source repository. The App has no `Actions` permission and is installed only on the source repository.
- Discovery reports are review-only 30-day artifacts; the workflow does not modify SCF events or the External Reception Registry.
- Discovery in the central workflow is manual-only while the original source-repository schedule remains active; pushes to `main` run validation only. The old schedule must be disabled before adding a discovery schedule here, to avoid duplicate provider calls.


**DIO-MF Zenodo preprint publisher** (manual, two-stage publication):
- Workflow: `.github/workflows/zenodo-dio-mf-preprint.yml`
- `operation=create_draft` calls the public DIO-MF reusable PDF build workflow, then creates a Zenodo draft containing exactly one PDF.
- `operation=publish_draft` requires a draft ID and `confirm_publish=true`; the script validates the draft scope and metadata before publishing.
- Credential: `ZENODO_API_TOKEN`, available only to this central repository's workflow.
- The API token is not passed to the DIO-MF repository or its reusable build workflow.
- The Zenodo draft is not public until the separate publish operation succeeds.


**Secret-presence preflight** (no network calls):

- Workflow: `.github/workflows/preflight.yml`
- Allowed input: `provider` = `all`, `openai`, `geekflare`, `perplexity`, `serper`, `google_kg`, `ecosystems_science`, or `zenodo`
- Side effects: reads whether selected GitHub secrets are non-empty
- Provider API calls: none
- Provider charges: none

**ecosyste.ms Science project probe** (read-only network call):
- Workflow: `.github/workflows/ecosystems-science-project-probe.yml`
- Scope: fixed project ID `1667772`; no caller-supplied URL or project ID
- Authentication: repository secret `ECOSYSTEMS_API_KEY` in the `X-API-Key` header
- Output: raw response and request metadata as a 14-day Actions artifact
- Last verification: HTTP 200 on 2026-12-11

**Reference Model metadata refresh** (manual, bounded operation):
- Workflow: `.github/workflows/ecosystems-science-refresh-record.yml`
- First refreshes the GitHub repository record in `repos.ecosyste.ms` and waits until `codemeta.json` is indexed.
- Then calls the existing Science project ping for project `1667772` and verifies `science_score_breakdown.breakdown.has_codemeta.present`.
- Also runs a read-only exact repository URL lookup for `dan-beranek/dio-odi-mcp`; it does not create or synchronize that MCP record.
- Verified on 2026-12-11: Repos exposes `codemeta.json`; Science reports `has_codemeta: true`; `search_context` returns a description with source `codemeta.description`, confirming stored content.

**CodeMeta content check** (read-only):
- Workflow: `.github/workflows/ecosystems-science-codemeta-content-check.yml`
- Calls `GET /api/v1/projects/1667772/search_context` and verifies that the response contains the stored CodeMeta description.
- Stores the raw search-context response and a hash-only verification summary as a 14-day artifact.

## Dispatch API

Endpoint:

`POST https://api.github.com/repos/dan-beranek/api-integr-runner/actions/workflows/preflight.yml/dispatches`

Required token:
- Fine-grained personal access token or GitHub App installation token
- Repository access restricted to `dan-beranek/api-integr-runner`
- Repository permission: **Actions: write**

Example (the token is read from the caller's environment; never put the literal value in source code):

```bash
curl --fail-with-body --silent --show-error \
  -X POST \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer ${GITHUB_DISPATCH_TOKEN}" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  https://api.github.com/repos/dan-beranek/api-integr-runner/actions/workflows/preflight.yml/dispatches \
  -d '{"ref":"main","inputs":{"provider":"openai"}}'
```

A successful workflow dispatch returns HTTP 204 No Content. The workflow run can then be inspected through the Actions API or the repository Actions page.

## From another GitHub repository

A source repository can call the same endpoint from its own workflow. Its `GITHUB_TOKEN` is normally scoped to the source repository and does not automatically grant Actions write access to this central repository.

For an initial test, store a narrowly scoped `API_INTEGR_RUNNER_DISPATCH_TOKEN` in the source repository (or use a GitHub App installation token). This token is only a dispatcher credential. Do not copy any provider keys into the source repository.

For many repositories, prefer a separate GitHub App dedicated to dispatching, installed only on the central runner repository with `Actions: write`, or route requests through a central gateway instead of creating many PAT copies. Do not reuse `DIO_DISCOVERY_APP`: that App is installed on the source Reference Model repository and has only `Contents` permission for the discovery checkout/state workflow.

## From outside GitHub

Any external service that can make HTTPS requests can dispatch a workflow using the same API and a restricted dispatcher token. Store that token in the external system's secret store, not in source code, task payloads, or logs.

For a production integration, put a small authenticated gateway in front of this endpoint. A Cloudflare Worker is a possible option. The gateway should validate the caller and request schema, apply rate limits, and expose only explicit operations. It must not be a public unauthenticated proxy to GitHub's Actions API.

## Production constraints

Before enabling client-facing operations:
- replace the temporary PAT with a least-privilege GitHub App if multiple callers are expected;
- authenticate callers and map them to authorized projects;
- add idempotency/request IDs and duplicate-run protection;
- validate and cap prompt count, locale, payload size, concurrency, and cost;
- keep provider secrets inside this repository's job environment;
- separate preflight from any live or billable provider test;
- never accept provider credentials, shell commands, arbitrary workflows, or arbitrary callback URLs in dispatch inputs.

## Why not use a private reusable workflow as the secret vault?

A private reusable workflow can be made available to other repositories owned by the same account, but secrets are not automatically transferred from the reusable workflow's repository into the caller. That feature is useful for sharing workflow logic, not for granting callers access to this repository's provider secrets. The central-dispatch pattern keeps execution and provider secrets in this repository.
