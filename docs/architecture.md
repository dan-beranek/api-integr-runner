# Architecture

## Goal

Provide one controlled execution point for API integrations used by multiple projects, while keeping provider credentials in one place.

## Components

1. **Provider credentials** — GitHub Actions repository secrets in dan-beranek/api-integr-runner.
2. **Provider adapters** — one small client per provider, each responsible for authentication, request validation, usage metadata, error normalization, and safe redaction.
3. **Task runner** — accepts a named operation and validated JSON configuration; it does not accept executable code.
4. **Dispatcher** — authenticates task submitters and starts an allow-listed workflow in this repository.
5. **Output layer** — returns normalized structured results and, where needed, report artifacts.

## Execution model

The central repository runs the work itself. A caller submits only:
- a supported operation identifier;
- a project/configuration identifier;
- bounded task parameters;
- a correlation/request ID.

A caller must **not** submit:
- provider API keys;
- arbitrary shell commands or scripts;
- arbitrary callback URLs;
- unrestricted URLs to fetch;
- credentials or personal data not needed for the task.

## GitHub-to-GitHub

A workflow in another repository cannot automatically read this repository's secrets. GITHUB_TOKEN is normally scoped to the repository in which its workflow runs, so it is not sufficient for dispatching a workflow in this central repository.

A cross-repository dispatcher will need one of:
- a narrowly scoped GitHub App installation token with access to this repository and Actions write permission; or
- a fine-grained PAT restricted to this repository with Actions: write.

Prefer a GitHub App for a durable multi-repository deployment. Do not create a broad classic PAT for this purpose.

The caller-side credential is a **dispatch credential**, not an API-provider key. It must not be confused with the central provider secrets.

## GitHub private reusable workflows

GitHub supports sharing reusable workflows from private repositories with repositories owned by the same user, subject to repository Actions access settings. However:
- reusable workflows do not automatically receive secrets from the repository that stores the reusable workflow;
- secrets must be passed by the caller or made available through an eligible shared scope;
- enabling private workflow access has implications for what outside collaborators can infer from workflow runs and logs.

Therefore, private reusable-workflow sharing is not the central secrets solution for this design. Do not enable it until there is a specific reviewed use case.

## Systems outside GitHub

External systems can use the same central execution model through a small authenticated HTTPS gateway (for example, a Cloudflare Worker). The gateway should:
1. authenticate and authorize the caller;
2. enforce a strict request schema, rate limits, and payload size;
3. keep its GitHub App credentials in the gateway's own secret store;
4. dispatch only allow-listed workflows/operations in this repository;
5. never return provider credentials;
6. return a request/run identifier and a controlled result reference.

Do not expose a public unauthenticated endpoint that dispatches arbitrary workflows. The gateway is a later integration, not part of this initial commit.

## Current boundary

The initial workflow only checks whether selected GitHub secrets are present. It sends no requests to external providers and makes no billable calls. Live health checks will be implemented as separate opt-in operations, with per-provider cost limits and safe response handling.
