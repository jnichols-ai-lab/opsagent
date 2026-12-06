# ADR-0006: Keyless by default; one documented exception

| Field | Value |
|---|---|
| Status | Proposed |
| Date | 2026-11-30 |
| Phase | 0–1 |
| Deciders | Jason Nichols |
| Supersedes | — |
| Related | ADR-0003, ADR-0005 |

## Context

A public portfolio repo with a leaked API key is worse than no portfolio. Beyond hygiene, the
exam scores identity and network configuration explicitly, and every enterprise security
review starts with "where do the credentials live?".

## Decision

- **No keys in code, config or environment.** `DefaultAzureCredential` locally; managed
  identity in Azure for Foundry, Search, Storage and Monitor.
- **RBAC, least privilege**, scoped per workload identity (Search Index Data Reader for the
  API, Contributor only for the ingestion job).
- **Private endpoints** for Search, Storage and the Foundry account; public network access
  disabled. Local debugging via a documented exception path, not by opening the firewall.
- **One exception, documented:** the ServiceNow PDI credential lives in Key Vault and is read
  only by the MCP server's identity, because a PDI cannot federate to Entra ID. That is a
  property of the target system, not a design choice, and it is exactly the kind of thing an
  architect should be able to explain.

## Consequences

**Positive.** Nothing to rotate in git, nothing to leak in a screenshot or a demo video. The
deployment is defensible in a security review. It also makes the identity model explicit,
which is what the exam questions probe.

**Negative.** Local development needs `az login` and the right role assignments, which is
friction for a laptop workflow. Private endpoints complicate debugging from outside the VNet.
Managed identity requires a deployment before first run, so the first-run experience is worse.

**Neutral.** The Key Vault exception is small, but it must be visible in the docs rather than
buried, because hidden exceptions are how "keyless" claims become untrue.

## Alternatives considered

| Option | Why not |
|---|---|
| Connection strings / PATs in `.env` | Leaks; also fails the security objectives |
| Service principal with a client secret | Better than a PAT, still a secret to rotate and leak |
| Workload identity federation for everything | Not available for a PDI; used everywhere it is |
| Public endpoints with IP allow-list | Weak, and it hides the identity design |

## How we will know it worked

- `git grep -iE "(api[_-]?key|password|secret)\s*="` returns nothing but Key Vault references.
- Bicep `what-if` shows no secret outputs; deployment principal has no owner role.
- An access review table: identity → resource → role → why.

## To complete

- [ ] Fill the access review table with the roles actually assigned.
- [ ] Document the local-dev exception path and who is allowed to use it.
- [ ] Note the rotation story for the ServiceNow secret.
