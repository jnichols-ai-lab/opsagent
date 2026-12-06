---
title: Raising an exception to a change freeze
description: Procedure for requesting and approving a change during the peak trading freeze, including what evidence the CAB needs and what is never approved.
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-04-change-freeze-peak-trading.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-09-22"
owner: Service Desk Automation
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# Raising an exception to a change freeze

Runbook RB-04. Owner: Change Management Office.

## Purpose

The peak trading freeze runs from 20 November to 5 January. Changes to production are blocked during that window unless an exception is approved. This runbook tells the requester what an exception needs and tells the approver what to check.

## What the freeze blocks

- Anything that changes a production service, including configuration changes that are normally pre-approved.
- Anything that changes a shared dependency: identity, network, storage, or the CMDB itself.
- Anything whose rollback has not been tested in the last ninety days.

The freeze does **not** block emergency changes to restore service, pre-approved security patches for a critical vulnerability, or capacity increases on a resource that is at its limit.

## What an exception needs

1. The business reason, in one sentence, with the revenue or compliance impact if the change is refused.
2. A tested rollback, with the time to execute it. "Restore from backup" is not a rollback unless a restore has been tested this quarter.
3. The blast radius: which services, which customers, which integration partners.
4. A support plan for the freeze window: who is awake, at what time, and how they are contacted.
5. A monitoring plan: which alert tells you the change went wrong, and how quickly.

## Approval path

The change manager approves exceptions for changes that affect a single service. Anything affecting payment, identity, or the customer-facing portal also needs the duty manager in the approval chain. Two approvals are required; a single approver cannot self-approve an exception they raised, and the system blocks it at submission.

## What is never approved

- A change with no rollback.
- A change scheduled between 18:00 and 06:00 on a peak trading day, unless it is an emergency.
- A change that mixes a functional change with an upgrade. Split it.
- A "quick fix" that has not been through a test environment, however small it looks.

## After the change

Record the outcome in the change record within twenty-four hours, including whether the rollback was needed. An exception that succeeded without incident still feeds the next freeze review: the pattern of what people needed during the freeze is how the policy gets better next year.
