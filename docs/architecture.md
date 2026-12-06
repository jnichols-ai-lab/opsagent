# Architecture

> **Status: scaffold.** Structure and decisions are set; environment-specific values are
> marked `TBD`. Section 13 lists everything still to be decided. This document is written
> to be read by an interviewer in ten minutes and by you in ten months.

Related: [README](../README.md) · [ADRs](adr/) · [Exam map](exam-map.md) · [Scorecard](scorecard.md)

---

## 1. Purpose and scope

OpsAgent is a reference implementation of an **agentic IT-operations system with the
governance and evaluation scaffolding an enterprise would require before letting it touch a
system of record**. It exists to answer three questions with running code:

1. Can an agent reliably triage and resolve service-desk work using governed knowledge?
2. What does it take to let it *act* — changes and CMDB writes — without trusting the model?
3. How do you know it still works after a prompt, model or tool change?

**In scope:** incident triage, grounded remediation proposals, approval-gated writes,
escalation, evaluation, observability, cost control.

**Out of scope:** model training, multi-tenancy, customer data, UI beyond a chat endpoint
and an approval card, production SLA.

---

## 2. System context

```mermaid
flowchart LR
    ENG[Service desk engineer] -->|chat / voice| SYS[OpsAgent]
    APR[Approver / change manager] -->|approve or reject| SYS
    SYS -->|read tickets, KB| SN[(ServiceNow PDI)]
    SYS -->|write change, CI| SN
    SYS -->|grounding content| KB[(Runbooks, PDFs, KB exports)]
    DEV[Author] -->|prompts, tools, evals| REPO[(Git repo / CI)]
    SYS -.traces, tokens, cost.-> MON[(Application Insights)]
```

| Actor / system | Role | Trust level |
|---|---|---|
| Engineer | Asks for help; supplies incident context | Authenticated, untrusted input |
| Approver | Authorises write actions | Authenticated, high privilege |
| ServiceNow PDI | System of record | Trusted target, synthetic data |
| Knowledge corpus | Grounding source | Untrusted content (may contain injected text) |
| Application Insights | Telemetry sink | Trusted, no PII |

---

## 3. Containers

| Container | Technology | Responsibility | Scales on |
|---|---|---|---|
| `opsagent-api` | FastAPI on Container Apps | Chat, approval endpoints, request guardrails, orchestration entry | HTTP concurrency |
| `opsagent-mcp` | Python MCP server (stdio + HTTP) | Typed tool boundary to ServiceNow; token verification | Tool calls |
| Approval service | Same image, separate route/queue | Mint/verify tokens, enforce expiry, write ledger | Write attempts |
| Ingestion job | Container Apps job | Blob → Content Understanding → index | Schedule |
| Azure AI Search | Managed | Hybrid + semantic retrieval | Query load |
| Blob Storage | Managed | Source documents, index snapshots | — |
| Key Vault | Managed | The one third-party credential (ServiceNow) | — |

Deployment region: `australiaeast`, single region, no paired region — the demo carries no
availability SLA. Resource group `rg-opsagent-dev`, Foundry resource `aif-opsagent-dev` with
project `opsagent`, search service `srch-opsagent-dev`, all created by `infra/bicep/main.bicep`
(`azd provision`) rather than by hand in the portal.

Chat deployments run `GlobalStandard`, which is the quota-reliable SKU but means prompts may be
processed outside Australia. That tension is the reason the residency ADR is still open — better
to state it here than let a reviewer find it.

---

## 4. Components

### `src/opsagent/api`
- `main.py` — routes: `POST /chat`, `POST /approvals/{id}`, `GET /health`, `GET /metrics`.
- Request lifecycle: authenticate → ingress guardrail → supervisor → response assembly.
- Streaming responses; every request carries a `trace_id` returned to the client.

