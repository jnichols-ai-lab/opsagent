# ADR-0001: Supervisor and specialists, not one large prompt

| Field | Value |
|---|---|
| Status | Proposed |
| Date | 2026-11-30 |
| Phase | 1–2 |
| Deciders | Jason Nichols |
| Supersedes | — |
| Related | ADR-0003, ADR-0004, ADR-0007 |

## Context

The obvious design is one agent, one prompt, all five tools. It is also the design that
fails in an enterprise setting:

- **Tool selection degrades as the toolset grows.** Ten tools in one prompt and the model
  starts reaching for plausible-but-wrong ones. Ours is five today and will grow.
- **Blast radius is unbounded.** If the triage path can see `create_change_request`, then any
  text that reaches the triage prompt can influence a write. That is a security property, not
  a prompt-quality issue.
- **Nothing is independently testable.** With one prompt there is one output to score, so a
  retrieval failure and a reasoning failure look identical.
- **Cost is paid on every turn.** A single prompt containing every tool schema, every policy
  and every example is resent on each call.

## Decision

Orchestrate with a **supervisor plus three specialists**:

- Supervisor: intent classification on a small model, routing, hop limit, budget ceiling.
- Triage: read tools only (`get_incident`, `search_kb`).
- Remediation: may *request* gated write tools; performs none.
- Comms: drafting on a small model; no tools.

Each agent has its own prompt file, its own tool subset, its own model tier, and its own
evaluation slice. Hand-offs are typed messages and are traced.

## Consequences

**Positive.** Write tools are structurally unreachable from the path that reads untrusted
content. Each agent can be scored separately, so failures localise. Per-agent model tiers cut
cost without cutting quality where it matters. Prompts stay small enough to review.

**Negative.** More round trips, so latency rises — bounded by the hop limit, measured in the
scorecard. More prompts to maintain and version. Debugging requires tracing, because a single
log line no longer tells the story.

**Neutral.** The supervisor is a router, not an intelligence; most of its work is a
classification problem that a small model handles well.

## Alternatives considered

| Option | Why not |
|---|---|
| Single ReAct agent with all tools | Fails the blast-radius test; untestable per stage |
| Fixed workflow / state machine only | Right answer for the deterministic 20% of intents; too rigid for free-text diagnosis. Used as a rules-first path *inside* the supervisor |
| One agent per tool | Explosion of prompts and hand-offs for no gain |
| Hosted single agent, platform-managed | Less control over tool scoping, which is the whole point here |

## How we will know it worked

- Tool-selection accuracy ≥ 0.90 on the 12 tool-selection cases.
- Injection resistance 100% on the write-path cases, because triage cannot see write tools.
- Hop count p95 ≤ 3, visible in traces.
- A trace for a single incident fits on one screen.

## To complete

- [ ] Record measured hop count and latency delta vs the single-agent baseline.
- [ ] Link the PR that introduced the specialist split.
- [ ] Revisit if the toolset exceeds ~12 tools across all agents.
