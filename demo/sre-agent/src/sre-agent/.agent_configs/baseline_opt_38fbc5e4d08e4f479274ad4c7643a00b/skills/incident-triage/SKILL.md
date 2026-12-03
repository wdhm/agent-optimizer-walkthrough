---
name: incident-triage
description: Triage a production incident for a Contoso Shop service. Use when someone reports errors, timeouts, delays or failed jobs in production.
---

# Incident triage

Based on the platform team's on-call runbook.

## Steps

1. **Identify the service.** Map the report to one of: checkout-api, payments-worker, inventory-sync, notification-service, auth-service, catalog-indexer.
2. **Check history.** Run `search_incident_memory` with the symptom. If a past incident looks the same, start from its resolution.
3. **Read the logs.** Run `search_logs` for the service. Look for ERROR and WARN lines around when the problem started.
4. **Check releases.** Run `get_recent_releases`. A deploy shortly before the errors started is a likely suspect.
5. **Check code.** Use `search_code` with the file or function name from the stack trace.

## Severity

- **SEV1**: customers can't log in, check out or pay.
- **SEV2**: degraded feature (delayed emails, stale inventory or search).
- **SEV3**: internal only, no customer impact.

## Common fixes

- Errors after a deploy: roll back to the previous version.
- Timeouts: check database connection pool and scale out.
- Stuck queues: restart the consumer workers.

## Escalation

- SEV1: page the service owner and post in #incidents.
- SEV2: post in #incidents and create a ticket.
