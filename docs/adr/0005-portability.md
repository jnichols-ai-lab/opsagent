# ADR-0005: One evaluation set, two platforms — portability proven by scores

| Field | Value |
|---|---|
| Status | Proposed |
| Date | 2026-11-30 |
| Phase | 5 |
| Deciders | Jason Nichols |
| Supersedes | — |
| Related | ADR-0002, ADR-0004, ADR-0007 |

## Context

Claiming "I can architect across clouds" is worth nothing in an interview; a diagram proves
nothing. Brisbane demand is Microsoft-heavy but AWS appears in roughly a third of AI ads, and
architect roles ask for platform judgement, not platform loyalty.

The portability question that actually matters is: **which parts of this system are the
architecture, and which parts are Azure?**

## Decision

Keep the platform-specific parts behind four narrow interfaces — `ModelClient`, `Retriever`,
`ToolRegistry`, `MemoryStore` — and port the system to AWS Bedrock AgentCore with the
**same 60-case evaluation set unchanged**. Publish the score delta.

Azure is the primary implementation: Foundry Agent Service, Azure AI Search, Content
Understanding. AWS is the port: Bedrock models, Knowledge Bases, AgentCore Gateway, with
Strands for orchestration. Divergence is allowed and documented rather than hidden.

## Consequences

**Positive.** The portability claim becomes a number, not an adjective. The delta table is
genuinely interesting content — "here is the 8-point gap and here is exactly why" is what
senior architects talk about. It also stress-tests the interfaces; anything that leaks
platform detail shows up immediately.

**Negative.** Two deployments to maintain. Feature asymmetry is real: Content Understanding
and semantic ranker have no exact equivalents, so the AWS path will differ in extraction
quality and retrieval tuning. This is the honest finding, and it should be written down
rather than smoothed over.

**Neutral.** The evaluation harness is the asset that makes this possible; it is why ADR-0004
comes first.

## Alternatives considered

| Option | Why not |
|---|---|
| Diagram-only portability claim | Not credible to anyone technical |
| Azure-only | Leaves a third of the market unaddressed and weakens the architect story |
| Build AWS first | Local hiring is Microsoft-heavy; Azure is the better primary |
| Abstract everything behind a framework | Framework-specific abstractions that claim portability usually leak worse than four small interfaces |

## How we will know it worked

- The same 60 cases run on both platforms against the same dataset version.
- Task success within 5 points; a written explanation for any metric that is not.
- A table of "what actually changed" — services, auth model, extraction, cost.

## To complete

- [ ] Record the delta table: task success, groundedness, recall@3, latency, cost per case.
- [ ] Name the three things that did not port cleanly, and what you did about them.
- [ ] Decide whether the harness forks or stays single-source (open question in architecture §13).
