---
title: TLS certificate expiry triage and renewal
description: "Triage runbook for expiring or expired TLS certificates: blast radius assessment, emergency renewal, and what to do when the owner cannot be found."
locale: en-AU
canonical_url: https://github.com/jnichols-ai-lab/opsagent/blob/main/knowledge/runbooks/RB-07-certificate-expiry-triage.md
release: synthetic
source: synthetic
product: IT Operations
classification: runbooks
topic_type: runbook
last_updated: "2026-10-27"
owner: Identity and Access
review_cycle: 180 days
breadcrumb: [Runbooks, IT Operations, Operations Handbook]
---

# TLS certificate expiry triage and renewal

Runbook RB-07. Owner: Identity and Access.

## Purpose

A certificate expiry alert fires between thirty days and one hour before expiry. The work is to find every service behind the certificate, renew it once, and stop the next alert being an outage.

## Triage in order

1. **Identify the certificate, not the hostname.** Match on serial and thumbprint. The same hostname can present different certificates behind a load balancer, and renewing the wrong one is a waste of the outage window.
2. **Find every consumer.** Check the load balancer, the ingress controller, the API gateway, and any service-to-service callers that pin the certificate. A pinning client breaks on renewal even though the certificate is valid, which is the failure nobody plans for.
3. **Establish blast radius.** External customer-facing endpoints are P1 candidates from the day of expiry. Internal service-to-service certificates are P2 unless they terminate authentication.
4. **Check the automation path.** If the certificate is issued by the internal CA, renewal is a request through the automated flow and takes minutes. If it is a third-party certificate, lead time is measured in days and the renewal starts immediately, whatever the alert says.

## Renewal

Use the automated renewal flow. Manual issuance is the exception and requires the platform owner's approval, because manual certificates are the ones that get forgotten: there is no renewal record and no owner on the request.

After renewal, verify with an external check that the presented certificate serial matches the issued one. Copying the new certificate to the server is not the same as the service presenting it, and services that read the file only at start-up need a reload.

## When the owner is unknown

The certificate inventory carries an owner field. If it is blank or the named person has left, the certificate is orphaned: assign it to the platform team that owns the endpoint, renew it, and log a data quality task. An orphaned certificate is a finding in its own right, not just a blocker.

## Emergency path

If the certificate has already expired, this is an incident, not a task. Restore service with a renewed certificate first, then complete the change record retrospectively within one business day. Do not spend the outage window tidying the inventory.

## Follow-up

For every expiry, ask why the alert was the first warning. Certificates with less than sixty days of automated renewal cover are the ones that become outages, and the fix is a policy on maximum lifetime rather than a better reminder.