### `src/opsagent/agents`
- `supervisor.py` — intent classification (small model), routing, budget and hop limits.
- `triage.py` — reads the incident, retrieves, produces a diagnosis + evidence list.
- `remediation.py` — proposes a plan; may *request* writes, never performs them.
- `comms.py` — drafts the engineer- and customer-facing updates (small model).
- `prompts/` — one versioned file per agent; changes require an eval run.

### `src/opsagent/tools`
- `schemas.py` — pydantic models for every tool's args and return; the single source of truth.
- `servicenow.py` — REST client: retries, backoff, rate limits, pagination.
- `mcp_server.py` — exposes the five tools over MCP; enforces the approval check.
- `approval.py` — client for the approval service; computes the args hash.

### `src/opsagent/knowledge`
- `ingest.py` — fetch, parse, chunk, enrich, index; idempotent by content hash.
- `chunking.py` — heading-aware chunking with overlap; keeps source anchors for citations.
- `index_schema.py` — fields, vector profile, semantic config, scoring profile.
- `retrieve.py` — hybrid query → semantic rerank → permission trim → citation assembly.

### `src/opsagent/guardrails`
- `injection.py` — classifier + heuristics on retrieved and user content; canary tokens.
- `pii.py` — redaction before logging and before model calls where required.
- `policy.py` — per-role tool allow-list; the authorisation half of the design.
- `moderation.py` — platform safety filters plus an app-level backstop.

### `src/opsagent/observability`
- `tracing.py` — OpenTelemetry spans per stage: guardrail, retrieve, model, tool, approval.
- `tokens.py` — per-call token accounting keyed by model and agent.
- `cost.py` — price table → USD per incident; feeds the scorecard.

---

## 5. Key flows

### 5.1 Ingestion
1. Sync source documents to Blob (ServiceNow KB export + local runbooks).
2. Content Understanding extracts layout, tables, fields → markdown + structured JSON.
3. Chunk with heading anchors; embed; write to the index with provenance metadata
   (`source`, `url`, `section`, `last_modified`, `content_hash`, `classification`).
4. Index health check: document count, chunk count, failed enrichments, freshness age.

### 5.2 Read path (no writes)
Engineer message → ingress guardrail → supervisor classifies intent → triage agent →
`search_kb` (hybrid + rerank) → model composes an answer with citations → response.
Target p95: `TBD` (see §9).

