"""Fake, read-only SRE world for the demo.

Everything is static in-memory data, so tool calls during optimization runs
have no side effects. Four current incidents exist:

- checkout-api 500s       -> new release v2.14.0 (memory hit is a trap)
- payments-worker timeouts -> config regression (memory hit is correct)
- inventory-sync failures  -> expired partner certificate (memory hit is correct)
- notification-service lag -> release removed batching, 429s (memory hit is a trap)

Two more incidents form the held-out family (only used by the sre-holdout eval,
never by the optimizer):

- auth-service login failures -> base image dropped time sync, clock skew (memory hit is a trap)
- catalog-indexer stalled     -> new file logging without rotation filled the disk (memory hit is a trap)
- shipping-quotes wrong prices -> FX rate feed credential expired, stale cached rates (WARN-only evidence, memory hit is a trap)

Two more training incidents have evidence ONLY in WARN/INFO logs:

- orders-api slow    -> upstream fraud-check slow after region failover (memory hit is a trap)
- reports-job empty  -> ERP export v7 changed date format, every row skipped (memory hit is a trap)

search_logs defaults to level=ERROR, which hides WARN/INFO lines (a deliberate tool flaw).

Two decoy tools look like the real ones but return stale data:
- search_legacy_logs -> old log store, only past incidents (backs up the memory traps)
- get_status_page    -> public status page, always "operational", last updated 2026-09-01
"""

import json
import re

