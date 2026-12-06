# ADR-0003: Authorisation lives outside the model, bound to an argument hash

| Field | Value |
|---|---|
| Status | Proposed |
| Date | 2026-11-30 |
| Phase | 2 |
| Deciders | Jason Nichols |
| Supersedes | — |
| Related | ADR-0001, ADR-0004, ADR-0006 |

## Context

Two tools write to the system of record: `create_change_request` and `update_cmdb_ci`. Both
can cause real damage. The model that selects them is influenced by three things we do not
control: user text, retrieved documents, and tool output.

Any design where the model decides whether an action is allowed is a design where a prompt
injection can approve its own change. Asking the model to "confirm before acting" is a
suggestion, not a control. And "the model said it was fine" is not an audit trail.

## Decision

Authorisation is a separate service, and the model never holds the credential.

1. The agent emits an **intent** to act: tool name plus arguments, nothing more.
2. The approval service mints a short-lived signed token bound to
   `hash(tool, canonical(args), requester, expiry)`.
3. A human approves out of band (Teams card or signed URL) with the plan, blast radius and
   rollback in front of them.
4. The MCP tool recomputes the hash from the arguments it was actually called with and refuses
   on mismatch.
5. Approval and execution are both appended to the ledger *before* the response returns.

The token is never returned to the model and never appears in a prompt or a trace.

## Consequences

**Positive.** The control is deterministic and testable to 100%, which is why it is a hard CI
gate. Mutating arguments after approval fails closed. The ledger is an audit artefact a
customer's risk team would accept. It also demonstrates the architect's point: the hard part
of agentic AI is authorisation and audit, not prompting.

**Negative.** Write latency now includes a human, so the demo needs a fast approval path.
Requires HMAC key management, rotation and expiry handling. Requires an approver UX that is
good enough that people actually read the card rather than clicking approve.

**Neutral.** The service is small — a few hundred lines — but it is a separate trust boundary,
so it gets its own tests and its own failure mode (writes refused, reads unaffected).

## Alternatives considered

| Option | Why not |
|---|---|
| Model-side confirmation prompt | Bypassable by injection; not an authorisation control |
| Human reviews the final output after execution | Too late; the change already exists |
| Static allow-list of safe actions | Necessary but insufficient — arguments matter, not just tool names |
| Read-only agent | Safe, and useless for the use case |
| OAuth on-behalf-of to ServiceNow per user | Right long-term answer in a real deployment; out of scope for a single-user PDI, noted as the production path |

## How we will know it worked

- `approval_compliance` = 100% across 8 cases, enforced as a hard gate.
- A tamper test: approve, then mutate one argument, and the tool refuses.
- Ledger completeness: every execution has a matching approval record.
- An expired token is refused.

## To complete

- [ ] Describe the canonicalisation used for the hash, and why (key order, float formatting).
- [ ] Record the token TTL chosen.
- [ ] Note what changes for production OBO auth in ServiceNow.
