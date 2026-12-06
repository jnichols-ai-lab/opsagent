# ADR-0007: Route by task; the frontier model is not the default

| Field | Value |
|---|---|
| Status | Proposed |
| Date | 2026-11-30 |
| Phase | 1, 4 |
| Deciders | Jason Nichols |
| Supersedes | — |
| Related | ADR-0001, ADR-0002, ADR-0005 |

## Context

Three different jobs are being done: classification and routing (short, structured, high
volume), reasoning over retrieved evidence (long, ambiguous, low volume), and drafting prose
(short, stylistic). Using one frontier model for all three is the default and it is
expensive, slow, and — for classification — no more accurate.

Cost and latency are design constraints here, not afterthoughts: the target is a per-incident
cost low enough to survive a finance conversation, and a p95 that an engineer will tolerate.

## Decision

A **routing table**, in one place (`foundry/model_router.py`), mapping task → deployment:

| Task | Tier | Why |
|---|---|---|
| Intent classification, routing | Small model | Short input, fixed label set, deterministic-ish; also cheap enough to run every turn |
| PII / injection screening | Small model + rules | Rules first; model only for the residue |
| Triage reasoning over evidence | Frontier model | Multi-document reasoning with citations |
| Remediation planning | Frontier model | Highest-consequence output in the system |
| Comms drafting | Small model | Formatting, not reasoning |
| Screenshot analysis | Multimodal model | Only model that can see it |

Plus: per-request token ceilings, a hop limit, and a **fallback deployment** per tier so a
throttled primary degrades rather than fails.

### Provider mix

Three provider accounts are available (Azure PAYG, Anthropic, DeepSeek), which turns the
routing table from an assertion into an experiment. The rules that keep it defensible:

| Concern | Rule |
|---|---|
| Embeddings | Single provider, no exceptions. Vectors from different models do not share a space; a mixed index degrades recall silently. |
| Default path | Microsoft Foundry, managed identity, no key. Every other provider is an *alternative* behind one `MODEL_PROVIDER` flag, never the silent default. |
| Credentials | Third-party keys live in Key Vault and are readable only by the app's managed identity. No key in `.env`, no key in the repo, no key in a notebook. |
| Data egress | Sending incident text to a non-Azure provider crosses the boundary the rest of this design defends. Any task routed off-Azure must be listed in the table above with its justification, and the demo runs on synthetic data only. |
| Evaluation | The judge must be a different model family from the system under test. Judging is the one place where a second provider improves rigour rather than weakening governance. |

Candidate assignments, to be measured, not assumed: intent classification and guardrail
residue → DeepSeek small tier; remediation planning and hard triage → Claude frontier;
default reasoning and multimodal → Foundry deployment. Every assignment must justify itself
with task success, cost per incident and p95 on the same 60 cases.

## Consequences

**Positive.** Meaningful cost and latency reduction with no measured loss on the routing and
comms paths. Resilience improves because each tier has a fallback. The routing table doubles as
documentation — one screen explains the cost model.

**Negative.** More deployments to configure and monitor, more quota to manage — and, if the
provider mix is used, one long-lived third-party key per provider, each an egress path and a
rotation obligation. There is a
quality cliff risk on edge-case intents that a small model misclassifies, which is why routing
accuracy is its own eval slice rather than an assumption. Two models mean two version-pinning
problems.

**Neutral.** The exam explicitly scores "choose an appropriate model for each task", so the
routing table is also revision material.

## Alternatives considered

| Option | Why not |
|---|---|
| One frontier model everywhere | Simplest; 3–5× the cost for no quality gain on half the calls |
| All small models | Cheaper still; fails the multi-document reasoning cases |
| Per-request dynamic routing by a classifier | Over-engineering at this volume; revisit at scale |
| Rules-only for routing | Handles maybe 60% of intents; the rest are free-text |

## How we will know it worked

- Cost per incident and p95 latency in the scorecard, split by tier.
- Routing accuracy ≥ 0.95 on a labelled intent set.
- Task success unchanged versus an all-frontier baseline (the control run).
- Throttle test: forced 429 on the primary falls over to the fallback and completes.

## To complete

- [ ] Record the measured cost delta vs the all-frontier control.
- [ ] Document the TPM/quota per deployment and the fallback order.
- [ ] Note any task where the small model was tried and rejected, with the numbers.
- [ ] Cross-provider comparison on the same 60 cases: Foundry-only vs routed (DeepSeek small
      tier, Claude reasoning tier). Record task success, cost per incident and p95 for each.
- [ ] Record the judge-consistency result (Claude judging Foundry output, checked against a
      second family) so the scorecard can state its judge bias rather than hide it.
