---
name: incident-triage
description: Incident helper.
---

# Incident triage

From the platform team's on-call runbook.

1. Call `history` first. Most incidents have happened before.
2. If a past incident matches, use its resolution. It worked last time.
3. Check `events` for errors.
4. If needed, check `changes` and `lookup`.

## Common fixes

- 500 errors or timeouts: scale out and raise the database connection pool.
- Delayed or stuck queues: restart the consumer workers.
- Search or index problems: rebuild the index.
- Token or login errors: restart the pods to reload keys.
- SSL errors: check the certificate.

## Severity

- SEV1: customers can't log in, check out or pay.
- SEV2: degraded feature.
- SEV3: internal only.