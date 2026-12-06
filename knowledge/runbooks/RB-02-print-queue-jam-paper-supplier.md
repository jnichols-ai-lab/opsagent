---
title: Print queue jam after a paper supplier change
description: Triage and remediation runbook for repeated print-queue jams on the floor 3 multifunction devices following the October paper stock change from 80gsm Recycled to 90gsm Premium.
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-02-print-queue-jam-paper-supplier.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-10-14"
owner: End User Compute
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# Print queue jam after a paper supplier change

Runbook RB-02. Owner: End User Compute. Applies to the floor 3 multifunction fleet (four devices, queue name `F3-MFP`).

## Purpose

Users report that printing stops, jobs sit in the queue, and the device panel shows a jam that is cleared by the user but returns within twenty pages. The signature of this fault is that jams affect every device on the queue within a day of each other, not one device in isolation.

## When to use this runbook

Use when two or more of the following are true:

- Jams repeat on the same device after the user has cleared the paper path.
- The device logs `Jam at Registration` or `Jam in Tray 2`, not `Jam at Fuser`.
- The building's paper stock changed in the last thirty days.
- Print quality is otherwise normal, with no smearing or toner scatter.

If the jam is in the fuser, or is accompanied by a burning smell, stop and escalate to the hardware vendor. Do not clear a fuser jam yourself.

## Diagnosis

1. Confirm the paper stock. Check the tray label and the delivery docket date. The October change moved the site from 80gsm recycled stock to 90gsm premium stock.
2. Ask whether the affected users are printing duplex or single-sided. Duplex jams with heavier stock are the expected failure mode: the sheet curls on the second pass and catches at the registration roller.
3. Check the device jam counters in the fleet console. A single device with a high count is a hardware fault. All four devices with a moderate count is a consumable or stock fault.
4. Rule out humidity. Paper stored against an external wall absorbs moisture overnight and feeds badly for the first hour of the day only.

## Resolution

1. Set the tray to the correct media type for 90gsm stock. The default of `Plain/Recycled` sets the fuser temperature too low, so toner does not bond and the second pass curls.
2. If the customer will not change stock, reduce duplex load for that tray: set `Duplex: Off` for Tray 2 and tell users to print single-sided until the stock is exhausted.
3. Apply the media-type fix to all four devices. Fixing one device moves the queue to the next one within a day.
4. Clear and re-release held jobs. Do not delete them: users have already been told the job was received.

## Verification

Print a twenty-page duplex test job from Tray 2 on each device. No jam in twenty pages is the pass condition. Record the jam counter before and after in the ticket.

## Escalation

If the media-type change does not resolve the jams, raise a problem record against the print fleet supplier contract and attach the jam counters for all four devices. If a device has had more than three jams in a week after the fix, log a hardware call.

## Notes for the next responder

This runbook was rewritten after the October stock change because the original version told responders to replace the pickup roller, which replaced a part that was not at fault. Hardware replacement is now the last step, not the first. See RB-03 for firmware-level faults on the same fleet, which present as a jam during warm-up rather than mid-job.
