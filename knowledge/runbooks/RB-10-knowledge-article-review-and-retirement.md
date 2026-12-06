---
title: Reviewing and retiring a knowledge article
description: "Process for the periodic review of operational runbooks: how to decide keep, update, or retire, and what to do when an article is still in use."
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-10-knowledge-article-review-and-retirement.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-10-08"
owner: Knowledge Management
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# Reviewing and retiring a knowledge article

Runbook RB-10. Owner: Knowledge Management.

## Purpose

Every runbook in this collection has a review cycle. This process decides, at each review, whether the article stays, is updated, or is retired, and records the decision so the next reviewer does not re-litigate it.

## Triggers for a review

- The review date has passed.
- The system the article describes has been replaced, upgraded, or decommissioned.
- The article has been attached to three or more incidents where the procedure did not work.
- A related article was retired, leaving a cross-reference that no longer resolves.

## The three outcomes

**Keep.** The procedure is still correct and the systems are unchanged. Update `last_updated` and, importantly, record that you actually verified the steps rather than assuming the date is enough. A runbook whose date is refreshed without a read is worse than one that shows its age honestly.

**Update.** Any step has changed. Edit in place, keep the change log at the bottom, and note what changed and why. If the change was driven by an incident, link the incident number.

**Retire.** The system is gone, or the procedure is superseded. Retire rather than delete: incidents and changes reference the article, and a deleted article turns those references into dead links with no explanation. Set the state to retired, add a pointer to the replacement, and keep it findable for the retention period.

## Deciding when usage is ambiguous

An article with steady views and no successful-use feedback is a trap: people find it and then do not follow it. Check whether it is being linked into chat channels as "this might help". If it is being consulted and abandoned, the article is not being used, it is being hoped at. Update it or retire it.

## Recording the decision

Every review writes one line to the change log: date, reviewer, outcome, and the reason in a clause. Six months later the reason is the only thing that stops the same debate happening again.

## What this does not fix

Staleness in the source systems. If the CMDB still lists a decommissioned host, this process cannot correct the runbook that calls it: raise the CMDB issue separately and link the two records, so the audit trail shows the runbook was right when it was written and the data was wrong.
