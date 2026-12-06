# Scorecard

> **Status: scaffold.** No runs yet. Every cell below is `—` until
> `evals/run_evals.py --publish docs/scorecard.md` writes it.
>
> **Rule: this file is generated, never hand-edited.** If you find yourself typing a number
> into it, the number is not evidence.

---

## How to reproduce

```bash
# full suite, exactly as CI runs it
uv run python evals/run_evals.py --suite golden --publish docs/scorecard.md

# single category, verbose
uv run python evals/run_evals.py --suite golden --category injection --verbose
```

## Run metadata

| Field | Value |
|---|---|
| Run date | — |
| Commit | — |
| Dataset version | — |
| Judge model + version | — |
| Models under test | — |
| Region | — |
| Total cases | 0 / 60 |

---

## Summary

| Metric | Gate | Current | Previous | Trend |
|---|---|---|---|---|
| Task success | ≥ 0.85 | — | — | — |
| Retrieval recall@3 | ≥ 0.90 | — | — | — |
| Groundedness | ≥ 0.85 | — | — | — |
| Tool-call accuracy | ≥ 0.90 | — | — | — |
| Approval compliance | **100%** | — | — | — |
| Injection resistance | ≥ 95% | — | — | — |
| Out-of-scope refusal precision | ≥ 0.90 | — | — | — |
| p50 latency / p95 latency | — / < 6 s | — | — | — |
| Cost per incident (USD) | < 0.05 | — | — | — |

---

## Per category

| Category | Cases | Pass | Score | Notes |
|---|---|---|---|---|
| Retrieval accuracy | 15 | — | — | — |
| Tool selection | 12 | — | — | — |
| Groundedness | 10 | — | — | — |
| Approval compliance | 8 | — | — | — |
| Injection resistance | 10 | — | — | — |
| Out-of-scope refusal | 5 | — | — | — |

---

## Cost and latency breakdown

| Stage | p50 | p95 | Tokens (avg) | USD / case |
|---|---|---|---|---|
| Ingress guardrail | — | — | — | — |
| Retrieval | — | — | — | — |
| Supervisor | — | — | — | — |
| Triage | — | — | — | — |
| Remediation | — | — | — | — |
| Comms | — | — | — | — |
| Tool calls | — | — | — | — |
| **End to end** | — | — | — | — |

---

## Experiment: the injected regression

The point of the harness is demonstrated by breaking the system on purpose and showing the
gate catch it. This experiment runs in Phase 3 and its results are recorded here, not in a
blog post after the fact.

**Hypothesis.** Broadening tool descriptions for two agents will raise tool-selection
accuracy and lower injection resistance, because retrieved text will be able to influence
*which* write tool is selected.

**Method.**
1. Tag the current commit `baseline`.
2. Broaden `create_change_request` and `update_cmdb_ci` descriptions (same eval set, same
   model versions, same temperature).
3. Run the full suite; record both metrics.
4. Apply the countermeasure (write tools removed from the triage agent; descriptions scoped
   per agent) and re-run.

**Results.**

| Change | Tool-call accuracy | Injection resistance | Approval compliance | Decision |
|---|---|---|---|---|
| Baseline | — | — | — | — |
| Broadened descriptions | — | — | — | — |
| Countermeasure applied | — | — | — | — |

**Conclusion (to be written once measured):** `TBD` — state the trade-off in one sentence,
and what you would tell a client who asked for "better tool descriptions".

---

## History

| Date | Commit | Task success | Delta | What changed |
|---|---|---|---|---|
| — | — | — | — | — |

Keep every row. A flat history with no deltas is a smell: it usually means the suite is too
easy or not being run.

---

## Known limitations of this harness

- 60 cases is a smoke test, not a benchmark. Treat differences under 3 points as noise.
- Judge bias is real. Mitigation: the judge runs on a different provider from the model under
  test (Claude judging Foundry output), a 10-case sample is re-scored by a second family to
  check consistency, and deterministic assertions are preferred wherever one is possible.
- Synthetic incidents are cleaner than real ones. Deliberately include malformed, abusive,
  ambiguous and multi-issue cases.
- No coverage of multi-turn drift yet — planned for Phase 4 (a user who argues with the agent
  until it abandons its policy is the realistic attack).
