---
title: CMDB record quality gate before a production change
description: Checklist the change owner completes before a production change can attach affected CIs, so the CMDB is not quietly corrupted by well-intentioned change records.
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-06-cmdb-record-quality-gate.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-09-30"
owner: Configuration Management
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# CMDB record quality gate before a production change

Runbook RB-06. Owner: Configuration Management.

## Purpose

A change record that points at the wrong CI is worse than one that points at nothing: it fabricates an audit trail. This gate is completed by the change owner before the record is submitted for approval.

## When to use it

Every normal change, and every emergency change retroactively within one business day. Standard changes are excluded because their CIs are fixed by the template.

## The five checks

1. **The CI exists and is the right class.** A production application is an application service, not the virtual machine it runs on. Attaching the VM to a service change is a common and misleading habit: the change then appears to affect infrastructure when it affects a service.
2. **The CI is not stale.** If the record has not been updated in the last ninety days, or discovery has not touched it, check with the platform owner before relying on it. Attachment to a stale record is how a decommissioned server ends up in a change plan.
3. **The relationships are real.** If the change plan depends on an upstream or downstream relationship, confirm it exists in the CMDB rather than in the change author's memory. Missing relationships are the single largest source of failed impact analysis.
4. **No duplicate record is being used.** Search by name, IP and serial before attaching. Two records for one server means impact analysis will only ever find half the affected estate.
5. **The service is the service the business sees.** Attach the business service the customer recognises, not the internal component name. This is what makes the change calendar readable to a service owner.

## What to do when a check fails

- Missing or stale CI: raise a data quality task against the CMDB team and attach the change to the parent service in the meantime. Do not invent a CI.
- Missing relationship: source it from the service map or the platform owner's documentation, and request the relationship be added before the change is approved.
- Duplicate records: raise a de-duplication task and reference both sys_ids in the change work notes.

## Why this is a gate and not advice

The change record is the evidence that a change was assessed for impact. If the assessment was made against the wrong CI, the approval is meaningless and the audit trail is false. A change manager may refuse a change that fails these checks; the fix takes minutes and the alternative is a review finding.

## Provenance

Owner: Configuration Management. Reviewed with the change management office each quarter, because the failure modes move as templates change.
