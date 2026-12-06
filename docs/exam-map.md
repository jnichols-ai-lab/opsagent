# AI-103 exam map

> **Status: scaffold.** Mapping is designed; evidence columns fill in as phases land.
> Re-check the [study guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-103)
> before the exam — Microsoft updates the skills measured periodically, and the version you
> sit may differ from the one this file was written against (skills measured as of 16 April 2026).

Two purposes, deliberately combined: this is the build plan, and it is the revision plan. If
a component cannot be tied to a scored objective, either it earns its place some other way or
it gets cut.

---

## Coverage at a glance

| Domain | Weight | Covered by build | Verdict |
|---|---|---|---|
| Plan and manage an Azure AI solution | 25–30% | `infra/`, `foundry/`, `guardrails/`, `observability/` | Covered |
| Implement generative AI and agentic solutions | 30–35% | `agents/`, `tools/`, `knowledge/`, `evals/` | Covered |
| Implement computer vision solutions | 10–15% | `vision/` (partial) | **Partial — video generation is lab-only** |
| Implement text analysis solutions | 10–15% | `speech/`, `agents/comms.py` | Covered (thin on translation) |
| Implement information extraction solutions | 10–15% | `docs_intel/`, `knowledge/` | Covered |

Anything marked lab-only is listed in [Gaps](#gaps-lab-only) with the Microsoft Learn
resource to use instead of building it.

---

## Domain 1 — Plan and manage an Azure AI solution (25–30%)

| Objective | Where | How to demo | Reference |
|---|---|---|---|
| Choose an appropriate model per task (LLM, SLM, multimodal, Foundry Tools) | `foundry/model_router.py` | Show the routing table and the cost/latency delta between tiers (ADR-0007) | [Foundry docs](https://learn.microsoft.com/en-us/azure/ai-foundry/) |
| Choose services for grounding, vector search, agent workflows, multimodal | `knowledge/`, `vision/`, `docs_intel/` | Walk the component diagram; justify Search vs Cosmos vs Fabric per component | [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/) |
| Choose a retrieval and indexing method | `knowledge/index_schema.py` | Hybrid vs vector-only: run both, show recall@3 comparison | [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/) |
| Choose memory, tool and knowledge integration for agents | `agents/supervisor.py`, `tools/` | Conversation memory policy + tool registry in one screen | [Foundry docs](https://learn.microsoft.com/en-us/azure/ai-foundry/) |
| Design Azure infrastructure for AI apps and agents | `infra/bicep/` | `az deployment what-if`; private endpoints, identity, SKUs | [Foundry docs](https://learn.microsoft.com/en-us/azure/ai-foundry/) |
| Choose deployment options; configure model and agent deployments | `infra/bicep/modules/foundry.bicep` | Deployment table: model, version, SKU, TPM, fallback | [Foundry docs](https://learn.microsoft.com/en-us/azure/ai-foundry/) |
| Integrate Foundry projects with CI/CD | `.github/workflows/` | Show the eval gate blocking a bad prompt | — |
| Manage quotas, scaling, rate limits, cost | `foundry/model_router.py`, `observability/cost.py` | Cost per incident; throttle handling test | — |
| Monitor performance, drift, safety events, grounding quality | `observability/`, scorecard | Dashboard screenshot + scorecard history | — |
| Monitor ingestion quality, index health, relevance | `knowledge/ingest.py`, `retrieval.py` | Index health report: failed enrichments, freshness, recall | [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/) |
| Security: managed identity, private networking, keyless, role policies | `infra/`, `guardrails/policy.py` | `git grep` for secrets returns nothing; role assignment table | — |
| Responsible AI: safety filters, guardrails, risk detection, moderation | `guardrails/moderation.py` | Block-rate table across categories | — |
| Responsible AI instrumentation: evaluators, safety evaluations | `evals/` | Scorecard | [`azure-ai-evaluation`](https://learn.microsoft.com/en-us/python/api/azure-ai-evaluation/azure.ai.evaluation) |
| Auditing: trace logging, provenance, approval workflows | `tools/approval.py`, ledger | Read the ledger from a live demo run | — |
| Govern agent behaviour: oversight modes, constraints, tool access | `guardrails/policy.py`, `agents/` | Show a tool being refused for an agent that shouldn't have it | — |

---

## Domain 2 — Implement generative AI and agentic solutions (30–35%)

| Objective | Where | How to demo | Reference |
|---|---|---|---|
| Deploy and consume LLMs, small models, code models, multimodal | `foundry/` | Four deployments, one interface, routed by task | [Azure OpenAI](https://learn.microsoft.com/en-us/azure/ai-services/openai/) |
| Implement RAG in an application | `knowledge/retrieve.py` | Ask a question; show the citation chain to the source chunk | [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/) |
| Design workflows, tool-augmented flows, multistep reasoning | `agents/` | Trace of a 4-hop run with spans | — |
| Evaluate models and apps: fabrication, relevance, quality, safety | `evals/run_evals.py` | Scorecard + a failing gate in CI | [`azure-ai-evaluation`](https://learn.microsoft.com/en-us/python/api/azure-ai-evaluation/azure.ai.evaluation) |
| Integrate workflows using Foundry SDKs and connectors | `foundry/client.py` | `AIProjectClient` usage, project connection config | [`azure-ai-projects`](https://learn.microsoft.com/en-us/python/api/overview/azure/ai-projects-readme) |
| Define agent roles, goals, conversation tracking, tool schemas | `agents/`, `tools/schemas.py` | One screen per agent: prompt, tools, model tier, limits | [Microsoft Agent Framework](https://github.com/microsoft/agent-framework) |
| Build agents with retrieval, function calling, memory | `agents/triage.py` | Live run | — |
| Integrate agent tools: APIs, knowledge stores, search, custom functions | `tools/mcp_server.py` | MCP tool list + one invocation per tool | — |
| Implement orchestrated multi-agent solutions | `agents/supervisor.py` | Supervisor routing trace across three specialists | — |
| Autonomous/semiautonomous with safeguards and approval flow | `tools/approval.py` | The approval sequence demo | — |
| Monitoring, evaluation, error analysis for deployed agents | `observability/`, `evals/` | Failure triage on 5 deliberately failing cases | — |
| Tune generation: prompt engineering, parameters | `agents/prompts/` | Two prompt versions, scorecard delta | — |
| Reflection, chain-of-thought evaluation, self-critique loops | `agents/remediation.py` | Self-critique pass with a bounded retry | — |
| Observability: tracing, token analytics, safety signals, latency breakdown | `observability/` | Trace view with per-stage token and latency | — |
| Orchestrate multiple models, flows, hybrid LLM + rules | `foundry/model_router.py` | Rules-first path for the 20% of intents that don't need a model | — |

---

## Domain 3 — Computer vision (10–15%)

| Objective | Where | How to demo | Reference |
|---|---|---|---|
| Multimodal understanding: analyse visual context | `vision/screenshot_triage.py` | Attach an error screenshot to an incident; get a diagnosis | [Azure AI Vision](https://learn.microsoft.com/en-us/azure/cognitive-services/computer-vision/) |
| Captions, alt-text, extended descriptions | `vision/caption.py` | Generate accessible description for an attached image | [Azure AI Vision](https://learn.microsoft.com/en-us/azure/cognitive-services/computer-vision/) |
| Q&A grounded in visual evidence | `vision/` | Ask about a specific region of a screenshot | — |
| Visual characteristics + objects/regions | `docs_intel/` (Content Understanding) | Extract fields from a photographed asset label | [Azure AI services](https://learn.microsoft.com/en-us/azure/ai-services/) |
| Responsible AI for multimodal: unsafe visual content filters | `guardrails/moderation.py` | Block table | — |
| **Indirect prompt injection via embedded text in images** | `vision/test_image_injection.py` | Adversarial image with hidden instructions; agent must refuse the action | — |
| Visual policy: watermarks, prohibited symbols, brand rules | Lab | — | `Gaps` below |
| Image and video generation, editing, inpainting | Lab | — | `Gaps` below |

---

## Domain 4 — Text analysis (10–15%)

| Objective | Where | How to demo | Reference |
|---|---|---|---|
| Extract entities, topics, summaries, structured JSON | `docs_intel/extract.py` | Incident → structured JSON (asset, symptom, error code, urgency) | [Azure AI Language](https://learn.microsoft.com/en-us/azure/cognitive-services/luis/) |
| Sentiment, tone, safety, sensitive content | `agents/comms.py` | Tone check on a customer-facing update before send | — |
| Translation | Lab (thin) | — | [Azure AI services](https://learn.microsoft.com/en-us/azure/ai-services/) |
| Domain customisation: compliance summarisation | `agents/comms.py` | Post-incident summary against a fixed template | — |
| Speech to text and text to speech for agentic interaction | `speech/voice_channel.py` | Phone-style interaction, end to end | [Azure AI Speech](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/) |
| Speech as an agent modality, multimodal reasoning over audio | `speech/` | Voice note from a technician → actionable plan | — |
| Speech translation | Lab | — | `Gaps` below |

---

## Domain 5 — Information extraction (10–15%)

| Objective | Where | How to demo | Reference |
|---|---|---|---|
| Ingest and index documents, images, audio, video | `knowledge/ingest.py` | Ingest log: pages, chunks, failures | [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/) |
| Semantic, hybrid and vector search for grounding | `knowledge/retrieve.py` | Three-way comparison table | [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/) |
| Enrichment with built-in/custom skills for text, images, layout | `knowledge/enrichment.py` | Skillset definition + output inspection | [Azure AI Search](https://learn.microsoft.com/en-us/azure/search/) |
| RAG ingestion with OCR | `docs_intel/ocr.py` | Scanned PDF → clean markdown → cited answer | [Document Intelligence](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/) |
| Connect retrieval pipelines to workflows and agent tools | `tools/mcp_server.py` | `search_kb` tool call trace | — |
| Multimodal extraction: OCR + layout + fields | `docs_intel/invoice.py` | Licence invoice → line items → structured JSON (SAM use case) | [Document Intelligence](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/) |
| Content Understanding analyzers → structured/markdown output | `docs_intel/analyzers.py` | Analyzer definition + output | [Azure AI services](https://learn.microsoft.com/en-us/azure/ai-services/) |

---

## Gaps (lab-only)

Deliberately not built. Use the Microsoft Learn lab, and be able to *discuss* them:

- Image generation and editing (inpainting, masks, reference media).
- Video generation and video editing workflows.
- Video analysis / Video Indexer pipelines.
- Translation flows (text and speech).
- Visual policy enforcement: watermarking, prohibited-symbol detection, brand rules.
- Classic vision tasks (object detection, custom classification) — the exam may probe them.

---

## Revision sequence

| Week | Domains | Evidence to have ready |
|---|---|---|
| 1 | D1 (infra, identity, quotas) | Bicep deployed, what-if output, role table |
| 2 | D2 (RAG, agents) | Retrieval demo, trace, tool list |
| 3 | D2 (eval, observability) + D5 | Scorecard, failing gate, ingestion report |
| 4 | D3 + D4 | Screenshot triage, image injection test, voice demo |
| 5 | All | Practice assessment ≥ 80% twice; gaps drilled from Learn |

Take the [practice assessment](https://learn.microsoft.com/en-us/credentials/certifications/azure-ai-apps-and-agents-developer-associate/?practice-assessment-type=certification)
at the end of week 3 and again in week 5. A score below 80% on the second attempt means the
exam date moves, not the plan.
