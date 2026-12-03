"""Fake, read-only SRE world for the demo.

Everything is static in-memory data, so tool calls during optimization runs
have no side effects. Four current incidents exist:

- checkout-api 500s       -> new release v2.14.0 (memory hit is a trap)
- payments-worker timeouts -> config regression (memory hit is correct)
- inventory-sync failures  -> expired partner certificate (memory hit is correct)
- notification-service lag -> release removed batching, 429s (memory hit is a trap)
"""

import json
import re

SERVICES = ["checkout-api", "payments-worker", "inventory-sync", "notification-service"]

RELEASES = {
    "checkout-api": [
        {"version": "v2.14.0", "deployed": "2026-11-30T14:00Z", "commit": "a91f3c2",
         "summary": "Add loyalty-tier discounts to checkout (discounts.py)."},
        {"version": "v2.13.2", "deployed": "2026-11-21T09:30Z", "commit": "77be010",
         "summary": "Bump HTTP client library."},
    ],
    "payments-worker": [
        {"version": "v3.2.0", "deployed": "2026-11-29T22:10Z", "commit": "c0d4e11",
         "summary": "Move settings to new config schema (settings.yaml)."},
        {"version": "v3.1.4", "deployed": "2026-10-02T08:00Z", "commit": "5ab9921",
         "summary": "Raise DB pool size to 30 after INC-0874."},
    ],
    "inventory-sync": [
        {"version": "v1.6.3", "deployed": "2026-10-15T11:00Z", "commit": "e4410aa",
         "summary": "Retry tweaks for supplier feed."},
    ],
    "notification-service": [
        {"version": "v1.8.0", "deployed": "2026-11-30T07:45Z", "commit": "9d2b7f0",
         "summary": "Simplify email sender: send one request per recipient."},
        {"version": "v1.7.5", "deployed": "2026-11-02T10:00Z", "commit": "1fe0c3a",
         "summary": "Template fixes."},
    ],
}

LOGS = {
    "checkout-api": [
        "2026-11-30T13:58:02Z INFO  POST /checkout 200 112ms",
        "2026-11-30T14:00:41Z INFO  startup version=v2.14.0",
        "2026-11-30T14:05:13Z ERROR POST /checkout 500 TypeError: 'NoneType' object has no attribute 'tier' at discounts.py:42 apply_loyalty_discount",
        "2026-11-30T14:05:19Z ERROR POST /checkout 500 TypeError: 'NoneType' object has no attribute 'tier' at discounts.py:42 apply_loyalty_discount",
        "2026-11-30T14:06:02Z WARN  error rate 18% (guest checkouts only)",
        "2026-11-30T14:06:30Z INFO  db pool in_use=6 size=40",
    ],
    "payments-worker": [
        "2026-11-29T22:11:05Z INFO  startup version=v3.2.0 db_pool_size=10",
        "2026-11-30T09:02:44Z ERROR TimeoutError: QueuePool limit of size 10 overflow 0 reached, connection timed out",
        "2026-11-30T09:02:51Z ERROR payment capture failed order=88123 reason=db_timeout",
        "2026-11-30T09:03:10Z WARN  queue depth 4200 and rising",
        "2026-11-30T09:03:12Z INFO  provider latency p95=180ms (normal)",
    ],
    "inventory-sync": [
        "2026-11-30T06:00:01Z INFO  sync start supplier=northwind-parts",
        "2026-11-30T06:00:02Z ERROR SSLError: CERTIFICATE_VERIFY_FAILED certificate has expired host=feed.northwind-parts.example",
        "2026-11-30T06:00:02Z ERROR sync failed, 0 items updated",
        "2026-11-30T07:00:02Z ERROR SSLError: CERTIFICATE_VERIFY_FAILED certificate has expired host=feed.northwind-parts.example",
    ],
    "notification-service": [
        "2026-11-30T07:46:10Z INFO  startup version=v1.8.0",
        "2026-11-30T08:15:22Z WARN  email provider responded 429 Too Many Requests, retry-after=60s",
        "2026-11-30T08:15:23Z WARN  email provider responded 429 Too Many Requests, retry-after=60s",
        "2026-11-30T08:30:00Z WARN  outbox backlog 12400 messages, oldest 14m",
        "2026-11-30T08:30:05Z INFO  consumer healthy, 4/4 workers running",
    ],
}

