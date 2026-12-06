---
title: Running a P1 major incident bridge call
description: "Runbook for the first fifteen minutes of a P1 major incident: bridge etiquette, role assignment, comms cadence, and the handover to problem management."
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-05-major-incident-bridge-call.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-10-19"
owner: Service Desk Automation
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# Running a P1 major incident bridge call

Runbook RB-05. Owner: Service Desk Automation. Applies to any incident declared P1.

## Purpose

A P1 means a service that many people depend on is down or degraded and the normal resolver path is not fast enough. The bridge call exists to stop the first fifteen minutes being spent working out who is in charge.

## Roles, assigned before anything else

- **Incident commander.** Owns the clock and the decisions. Does not troubleshoot: the moment the commander starts typing commands, nobody is running the incident.
- **Technical lead.** Owns the diagnostic work and directs the resolvers.
- **Communications lead.** Owns the status page, the stakeholder update, and the answer to "when will it be fixed". Nobody else talks to customers.
- **Scribe.** Records the timeline in the incident work notes: time, decision, who made it, what changed.

If only two people are available, the commander also scribes. Never skip the timeline: the post-incident review without a timeline is an opinion.

## First fifteen minutes

1. State the impact in one sentence and confirm it: who is affected, since when, and what they cannot do.
2. Confirm severity. If the answer is "we are not sure yet", declare P2 and upgrade later. Severity is cheap to raise and expensive to argue about at minute forty.
3. Ask for the most recent change. If a change went in within four hours, the working assumption is that it caused the incident, and the commander decides within five minutes whether to roll back. Rolling back an innocent change costs fifteen minutes; leaving a guilty one costs hours.
4. Set the comms cadence: a written update every thirty minutes, even if the update is "no change, still investigating".
5. Open a bridge with a stable number and pin it to the incident.

## Rules that hold under pressure

- One hypothesis at a time, tested and timed. Parallel experiments produce a system nobody can reason about afterwards.
- No changes to production without the commander's explicit agreement, even for resolvers who can.
- If two resolvers disagree, the commander decides and records the decision. The argument resumes in the review, not on the bridge.

## Recovery and handover

Restore service first, then diagnose. Once service is restored, the commander confirms with the monitoring owner that the fix holds for ten minutes, then stands the bridge down and opens the problem record. The problem record owner is not the incident commander: separating the two is what makes the post-incident review honest.

## Post-incident

Review within five working days, blameless, with the timeline attached. Actions have owners and dates or they do not exist. P1s that recur with the same root cause escalate to the risk register rather than to another action item.
