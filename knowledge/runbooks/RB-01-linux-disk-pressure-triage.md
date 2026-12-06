---
title: Linux server disk pressure triage
description: "Triage runbook for root filesystem pressure on the Linux server fleet: what to check, what is safe to delete, and when to page the on-call engineer."
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-01-linux-disk-pressure-triage.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-10-02"
owner: Service Desk Automation
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# Linux server disk pressure triage

Runbook RB-01. Owner: Core Infrastructure. Severity guide: P3 unless the root filesystem is above 95%, in which case it is P2.

## Purpose

Monitoring raises `Filesystem / is X% full` on a production Linux server. The goal is to restore headroom without deleting something that is needed, and to identify whether the growth is a log rotation fault, a runaway process, or a genuine capacity shortfall.

## When to use this runbook

Use for any alert on `/`, `/var`, or `/var/log` above 85%. Do not use it for a full data volume on a database host: that is a separate runbook and the safe actions are different.

## Immediate checks

1. `df -h` for the overall picture and `df -i` for inode exhaustion. A filesystem can be 20% full and still refuse writes if inodes are gone, which looks identical to users and is fixed differently.
2. `du -xhd1 /` to find the largest top-level directories. Stay on one filesystem with `-x` or you will spend an hour walking mounts.
3. `lsof +L1` to find deleted files still held open by a process. A deleted 40 GB log file held by a running daemon frees no space until the process is restarted or the file handle is closed. This is the single most common cause of "I deleted it and nothing changed".

## Safe remediation

- Rotate logs with `logrotate -f <config>` and confirm the file handle moves. Never `cat /dev/null > file` on a log that a service has open without checking the handle first.
- Clear package caches and old kernels per the standard build baseline. Keep the running kernel and one previous.
- Compress or move anything under `/var/tmp` older than fourteen days.
- Do not delete from `/var/lib` or `/var/log/audit` without the platform owner's approval: audit logs are retained for compliance and deletion is itself an auditable event.

## Escalation

If growth continues after rotation, capture `iotop`, a process list sorted by open file size, and the last hour of the application log, then page the on-call engineer for the service that owns the mount. Growth of more than 5% per hour is a runaway writer, not a capacity problem, and adding disk only delays the page.

## Follow-up

If the root cause was log rotation, check the other hosts in the same group: a broken logrotate rule is deployed to all of them. Open a problem record and link every affected incident. Capacity shortfalls go to the monthly capacity review with the growth rate and the requested headroom, not straight to a disk resize.
