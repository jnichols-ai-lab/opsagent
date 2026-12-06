---
title: Firmware rollback procedure for the print fleet (bundle SN-4471-B)
description: Procedure to roll the floor 3 multifunction fleet back from firmware bundle SN-4471-B to SN-4471-A after warm-up jams and dropped scan-to-email profiles.
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-03-firmware-rollback-print-fleet.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-11-06"
owner: End User Compute
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# Firmware rollback procedure for the print fleet (bundle SN-4471-B)

Runbook RB-03. Owner: End User Compute. Vendor: Ardent Office Systems.

## Purpose

Firmware bundle **SN-4471-B** was pushed to the floor 3 multifunction fleet on 24 October 2026 to close a TLS 1.0 weakness in the embedded web server. It introduced two regressions: a jam during warm-up on devices with an attached finisher, and loss of scan-to-email profiles after the first power cycle. This runbook returns the fleet to bundle **SN-4471-A** without losing device configuration, then schedules the vendor's fixed build.

## When to use this runbook

- The device reports `Jam at Registration` within the first three minutes of power-on, before any job is sent.
- Scan-to-email profiles disappear after a reboot, and re-adding them fails with `Remote certificate rejected`.
- The device firmware page reports `SN-4471-B` and a build date on or after 2026-10-24.

Do **not** use this runbook for mid-job jams. Those are covered by RB-02 and are almost always a paper stock or media-type problem, not firmware.

## Pre-checks

1. Confirm the installed bundle on the device web page under **Device Information > Firmware**. Note the build date.
2. Export the device configuration to a file and store it on the fleet share. A rollback preserves most settings but not address book entries added after the upgrade.
3. Check that no print jobs are held on the queue `F3-MFP`. Set the queue to paused.
4. Confirm a change record exists. Firmware changes on production devices require an approved normal change; the rollback is reversible but is still a change.

## Procedure

1. Download bundle **SN-4471-A** from the vendor portal. Verify the SHA-256 checksum against the value published on the vendor download page. A corrupt bundle is the most common cause of a bricked device.
2. Sign in to the device web interface as the service account. Do not use a personal administrator account: the audit trail must attribute the action to the fleet service account.
3. Navigate to **Firmware Upgrade > Manual**, choose the downgrade option, and upload **SN-4471-A**. The downgrade option is hidden unless the service login policy has been enabled.
4. Wait for the device to reboot twice. The first reboot applies the image; the second restores the configuration. Allow fifteen minutes.
5. Restore the configuration file exported in the pre-checks, then re-add any address book entries created since the export.
6. Repeat for each device. Roll back the whole queue, not one device: a mixed-firmware queue produces intermittent job failures that are harder to diagnose than the original fault.

## Verification

- The firmware page reports **SN-4471-A** or earlier.
- A ten-page single-sided job prints without a warm-up jam.
- Scan-to-email sends to a test mailbox and the profile survives a reboot.
- The TLS 1.0 finding is re-opened as an accepted risk, with an expiry date, because the rollback re-introduces it. This is the trade: a security finding becomes an accepted, time-boxed risk in exchange for a working fleet. Record it in the risk register the same day.

## Escalation and rollback of the rollback

If a device fails to come back after the downgrade, it is a vendor case, not a local fix. Raise a P2 with Ardent Office Systems and quote the checksum of the bundle used. Do not attempt a second flash: repeated failed flashes on this model have a low but non-zero chance of corrupting the boot loader, which turns a firmware rollback into a hardware replacement.

## Change log

- 2026-11-06 — created after the SN-4471-B deployment. Vendor fixed build expected in bundle SN-4471-C, which must be tested on the spare device before any fleet-wide push.