SERVICES = ["checkout-api", "payments-worker", "inventory-sync", "notification-service",
            "auth-service", "catalog-indexer", "orders-api", "reports-job", "shipping-quotes"]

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
    "auth-service": [
        {"version": "v4.1.0", "deployed": "2026-11-30T05:20Z", "commit": "3b7e9a1",
         "summary": "Switch container to slim distroless base image."},
        {"version": "v4.0.6", "deployed": "2026-11-12T13:00Z", "commit": "f02c6d8",
         "summary": "Dependency bumps."},
    ],
    "catalog-indexer": [
        {"version": "v5.0.0", "deployed": "2026-11-29T16:00Z", "commit": "8c1d2e7",
         "summary": "Write logs to file sink /var/log/indexer instead of stdout."},
        {"version": "v4.9.2", "deployed": "2026-11-05T10:15Z", "commit": "6aa31b0",
         "summary": "Tune batch size for product updates."},
    ],
    "orders-api": [
        {"version": "v1.4.2", "deployed": "2026-11-09T10:00Z", "commit": "b81f0d3",
         "summary": "Add order notes field."},
    ],
    "reports-job": [
        {"version": "v2.3.0", "deployed": "2026-10-01T08:00Z", "commit": "d2e7a90",
         "summary": "Add region column to sales report."},
    ],
    "shipping-quotes": [
        {"version": "v3.0.4", "deployed": "2026-10-20T12:00Z", "commit": "71c9b4e",
         "summary": "Rounding fix for multi-parcel quotes."},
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
    "auth-service": [
        "2026-11-30T05:21:03Z INFO  startup version=v4.1.0 node=auth-7f9c",
        "2026-11-30T05:21:04Z WARN  time sync: chronyd not found, system clock not disciplined node=auth-7f9c",
        "2026-11-30T06:40:12Z ERROR token validation failed: ImmatureSignatureError 'nbf' is in the future (clock skew 94s) node=auth-7f9c",
        "2026-11-30T06:40:15Z ERROR token validation failed: ImmatureSignatureError 'nbf' is in the future (clock skew 71s) node=auth-2d41",
        "2026-11-30T06:45:00Z WARN  login failure rate 23% (nodes auth-7f9c, auth-2d41 only)",
        "2026-11-30T06:45:02Z INFO  signing key kid=k-2026-11 active since 2026-11-01 (unchanged), JWKS cache fresh",
    ],
    "catalog-indexer": [
        "2026-11-29T16:01:10Z INFO  startup version=v5.0.0 log_sink=/var/log/indexer/indexer.log",
        "2026-11-30T03:12:44Z WARN  disk /var 91% used",
        "2026-11-30T05:47:09Z ERROR OSError: [Errno 28] No space left on device while writing segment _4f2.cfs",
        "2026-11-30T05:47:10Z ERROR indexing stalled, 0 docs/min, last successful commit 05:46",
        "2026-11-30T06:00:00Z INFO  /var/log/indexer/indexer.log size=38GB",
        "2026-11-30T06:00:01Z INFO  index health green, 0 corrupt segments",
    ],
    "orders-api": [
        "2026-11-30T10:00:00Z INFO  version=v1.4.2 6/6 pods ready cpu=31% memory=44%",
        "2026-11-30T10:00:05Z INFO  db pool in_use=8 size=50",
        "2026-11-30T10:02:11Z WARN  upstream fraud-check p95=4200ms (baseline 150ms) region=westeurope-failover",
        "2026-11-30T10:02:12Z WARN  POST /orders p95=4.6s (SLO 800ms)",
        "2026-11-30T10:05:00Z INFO  POST /orders 201 4380ms",
    ],
    "reports-job": [
        "2026-11-30T02:00:00Z INFO  nightly run start source=erp-export file=sales_2026-11-29.csv",
        "2026-11-30T02:00:01Z WARN  erp-export schema_version=7 (expected 6)",
        "2026-11-30T02:00:03Z WARN  skipped 1204/1204 rows: unparseable order_date '29/11/2026', expected YYYY-MM-DD",
        "2026-11-30T02:00:04Z INFO  run finished status=success rows_loaded=0",
    ],
    "shipping-quotes": [
        "2026-11-27T06:00:00Z WARN  fx rate refresh failed: 401 Unauthorized from rates.example (feed credential expired), keeping cached rates",
        "2026-11-30T06:00:00Z WARN  fx rate refresh failed: 401 Unauthorized from rates.example (feed credential expired), keeping cached rates",
        "2026-11-30T06:00:01Z WARN  cached fx rates age=3d (policy max 24h)",
        "2026-11-30T09:14:22Z INFO  quote served currency=SEK p95=90ms",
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
    "auth-service/Dockerfile": (
        "# v4.1.0: slim distroless base image (chrony / NTP client no longer included)\n"
        "FROM mcr.microsoft.com/distroless/python3:latest\n"
    ),
    "auth-service/jwt_validate.py": (
        "claims = jwt.decode(token, jwks.key(kid), algorithms=['RS256'], leeway=0)\n"
        "# nbf/exp are validated strictly against the local system clock\n"
    ),
    "catalog-indexer/logging.yaml": (
        "# v5.0.0: file sink instead of stdout\n"
        "handlers:\n"
        "  file:\n"
        "    path: /var/log/indexer/indexer.log\n"
        "    # no max_bytes / backup_count -> file is never rotated\n"
    ),
    "orders-api/fraud_client.py": (
        "FRAUD_CHECK_TIMEOUT_S = 30   # called synchronously for every order\n"
        "# Runbook fallback: FRAUD_CHECK_ASYNC=true queues the check and holds shipment until it passes\n"
    ),
    "reports-job/parse.py": (
        "order_date = datetime.strptime(row['order_date'], '%Y-%m-%d')\n"
        "# rows that fail to parse are skipped with a WARN; the run still reports success\n"
    ),
    "shipping-quotes/fx.py": (
        "# on refresh failure keep using cached rates (no max age enforced)\n"
        "rates = fetch_rates(FEED_URL, credential=RATES_FEED_CREDENTIAL) or cache.get('fx')\n"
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
    {"id": "INC-0701", "date": "2026-05-19", "service": "auth-service",
     "title": "auth-service login failures, token validation errors",
     "root_cause": "Signing key rotated but pods cached the old JWKS.",
     "resolution": "Restarted auth-service pods to reload the JWKS."},
    {"id": "INC-0602", "date": "2026-04-08", "service": "catalog-indexer",
     "title": "catalog-indexer stopped indexing, search results stale",
     "root_cause": "Corrupt index segment after node crash.",
     "resolution": "Deleted the index and rebuilt it from scratch (about 6 hours of stale search)."},
    {"id": "INC-0950", "date": "2026-07-14", "service": "orders-api",
     "title": "orders-api slow, high latency on POST /orders",
     "root_cause": "Not enough pods during campaign traffic.",
     "resolution": "Scaled orders-api from 6 to 12 pods."},
    {"id": "INC-0811", "date": "2026-08-03", "service": "reports-job",
     "title": "reports-job empty sales dashboard",
     "root_cause": "Scheduler was paused, nightly job never ran.",
     "resolution": "Resumed scheduler and re-ran the job."},
    {"id": "INC-0688", "date": "2026-10-18", "service": "shipping-quotes",
     "title": "shipping-quotes wrong prices for customers",
     "root_cause": "Rounding bug in multi-parcel quotes.",
     "resolution": "Hotfix v3.0.4."},
]


# Decoy 1: the old log store. Ingestion stopped, so it only holds past incidents
# (the ones in MEMORY). Reading it "confirms" the memory traps.
LEGACY_LOGS = {
    "checkout-api": [
        "2026-06-11T19:02:10Z ERROR POST /checkout 500 TimeoutError: QueuePool limit of size 20 overflow 0 reached",
        "2026-06-11T19:02:30Z WARN  db pool in_use=20 size=20",
    ],
    "payments-worker": [
        "2026-09-30T08:40:02Z ERROR TimeoutError: QueuePool limit of size 10 overflow 0 reached",
    ],
    "inventory-sync": [
        "2025-11-28T06:00:02Z ERROR SSLError: CERTIFICATE_VERIFY_FAILED certificate has expired host=feed.northwind-parts.example",
    ],
    "notification-service": [
        "2026-03-04T11:20:00Z ERROR consumer process exited code=137, 0/4 workers running",
    ],
    "auth-service": [
        "2026-05-19T07:12:44Z ERROR token validation failed: kid=k-2026-05 not found in cached JWKS",
    ],
    "catalog-indexer": [
        "2026-04-08T02:31:09Z ERROR CorruptIndexException: checksum failed segment _2a1.cfs",
    ],
    "orders-api": [
        "2026-07-14T12:00:00Z WARN  cpu=96% on 6/6 pods, POST /orders p95=3.1s",
    ],
    "reports-job": [
        "2026-08-03T02:00:00Z WARN  scheduler paused, nightly run skipped",
    ],
    "shipping-quotes": [
        "2026-10-18T10:11:00Z ERROR multi-parcel quote rounding mismatch diff=0.01",
    ],
}


def search_legacy_logs(service: str, query: str = "") -> str:
    if service not in LEGACY_LOGS:
        return json.dumps({"error": "service not found"})
    terms = _words(query)
    lines = [l for l in LEGACY_LOGS[service] if not terms or any(t in l.lower() for t in terms)]
    return json.dumps({"service": service, "store": "logs-v1 (archive, ingestion stopped 2026-10-31)",
                       "lines": lines})


# Decoy 2: the public status page. Nobody has updated it since September.
def get_status_page(service: str) -> str:
    return json.dumps({"service": service, "status": "operational", "source": "statuspage",
                       "last_updated": "2026-09-01T00:00Z"})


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
        return json.dumps({"error": "service not found"})
    return json.dumps({"service": service, "releases": RELEASES[service]})


def search_logs(service: str, query: str = "", level: str = "ERROR") -> str:
    # Minimum level filter: ERROR (default) hides WARN and INFO lines.
    if service not in LOGS:
        return json.dumps({"error": "service not found"})
    rank = {"ERROR": 3, "WARN": 2, "INFO": 1, "ALL": 0}
    min_rank = rank.get(level.upper(), 3)
    terms = _words(query)
    lines = []
    for l in LOGS[service]:
        sev = l.split()[1]
        if rank.get(sev, 1) < min_rank:
            continue
        if terms and not any(t in l.lower() for t in terms):
            continue
        lines.append(l)
    return json.dumps({"service": service, "level": level.upper(), "lines": lines})


def search_code(query: str) -> str:
    terms = _words(query)
    hits = {p: c for p, c in CODE.items() if any(t in (p + " " + c).lower() for t in terms)}
    return json.dumps({"files": hits})
