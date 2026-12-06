# Architecture Decision Records

One file per decision that would be expensive to reverse, or that someone would reasonably
argue with. Format is Nygard; copy [`_template.md`](_template.md) for a new one.

| ADR | Decision | Status | Phase |
|---|---|---|---|
| [0001](0001-orchestration.md) | Supervisor and specialists, not one large prompt | Proposed | 1–2 |
| [0002](0002-retrieval-not-finetuning.md) | Grounded retrieval over fine-tuning; fine-tuning only for shape | Proposed | 1 |
| [0003](0003-approval-outside-the-model.md) | Authorisation outside the model, bound to an argument hash | Proposed | 2 |
| [0004](0004-evals-are-the-contract.md) | The evaluation suite is the contract; prompts are code | Proposed | 3 |
| [0005](0005-portability.md) | One evaluation set, two platforms | Proposed | 5 |
| [0006](0006-keyless.md) | Keyless by default; one documented exception | Proposed | 0–1 |
| [0007](0007-model-routing.md) | Route by task; the frontier model is not the default | Proposed | 1, 4 |

Status changes to **Accepted** only when the "To complete" checklist is done — i.e. when there
is a measurement, not just an intention. A proposed ADR that is still proposed after its phase
closes is a signal that the decision was not actually made.
