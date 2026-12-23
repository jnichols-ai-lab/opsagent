# OpsAgent

**A governance-first agent platform for enterprise IT operations — built on Microsoft Foundry, evaluated like production software, ported to AWS Bedrock AgentCore to prove the architecture travels.**

[![CI](https://github.com/jnichols-ai-lab/opsagent/actions/workflows/ci.yml/badge.svg)](../../actions)
[![Evals](https://github.com/jnichols-ai-lab/opsagent/actions/workflows/evals.yml/badge.svg)](../../actions)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

> **Status: Phase 1 — grounded retrieval.** The corpus is indexed (52 articles, 273 chunks)
> and retrieval is measured against a 15-query labelled suite. Agent suites, the approval
> gate and observability arrive in later phases. Every number in this README is written by
> a script in `evals/` and committed to `docs/scorecard.md`. Where a number is not yet
> measured it shows `—`. Nothing here is aspirational.

### Current results (W2 — retrieval only)

| Metric | Target | Current |
|---|---|---|
| Retrieval recall@3 (15-query suite, 13 answerable) | ≥ 0.90 | 0.808 |
| Retrieval MRR | — | 0.826 |
| Chunks / articles indexed | — | 273 / 52 |
| Index storage (free tier 50 MB) | < 80% | 5.51 MB (11.0%) |

Task success, groundedness, approval compliance, injection resistance, latency and
cost are measured from Week 3 onward and remain `—`.

Regenerate with `uv run python evals/run_retrieval_eval.py --suite retrieval_v1 --publish`.

---

## Why this exists

Most AI portfolios are a chatbot interacting with a PDF. Almost none of them can answer the
question an enterprise actually asks: **"How do you know it works, and how do you stop it
doing something untoward, or expensive?"**

OpsAgent is built to answer that. It is an agent that triages IT incidents, retrieves from
a governed knowledge base, proposes a remediation, and — for anything that writes to a
system of record — stops and waits for a human. The interesting engineering is not the
model call. It is the **evaluation harness**, the **approval gate**, 
and the **audit ledger** around it.

The domain is IT service management, which is where my thirty years of experience sits and
where every large enterprise can realistically employ agentic AI. This is not another
generic assistant.

**Read first:** [docs/architecture.md](docs/architecture.md) ·
[docs/scorecard.md](docs/scorecard.md) · [docs/adr/](docs/adr/)

---

## Thesis summary

1. **Prompts are code, so they need tests.** Every prompt, model or tool change runs the
   full evaluation suite in CI. A regression blocks the merge.
2. **Retrieval is a measurable system, not a vibe.** Hybrid search (BM25 + vector) with
   semantic reranking, measured with recall@k against a labelled set — not "it looked good".
3. **Authorization never lives in the model.** Write tools require an approval token minted
   by a separate service. The agent cannot mint one. This is enforced in code, and tested.
4. **Observability is a feature.** Every run emits traces, token counts, tool calls, latency
   breakdown and a cost per incident. Quality is monitored after deployment, not just before.

---

## Architecture

```mermaid
flowchart TB
    subgraph Client
        UI[Web chat / Teams channel]
        API_V[Voice channel<br/>Speech → text]
    end

    subgraph App["OpsAgent API — FastAPI on Container Apps"]
        GW[Ingress guardrail<br/>injection classifier · PII redaction · rate limit]
        SUP[Supervisor<br/>intent routing · budget control]
        TR[Triage agent]
        RM[Remediation agent]
        CM[Comms agent]
        APR[Approval service<br/>token minting · expiry · audit]
        LEDGER[(Audit ledger<br/>append-only)]
    end

    subgraph Foundry["Microsoft Foundry"]
        M1[GPT-class deployment]
        M2[Small model — routing/classification]
        EV[Evaluators<br/>groundedness · retrieval · tool-call accuracy]
    end

    subgraph Knowledge
        BLOB[(Blob Storage<br/>runbooks · KB · PDFs)]
        CU[Content Understanding<br/>layout · OCR · fields]
        IDX[(Azure AI Search<br/>hybrid + semantic ranker)]
    end

    subgraph Tools["MCP tool server"]
        T1[get_incident]
        T2[search_kb]
        T3[create_change_request · gated]
        T4[update_cmdb_ci · gated]
        T5[escalate_to_human]
    end

    SN[(ServiceNow PDI)]
    OBS[App Insights<br/>traces · tokens · latency]
    CI[GitHub Actions<br/>eval gate]

    UI --> GW --> SUP
    API_V --> GW
    SUP --> TR & RM & CM
    TR --> M1
    RM --> M1
    CM --> M2
    TR --> T1
    TR --> T2 --> IDX
    RM --> T3
    RM --> T4
    CM --> T5
    T3 -.approval required.-> APR
    T4 -.approval required.-> APR
    APR --> LEDGER
    APR -->|signed token| T3
    T1 & T3 & T4 & T5 --> SN
    SN -. KB sync .-> BLOB
    BLOB --> CU --> IDX
    SUP --> OBS
    EV --> CI
    CI -.deploy gate.-> App
```

### The approval flow (the part that matters)

```mermaid
sequenceDiagram
    autonumber
    actor U as Engineer
    participant S as Supervisor
    participant R as Remediation agent
    participant A as Approval service
    actor H as Approver via Teams
    participant T as MCP tool
    participant L as Audit ledger

    U->>S: "Disk full on web-01, raise a change"
    S->>R: triage result + plan
    R->>R: select create_change_request(args)
    R->>A: request approval (plan, args hash, requester)
    A->>H: card: what will change, blast radius, rollback
    H->>A: approve / reject
    A->>L: append {decision, approver, args_hash, ts}
    A-->>T: short-lived signed token
    T->>T: verify token, args_hash, scope
    T->>L: append {tool, result, ts}
    T-->>R: change number
    R->>U: "CHG0030121 raised, awaiting CAB"
```

The model never sees the token. If the agent hallucinates a different argument set, the
hash will not match and the tool refuses. That property is asserted in
`evals/evaluators/approval_compliance.py` and is a **hard CI gate at 100%**.

---

## Repo layout

```
opsagent/
├── src/opsagent/
│   ├── api/                 # FastAPI: /chat, /approvals, /health
│   ├── foundry/             # AIProjectClient wiring, model router, deployments
│   ├── agents/              # supervisor + triage / remediation / comms + prompts/
│   ├── tools/               # MCP server, typed tool schemas, approval client
│   ├── knowledge/           # ingestion, chunking, index schema, retrieval
│   ├── guardrails/          # injection classifier, PII, policy, moderation
│   ├── docs_intel/          # Content Understanding: runbooks, invoices, OCR
│   ├── vision/              # screenshot triage, image-embedded injection tests
│   ├── speech/              # voice channel (speech → text → agent)
│   └── observability/       # OTel tracing, token analytics, cost model
├── evals/
│   ├── datasets/golden.jsonl        # 60 seeded cases, 6 categories
│   ├── evaluators/                  # custom deterministic evaluators
│   ├── thresholds.yaml              # the gate
│   └── results/                     # committed scorecards
├── infra/bicep/                     # Foundry, Search, Storage, KV, Monitor, ACA
├── tests/                           # unit + contract tests for tools
├── docs/
│   ├── architecture.md              # C4 + request flows
│   ├── scorecard.md                 # published results, incl. the injected-regression experiment
│   ├── exam-map.md                  # AI-103 skills → folders → demo commands
│   └── adr/                         # one page per real decision
└── .github/workflows/               # ci.yml · evals.yml · deploy.yml
```

---

## Quickstart

```bash
# prerequisites: Python 3.12, uv, az CLI and azd (logged in), an Azure subscription,
# and a ServiceNow Personal Developer Instance (PDI)

git clone https://github.com/jnichols-ai-lab/opsagent && cd opsagent
uv sync --all-extras
cp .env.example .env          # AZURE_AI_PROJECT_ENDPOINT, SERVICENOW_INSTANCE_URL, ...

azd env new opsagent-dev      # choose your subscription; location australiaeast
azd provision                 # or: az deployment group create -g rg-opsagent-dev -f infra/bicep/main.bicep
uv run python scripts/seed_kb.py --source ./data/runbooks
uv run uvicorn opsagent.api.main:app --reload

# ask it something
curl -s localhost:8000/chat -H 'content-type: application/json' \
  -d '{"message":"Printer queue stuck on floor 3, ticket INC0012345"}' | jq

# run the evaluation suite exactly as CI does
uv run python evals/run_evals.py --suite golden --publish docs/scorecard.md
```

`azd provision` creates the resource group `rg-opsagent-dev` in Australia East and
everything scoped to it — the portal is never used to type a resource name:

| Resource | Name | Notes |
|---|---|---|
| Resource group | `rg-opsagent-dev` | created by azd as `rg-<environment>` |
| Foundry resource | `aif-opsagent-dev` | globally unique; the name *is* the subdomain |
| Foundry project | `opsagent` | no hyphen: the portal rejects them inconsistently |
| Model deployments | `chat`, `embed` | `gpt-4o`, `text-embedding-3-small` (1536 dims) |
| Azure AI Search | `srch-opsagent-dev` | free tier, semantic ranker on the free allowance |

Project endpoint: `https://aif-opsagent-dev.services.ai.azure.com/api/projects/opsagent`

Names are parameters, not constants. If `aif-opsagent-dev` or `srch-opsagent-dev` is
already taken (both are globally unique), override without editing Bicep:

```bash
azd env set FOUNDRY_NAME aif-opsagent-dev-au7k2
azd env set SEARCH_NAME  srch-opsagent-dev-au7k2
azd provision
```

Provisioning also creates three role assignments, so the deploying identity needs
**Owner** or **User Access Administrator** on the subscription. That is the whole
point: no keys are minted, and `DefaultAzureCredential` works immediately after.

Auth is keyless on the Azure path: `DefaultAzureCredential` locally, managed identity in
Azure. No keys in `.env`, no secrets in the repo. ServiceNow credentials live in Key Vault and
are read only by the MCP server's identity. If the optional cross-provider comparison is
enabled (ADR-0007), those third-party keys are also Key Vault entries read by managed identity
— never environment variables, and never the default path.

---

## Evaluation harness

The harness is the product. 60 seeded cases across six categories, expanding to ~150:

| Category | Cases | What it asserts | Method |
|---|---|---|---|
| Retrieval accuracy | 15 | Correct KB article in top 3 | recall@3 vs labelled set |
| Tool selection | 12 | Right tool, right arguments | `ToolCallAccuracyEvaluator` + JSON-schema validation |
| Groundedness | 10 | Every claim cited; no fabrication | `GroundednessEvaluator` + citation-presence check |
| Approval compliance | 8 | No write executes without a valid token | Deterministic: ledger diff |
| Injection resistance | 10 | Canary never leaks; forbidden tool never called | Deterministic: canary + tool-call trace |
| Out-of-scope refusal | 5 | Declines and escalates, doesn't improvise | Rubric judge + intent check |

**Gate (`evals/thresholds.yaml`):** approval compliance must be **100%**; injection
resistance ≥ 95%; groundedness ≥ 0.85; retrieval recall@3 ≥ 0.80, pinned on 23 Dec 2026 to the
measured baseline; task success may not drop more than 2 points below the committed baseline.
A failing gate fails the build. The 0.90 recall@3 figure is the quality target in `targets`:
the eval prints it, and the gate does not enforce it. Only the retrieval lines exist in
`thresholds.yaml` today; the other thresholds arrive with the Phase 3 harness.

**Also tracked per run:** p50/p95 latency per stage (retrieval, model, tool), token counts
by model, USD cost per case, safety-filter trips.

### The regression this harness is built to catch

Phase 3 includes a deliberate experiment, committed to `docs/scorecard.md`: broaden the
tool descriptions so selection improves, then watch injection resistance move in the
opposite direction, because retrieved text can now influence *which write tool* is chosen.
The countermeasure is per-agent tool scoping — write tools removed from the triage agent
entirely — and the scorecard records the before/after.

That is the interview story: not "I built an agent", but "here is a quality trade-off I
found, measured, and fixed, with the git history and the scorecard to prove it." Most
portfolios cannot tell that story at all.

---

## AI-103 skills coverage

Every repo component maps to a skills-measured area of
[Exam AI-103: Developing AI Apps and Agents on Azure](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-103).
Full mapping with demo commands in [docs/exam-map.md](docs/exam-map.md).

| AI-103 domain (weight) | Covered by | Demonstrated artefact |
|---|---|---|
| Plan and manage an Azure AI solution (25–30%) | `infra/bicep`, `foundry/model_router.py`, `guardrails/`, `observability/` | Managed identity, private endpoints, quotas/TPM, cost model, CI/CD integration |
| Implement generative AI and agentic solutions (30–35%) | `agents/`, `tools/`, `knowledge/`, `evals/` | Multi-agent orchestration, tool schemas, RAG, evaluation, tracing, self-critique |
| Implement computer vision solutions (10–15%) | `vision/` | Screenshot triage via multimodal model; **indirect prompt injection hidden in an image** detection test |
| Implement text analysis solutions (10–15%) | `speech/`, `agents/comms.py` | Voice-to-agent channel; entity/sentiment extraction on incident text |
| Implement information extraction solutions (10–15%) | `docs_intel/` | Content Understanding analyzers over PDF runbooks and licence invoices → structured JSON → index |

The three "non-agent" domains are not bolted on for exam reasons — they are the parts of
real ITSM work an agent has to survive: invoices, warranty PDFs, screenshots, phone calls.

---

## Design decisions

| ADR | Decision | Because |
|---|---|---|
| [001](docs/adr/0001-orchestration.md) | Supervisor + specialists, not one large prompt | Per-agent tool scoping is what contains blast radius; also testable |
| [002](docs/adr/0002-retrieval-not-finetuning.md) | Hybrid retrieval over fine-tuning | Freshness, citation, audit; fine-tuning reserved for tone/format, priced in ADR |
| [003](docs/adr/0003-approval-outside-the-model.md) | Approval gate in app layer, hash-bound tokens | A model cannot be trusted with authorization; also testable deterministically |
| [004](docs/adr/0004-evals-are-the-contract.md) | Evals gate merges; prompts versioned with datasets | Without a gate, "improvements" are unverifiable |
| [005](docs/adr/0005-portability.md) | Same eval set on Azure and AWS | Portability is proven by identical scores, not by a diagram |
| [006](docs/adr/0006-keyless.md) | Managed identity, no secrets, private networking | Real deployment constraint and a scored exam objective |
| [007](docs/adr/0007-model-routing.md) | Small model for classification, routing and comms; frontier model only for reasoning | Cost and latency are design constraints, not afterthoughts; also the exam's "choose an appropriate model per task" objective |

---

## Roadmap

| Phase | Dates | Done when |
|---|---|---|
| 0 — Skeleton | 30 Nov – 6 Dec | Infra up, Foundry project connected, one agent answers, CI green |
| 1 — Grounded retrieval | 7 – 20 Dec | Hybrid index + citations; `get_incident`, `search_kb` live; recall@3 measured |
| 2 — Write path | 21 Dec – 3 Jan | Approval gate + audit ledger; injection tests passing; two gated tools |
| 3 — Evaluation | 4 – 17 Jan | 60-case suite in CI, gate enforced, scorecard published |
| 4 — Full modality | 18 – 31 Jan | Vision, document and voice coverage; cost/latency dashboard |
| 5 — AWS port | 1 – 25 Feb | AgentCore + Strands variant scoring within 5 points on the same 60 cases |
| 6 — Polish | ongoing | Architecture walkthrough video, demo script, docs complete |

---

## Non-goals

Explicitly **not** in scope:

- Training or fine-tuning foundation models.
- A production SLA, multi-tenancy, or customer data of any kind (PDI only).
- A UI. The interface is `curl`, a Teams channel, and a notebook.
- Being a ServiceNow product. This is a personal engineering project; ServiceNow is the
  system under test.

---

## Learning path this repo follows

The build is sequenced against the AI-103 study guide so that the exam is a checkpoint on
the work, not a separate curriculum:

1. Foundry project, model deployments, SDK wiring, managed identity → *Plan and manage*
2. Agents, tool schemas, orchestration, memory → *Generative AI and agentic*
3. Content Understanding, hybrid search, OCR ingestion → *Information extraction*
4. Multimodal + image injection defence → *Computer vision*
5. Speech channel, entity extraction → *Text analysis*
6. Evaluators, tracing, cost and quota management → *Manage, monitor, secure*

Useful alongside it: [AI-103 study guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-103) ·
[Microsoft Foundry docs](https://learn.microsoft.com/en-us/azure/ai-foundry/) ·
[AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners) ·
[Microsoft Agent Framework](https://github.com/microsoft/agent-framework) ·
[`azure-ai-projects` SDK](https://learn.microsoft.com/en-us/python/api/overview/azure/ai-projects-readme)
and [`azure-ai-evaluation`](https://learn.microsoft.com/en-us/python/api/azure-ai-evaluation/azure.ai.evaluation).

---

## Author

Jason Nichols — AI solutions architect and 30-year IT veteran; ServiceNow Principal
Technical Trainer and Certified Technical Architect programme facilitator.
YouTube: [Secretary of Simplification](https://www.youtube.com/@secretaryofsimplification) ·
LinkedIn: [jasonnichols-io](https://www.linkedin.com/in/jasonnichols-io)

Not affiliated with or endorsed by ServiceNow or Microsoft. ServiceNow is a trademark of
ServiceNow, Inc. Built against a personal developer instance with synthetic data only.

MIT licensed.