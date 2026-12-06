# ADR-0002: Grounded retrieval over fine-tuning; fine-tuning only for shape

| Field | Value |
|---|---|
| Status | Proposed |
| Date | 2026-11-30 |
| Phase | 1 |
| Deciders | Jason Nichols |
| Supersedes | — |
| Related | ADR-0004, ADR-0007 |

## Context

The knowledge base changes weekly: runbooks get revised, KB articles get retired, workarounds
get superseded. Three requirements follow, and they are not negotiable in a service-desk
context:

1. **Citation.** An engineer must be able to see which document a claim came from, and so
   must an auditor.
2. **Freshness.** A change lands on Monday; the assistant reflects it on Monday, not after the
   next training run.
3. **Permission trimming.** Not every engineer may see every article. Retrieval can enforce
   that per query; a fine-tuned model cannot unlearn a document.

## Decision

Ground answers in **hybrid retrieval over Azure AI Search** — BM25 plus vector, fused, then
semantic reranking, then permission trimming, then citation assembly. Chunking is
heading-aware with overlap and keeps a source anchor per chunk.

Fine-tuning is reserved for **shape, not knowledge**: response format, house tone, refusal
phrasing. If a fine-tune is ever added it will be evaluated against the same golden set as the
prompt it replaces, and it will not be used to carry facts.

## Consequences

**Positive.** Answers are auditable. Content updates are an ingestion problem, not a training
problem. Per-user access control is enforceable at query time. Retrieval quality becomes a
metric (recall@3), which makes it improvable.

**Negative.** Retrieval quality becomes the dominant failure mode — if the right chunk is not
in the top 3, no amount of prompt engineering rescues the answer. The ingestion pipeline
(parsing, chunking, enrichment, indexing) is real engineering, not a script. Long documents
with tables and diagrams need layout-aware extraction, which is why Content Understanding is
in the stack.

**Neutral.** Embedding model choice matters less than chunking and hybrid weighting; both are
measured rather than assumed.

## Alternatives considered

| Option | Why not |
|---|---|
| Fine-tune on the knowledge corpus | Cannot cite, cannot revoke per user, stale immediately; also fabricates confidently |
| Stuff everything into a long context window | Cost scales with corpus, no citations, latency unacceptable, still stale |
| BM25 only | Misses paraphrase and synonym-heavy incident language |
| Vector only | Loses exact-match on error codes, part numbers and article IDs — which is most of ITSM search |
| Agentic search (agent writes queries in a loop) | Higher latency and cost for a corpus this size; revisit beyond ~10^5 chunks |

## How we will know it worked

- recall@3 ≥ 0.90 on 15 labelled retrieval cases.
- 100% of grounded answers carry at least one resolvable citation.
- Ingest-to-queryable time under 15 minutes for a changed article.
- A documented threshold at which we would revisit (corpus size, or recall@3 stuck below 0.8
  after chunking and reranking work).

## To complete

- [ ] Record recall@3 for vector-only, BM25-only and hybrid — the comparison is the evidence.
- [ ] Note the chunk size and overlap actually chosen, and why.
- [ ] Cost per 1,000 queries for retrieval vs a fine-tuned alternative.
