---
title: Backup job failure escalation
description: "Runbook for a failed nightly backup: how to tell a real failure from a noisy one, the retry window, and when a failed backup becomes a P1."
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-08-backup-job-failure-escalation.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-11-02"
owner: Core Infrastructure
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# Backup job failure escalation

Runbook RB-08. Owner: Core Infrastructure.

## Purpose

The backup platform reports a failed job every night somewhere, and most failures are noise. This runbook separates the noise from the failures that mean the organisation has no restore point, which is a different kind of problem entirely.

## Classify the failure

- **Policy or scheduling failure.** The job never started: wrong client, expired credentials, agent not installed. No data was lost and no restore point was missed. P4.
- **Transfer failure.** The job started and stopped part-way. The previous night's restore point still exists. P3, retry tonight.
- **Verification failure.** The job completed but the checksum or catalogue verification failed. Treat as a missing restore point: an unverified backup is not a backup. P2.
- **Repeated failure across a policy.** Three consecutive nights, or every client in a policy. P1 if the data is in scope for a regulatory retention requirement, P2 otherwise.

## Retry window

Retry once automatically. A second manual retry is allowed within the same night if the window is open. Do not chase a third retry: repeat failures are a cause to diagnose, not a job to nudge, and a job that keeps failing inside the window can starve the next night's job.

## The question that decides severity

Ask: if the primary system was lost right now, how far back would we have to restore from? Under twenty-four hours is acceptable for most services, unacceptable for financial or clinical systems. If the answer is "we have no verified restore point", that is an incident with a named owner, and it goes to the risk register the same day.

## Verification after a fix

Never close on "the job is green". Run a restore test of a single file from the completed job and record the time it took. The restore path is the part that fails silently: catalogue entries can point at data that is not there.

## Escalation

Backup failures that touch the retention obligation go to the compliance owner, in writing, with the date of the last verified restore. Backups are a governance control before they are an IT service, and the failure that matters is the one nobody wrote down.