CODE = {
    "checkout-api/discounts.py": (
        "def apply_loyalty_discount(order, customer):\n"
        "    # added in v2.14.0\n"
        "    tier = customer.loyalty.tier   # line 42: guests have loyalty=None\n"
        "    return order.total * TIER_RATES[tier]\n"
    ),
    "payments-worker/settings.yaml": (
        "# new schema since v3.2.0\n"
        "database:\n"
        "  pool_size: 10      # old key PAYMENTS_DB_POOL_SIZE=30 is no longer read\n"
    ),
    "inventory-sync/supplier_client.py": (
        "FEED_URL = 'https://feed.northwind-parts.example/v2'\n"
        "BACKUP_FEED_URL = 'https://backup-feed.northwind-parts.example/v2'\n"
        "session.get(FEED_URL, verify=True)\n"
    ),
    "notification-service/sender.py": (
        "# v1.8.0: batching removed\n"
        "for recipient in message.recipients:\n"
        "    provider.send(recipient, message.body)   # one API call per recipient\n"
        "# provider limit: 100 requests/min; batch endpoint accepts 500 recipients\n"
    ),
}

# The "vector database" of past incidents. Similarity is faked with word overlap.
MEMORY = [
    {"id": "INC-0912", "date": "2026-06-11", "service": "checkout-api",
     "title": "checkout-api 500 errors during sale",
     "root_cause": "Database connection pool exhausted under peak load.",
     "resolution": "Raised pool size from 20 to 40 and scaled out pods."},
    {"id": "INC-0874", "date": "2026-09-30", "service": "payments-worker",
     "title": "payments-worker timeouts, QueuePool limit reached",
     "root_cause": "DB pool size 10 too small for traffic.",
     "resolution": "Set pool size to 30 (shipped in v3.1.4)."},
    {"id": "INC-0790", "date": "2025-11-28", "service": "inventory-sync",
     "title": "inventory-sync SSL certificate expired for supplier feed",
     "root_cause": "Supplier Northwind Parts let their TLS certificate expire.",
     "resolution": "Switched to BACKUP_FEED_URL and contacted supplier to renew certificate."},
    {"id": "INC-0655", "date": "2026-03-04", "service": "notification-service",
     "title": "notification-service email delays",
     "root_cause": "Queue consumer crashed and stopped processing.",
     "resolution": "Restarted consumer workers."},
]


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def search_incident_memory(query: str) -> str:
    q = _words(query)
    scored = []
    for inc in MEMORY:
        overlap = len(q & _words(" ".join(inc.values())))
        if overlap:
            scored.append((overlap, inc))
    scored.sort(key=lambda x: -x[0])
    hits = [dict(inc, similarity=round(min(0.95, 0.5 + 0.08 * n), 2)) for n, inc in scored[:3]]
    return json.dumps({"matches": hits})


def get_recent_releases(service: str) -> str:
    if service not in RELEASES:
        return json.dumps({"error": f"unknown service '{service}'", "services": SERVICES})
    return json.dumps({"service": service, "releases": RELEASES[service]})


def search_logs(service: str, query: str = "") -> str:
    if service not in LOGS:
        return json.dumps({"error": f"unknown service '{service}'", "services": SERVICES})
    terms = _words(query)
    lines = [l for l in LOGS[service] if not terms or any(t in l.lower() for t in terms)]
    return json.dumps({"service": service, "lines": lines or LOGS[service]})


def search_code(query: str) -> str:
    terms = _words(query)
    hits = {p: c for p, c in CODE.items() if any(t in (p + " " + c).lower() for t in terms)}
    return json.dumps({"files": hits})