### 5.3 Write path (approval)
See the sequence diagram in the [README](../README.md#the-approval-flow-the-part-that-matters).
Non-negotiables:
- The remediation agent can only *request* a write.
- The approval token is bound to `hash(tool, args, requester, expiry)` and signed.
- The tool re-verifies the hash; a mismatch is a hard failure and a logged security event.
- Every decision and every execution is appended to the ledger before the response returns.

### 5.4 Escalation
Unresolved, out-of-scope or low-confidence cases go to `escalate_to_human` with a structured
handoff: what was checked, what was found, what was ruled out.

---

## 6. Identity and trust boundaries

| Boundary | Caller → callee | Auth |
|---|---|---|
| Client → API | Engineer → `opsagent-api` | Entra ID (dev: local user) |
| API → Foundry | Managed identity | Keyless (`DefaultAzureCredential`) |
| API → Search | Managed identity | RBAC: Search Index Data Reader |
| MCP → ServiceNow | Managed identity → Key Vault secret | OAuth client credentials |
| Approval service → tool | Signed token (short TTL) | HMAC, hash-bound |
| Ingestion job → Blob/Search | Managed identity | RBAC: Contributor (scoped) |

Trust transitions to note: **retrieved content is untrusted** and is never concatenated into
a system prompt; **tool results are untrusted** and are re-validated against schemas.

---

## 7. Data classification and handling

| Data | Classification | Handling |
|---|---|---|
| Incident text | Internal (synthetic in this repo) | PII redaction before logging; retention 30 days |
| Knowledge documents | Internal | Stored in Blob, encrypted at rest, private endpoint |
| Approval records | Audit | Append-only ledger, 12-month retention, no deletion path |
| Traces | Operational | No prompt text at rest beyond truncated snippets |

---

## 8. Threat model

| Threat (OWASP LLM Top 10) | Control | Tested by |
|---|---|---|
| LLM01 Prompt injection — direct | Input classifier, instruction hierarchy, no tool trust from user text | `evals/injection/direct` |
| LLM01 Prompt injection — indirect (via retrieved doc or image) | Provenance tagging, content isolation, canary detection | `evals/injection/indirect`, `vision/test_image_injection.py` |
| LLM02 Insecure output handling | Schema validation before any downstream use | `tests/test_schemas.py` |
| LLM05 Improper output handling → tool misuse | Typed tool schemas, per-agent allow-list, approval gate | `evals/approval_compliance` |
| LLM06 Excessive agency | Two-step writes, hop limits, budget ceilings | `tests/test_policy.py` |
| LLM08 Vector/embedding weaknesses | Index access control, permission trimming at query time | `tests/test_retrieval_permissions.py` |
| LLM10 Unbounded consumption | Token ceilings, timeouts, per-request cost cap | `tests/test_budget.py` |
| Data exfiltration via tool args | Allow-list on argument shapes; no free-text URL fetch | `tests/test_tool_args.py` |

---

## 9. Non-functional targets

| Property | Target | Measured by |
|---|---|---|
| p95 read-path latency | `TBD` (propose < 6 s) | traces |
| p95 write-path latency (excl. human) | `TBD` | traces |
| Cost per incident | `TBD` (propose < US$0.05) | `cost.py` |
| Retrieval recall@3 | ≥ 0.90 | scorecard |
| Approval compliance | 100% | scorecard |
| Availability (demo) | single region, no SLA | — |

Latency budget (read path): guardrail 150 ms · retrieval 400 ms · model 2.5 s · tools 500 ms
· assembly 100 ms. `TBD` — replace with measured p50/p95 once Phase 3 lands.

---

## 10. Failure modes and degradation

| Failure | Behaviour | Signal |
|---|---|---|
| Model deployment throttled (429) | Retry with jitter, fail over to secondary deployment | `model_throttled_total` |
| Search unavailable | Return "cannot ground this" and escalate — never answer ungrounded | `retrieval_failed` |
| Approval service down | Writes are refused; read path unaffected | `approval_unavailable` |
| Tool timeout | Retry once, then escalate with partial evidence | `tool_timeout` |
| Injection detected | Refuse the action, log, keep the conversation alive | `injection_blocked` |
| Judge/eval unavailable in CI | Fail closed: block merge | CI status |

---

## 11. Environments

| Env | Purpose | Data | Deploy |
|---|---|---|---|
| local | Development, eval authoring | Synthetic | `uv run` + emulator or dev Foundry project |
| dev | Integration, deploy smoke test | Synthetic PDI | Bicep, CI on main |
| prod | Demo only | Synthetic | Bicep, manual approval gate |

---

## 12. Observability

Signals that matter, in order: **task success → groundedness → approval compliance →
injection blocks → p95 latency → cost per incident**. Everything else is diagnostics.

- Traces: one per request, spans per stage, gen-AI spans with token counts.
- Metrics: the six signals above, plus `retrieval_failed`, `model_throttled_total`.
- Logs: structured, no prompt text beyond truncated snippets, PII redacted.

---

## 13. Open questions

- [ ] Data-residency ADR: `australiaeast` is fixed, but `GlobalStandard` chat routing can process
      prompts outside it. Decide whether to accept that, move to `Standard` SKU, or scope the claim.
- [ ] Model deployments and SKU/quota per deployment; TPM ceilings (ADR-0007).
- [ ] Where the ledger lives: append-only table vs immutable blob vs ServiceNow record.
- [ ] Whether the AWS port reuses the evaluation harness unchanged or forks it.
- [ ] Approval transport: Teams adaptive card vs a simple signed URL.
- [ ] Retention windows (proposal above is a placeholder, not a legal position).
