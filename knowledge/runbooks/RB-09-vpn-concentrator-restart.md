---
title: Restarting the VPN concentrator
description: Restart procedure for the primary VPN concentrator during a remote access outage.
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-09-vpn-concentrator-restart.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2024-03-11"
owner: Network Operations
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# Restarting the VPN concentrator

Runbook RB-09. Owner: Network Operations. Applies to `vpn-con-01` and `vpn-con-02` in the Brisbane data centre.

## Purpose

Remote users cannot connect, or connections drop every few minutes. In most cases the concentrator has exhausted its session table and a restart clears it.

## When to use this runbook

- The concentrator management page reports session utilisation above 95%.
- Users report repeated disconnects across multiple sites, not one site.
- The authentication service is healthy. If logins fail outright, check the identity provider first: a concentrator restart does not fix an identity outage and costs ten minutes of the outage window.

## Procedure

1. Announce the restart in the network operations channel and set the monitoring maintenance window.
2. Confirm `vpn-con-02` is carrying traffic as the standby. Restart the standby first, verify it accepts new sessions, then restart the active node. Never restart both.
3. Sign in to `vpn-con-01` over the out-of-band console, not the management interface: the management interface is the first thing to hang when the session table is full.
4. Issue `reload` and wait for the console to return. Nine minutes is normal for this model.
5. Verify new sessions on both nodes and confirm the standby has returned to passive.

## Verification

- New connections succeed from a test workstation on an external network.
- Session count on the active node is below 60% and falling.
- The monitoring alert clears without manual intervention.

## Known issue

Firmware 9.1.4 has a session leak that fills the table in about eleven days of normal load. The workaround is a scheduled restart every seven days, which is why the restart is on the weekend maintenance calendar. Firmware 9.1.6 was expected to fix it.

## Follow-up

If the concentrator fails to come back within fifteen minutes, fail over permanently to the standby and raise a P1 with the vendor. Do not re-attempt the reload more than twice.
