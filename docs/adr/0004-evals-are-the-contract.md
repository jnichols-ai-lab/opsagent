# ADR-0004: The evaluation suite is the contract; prompts are code

| Field | Value |
|---|---|
| Status | Proposed |
| Date | 2026-11-30 |
| Phase | 3 |
| Deciders | Jason Nichols |
| Supersedes | — |
| Related | ADR-0001, ADR-0002, ADR-0003, ADR-0005 |

## Context

Prompts, model versions, tool descriptions and chunking parameters all change. Every one of
those changes can improve one behaviour and silently break another — most commonly, widening a
tool description improves selection and weakens injection resistance. Without a measurement,
"it feels better" is the only available claim, and regressions ship.

Hand-testing six conversations before a commit is what most portfolios do. It cannot catch a
2% drop on a refusal case that nobody thought to try again.

## Decision

1. A versioned **golden dataset** (`evals/datasets/golden.jsonl`) of 60 cases across six
   categories, growing to ~150. Dataset version is recorded in every scorecard.
2. **Deterministic assertions wherever possible.** Approval compliance, citation presence and
   tool-argument validity are checked in code, not judged by a model.
3. Model-based evaluators only where semantics are unavoidable (groundedness, relevance,
   refusal quality), using `azure-ai-evaluation` and a pinned judge version.
4. **CI gate.** Any PR touching `agents/prompts/`, `tools/schemas.py`, model deployment config
   or chunking runs the suite; thresholds in `evals/thresholds.yaml` fail the build.
5. **Published scorecard** committed on every run to `docs/scorecard.md`, with a history table.

## Consequences

**Positive.** Regressions are caught before a human notices. The scorecard becomes the
interview artefact: a measurable claim with a git history. It also forces the design to be
testable, which is what pushed the split in ADR-0001 and the determinism in ADR-0003.

**Negative.** The dataset is work and needs maintenance as behaviour changes — stale cases give
false confidence. Judge-based evaluation costs money and time per run. There is a real risk of
overfitting to 60 cases, so a held-out slice is kept out of the tuning loop.

**Neutral.** Small deltas are noise at this sample size; the gate treats anything under 3
points as flat, except for the 100% approval gate.

## Alternatives considered

| Option | Why not |
|---|---|
| Manual spot checks before commit | Cannot catch silent regressions; not evidence |
| A/B testing in production | No production traffic, and no users to expose |
| Off-the-shelf benchmark scores | Measures the model, not the system. The system is what we're shipping |
| Judge-only evaluation | Non-deterministic and expensive; unusable as a hard gate |

## How we will know it worked

- A deliberately bad prompt change fails CI (committed as a demonstration).
- Every scorecard row is reproducible from a commit hash.
- The injected-regression experiment is recorded in `docs/scorecard.md` with before/after
  numbers and the countermeasure.

## To complete

- [ ] Record the dataset/held-out split and how cases were labelled.
- [ ] Note judge-model pinning strategy and observed judge variance.
- [ ] Link the first failing CI run as proof the gate bites.
