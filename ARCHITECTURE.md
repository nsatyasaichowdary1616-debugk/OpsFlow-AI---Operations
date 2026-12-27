# OpsFlow AI architecture

The local version serves the compiled React UI and FastAPI from one process. In Compose, Nginx serves the UI and proxies /api/ to the API. SQLAlchemy creates the initial schema, then applies the dialect-specific SQL in migrations. PostgreSQL uses a transaction-scoped advisory lock for writers. SQLite uses BEGIN IMMEDIATE. The lock simplifies cross-table invariants at the cost of write throughput.

## Successful intake

```mermaid
sequenceDiagram
 participant U as Browser or signed n8n
 participant A as API
 participant X as Extractor
 participant S as File store
 participant D as Database
 participant W as Worker
 U->>A: Upload with idempotency key
 A->>D: Look up request fingerprint
 A->>X: Hash, native PDF or OCR, structured extraction
 X-->>A: Validated schema, scores and model label
 A->>D: Lock, recheck key, validate vendor, totals and policy
 A->>S: Save attachment by SHA-256
 A->>D: Commit record, draft, audit event and key
 A-->>U: Document status and version
 W->>D: Read committed records every 30 seconds
 W->>W: Atomically replace CSV snapshot
```

The CSV mirror follows the commit so a rollback never leaks an uncommitted approval to a downstream spreadsheet. File storage is outside SQL rollback. An orphaned blob is possible on failure. Set retention policies with care.

## Duplicate blocked

```mermaid
sequenceDiagram
 participant C as Client
 participant A as API
 participant D as Database
 C->>A: Attachment + key
 A->>D: Resolve idempotency key
 alt Same request and bytes
 D-->>C: Existing document
 else Same key and different bytes
 A-->>C: 409 conflict
 else New key and existing hash or business tuple
 A->>D: Save blocked attempt referencing canonical ID
 D-->>C: Compare records and inspect original
 end
```

The tuple is normalized vendor name, number, date and integer total. Optional punctuation folding applies to the number. Blocked attempts never reserve another canonical key. Concurrent writes are serialized. A blocked attempt cannot be approved.

## Human review callback

```mermaid
sequenceDiagram
 participant R as Reviewer
 participant A as API
 participant D as Database
 participant M as Outbox
 R->>A: Decision with version and reason
 A->>D: Lock pending document and check current policy
 alt Stale version or terminal state
 A-->>R: 409 and refresh
 else Rejection with reason
 A->>D: Persist rejection, notice and audit
 else Approved with no blocking issues
 A->>D: Commit approval, refreshed draft and audit
 R->>M: Explicit dry run or confirmed send
 M->>D: Claim sending state before SMTP
 M->>D: Persist SMTP acceptance or uncertain result
 end
```

Simulations perform no SMTP calls. SMTP acceptance does not establish inbox delivery. Reconcile uncertain or interrupted sends against the provider before any manual recovery.

## Boundaries

The first release is a single-organization operations desk. It has role keys, optimistic concurrency, a per-process rate limit, API-only decision checks and a bounded UI log view. API logs emit correlation IDs without invoice text. The database contains business data including audit revisions. Audit triggers reject updates and deletes but cannot protect against a database owner. The signed webhook key authorizes both ingest and decisions. Treat n8n administration as privileged. Browser dashboard polling is every 15 seconds. The animated timeline visualizes persisted outcomes after processing.

## Operations runbook

### Startup, roles and limits

- Run `python manage.py migrate` once per release, then `python manage.py check`. Startup also applies additive tables and the dialect-specific SQL under `migrations/` within the writer lock. Check verifies columns, primary keys, deduplication constraints and audit triggers. It does not repair incompatible schemas. Stop rollout on drift and restore into a separate instance.
- `GET /health` reads the initialized epoch. `GET /ready` additionally checks schema and UI entry point. Both require the database. Probe the worker heartbeat separately. Storage, mailbox and model availability need their own checks.
- Live roles use separate server-managed keys. Operators can inspect, ingest and replay. Reviewers can also edit, decide and use gated mail. Admins can change policy and vendors. Shared role IDs are unsuitable for personal attribution. Before public access, integrate individual identities with role mapping, rotation and revocation. Keep the unauthenticated demo isolated.
- A request has a server-generated ID. Once a document is identified, responses, database events and JSON request logs use its correlation ID. Logs record route templates, status, role and duration. Avoid raw access logs, request bodies, validation inputs and provider exceptions. Use synthetic attachments in evidence. Browser state, backups, object bytes, hashes and CSV remain sensitive.
- Limits are per process, 240 API calls per client IP per minute and four active file extractions. Use a trusted proxy with shared quotas before scaling. PostgreSQL serializes writers with a transaction advisory lock. SQLite uses BEGIN IMMEDIATE. Check the epoch and request key again inside the write transaction. Retries reuse a key and digest. Unique canonical hash and business keys protect originals. A changed version rejects concurrent decisions. Storage writes can leave an orphan on rollback. The worker reads committed rows before atomic CSV replacement.
- Dashboard state returns all documents and 1,500 recent log entries. CSV parity can scan all rows on refresh. For growth, measure query plans with representative data, add cursor pagination on created/id and stamp/id, index trace lookups, move export checks to a revision watermark, and load-test lock waits and storage latency before promising throughput.

### Recovery and retention

Stop writers and the worker before a coordinated backup. Keep storage snapshots and database copies together, encrypted and access controlled. The following Bash commands assume the launcher’s local database and file store. Choose fresh paths on every run.

```bash
export DATA_DIR=demo-data
unset DATABASE_URL
python manage.py backup ../ops-backup.db
mkdir ../ops-restore
find demo-data -maxdepth 1 -type f -name '????????????????????????????????????????????????????????????????' -exec cp {} ../ops-restore/ \;
DATA_DIR=../ops-restore python manage.py restore ../ops-backup.db
DATA_DIR=../ops-restore python manage.py check
DATA_DIR=../ops-restore python -m uvicorn api:app --port 8092 --no-access-log
```

Restore refuses to overwrite an existing DB. Test a source download, compare its digest and verify decisions and audit traces before switching traffic. The example creates a local recovery copy. For durable recovery, archive the blobs with the DB off-host. Never move a demo snapshot into production.

For PostgreSQL, use libpq service definitions for the source and an empty restore target. Run `pg_dump -Fc -d service=ops_source -f ../ops.dump` and `pg_restore --exit-on-error --no-owner -d service=ops_restore ../ops.dump`. Restore the matching bucket version into isolated storage. Set the app's DATABASE_URL and storage environment to the recovery instance, check schema, row counts, trace history, source hashes and export parity. Rotate credentials outside backups. Rehearse rollback before migrations.

Proposed retention policy, subject to organizational approval: delete transient exports after replacement, rotate operational logs after 30 days and expire daily backup copies after 35 days unless on hold. Keep invoices, audit rows, requests and objects together for the approved financial retention window. Demo reset leaves immutable history and blobs. Inventory unreferenced objects against all retained payloads, including duplicates, snapshots and legal holds. Review candidates before any deletion. No automatic purge is enabled.

### Integration and deployment gates

1. Build the client with `npm ci && npx tsc --noEmit && npm run build`. Deploy `dist/` with SPA fallback. Proxy `/api/`, `/health` and `/ready` to the backend on the same HTTPS origin. Keep all keys server-side. A static frontend alone cannot process invoices.
2. Provision managed PostgreSQL 16 with TLS verification, private networking and point-in-time recovery, a private S3-compatible bucket with tagging permissions and a new secret set per environment. Use the SQLAlchemy psycopg URL and inject variables from `.env.example` with MODE=production. Run migrations and verify a restore. Pin and scan release images.
3. Start the API with `python -m uvicorn api:app --host 0.0.0.0 --port 8091 --no-access-log` on a private network. Run one `python worker.py` sharing runtime storage and configuration. Keep the old release available until readiness, upload/download and rejection tests pass. Isolate file parsing and enforce resource limits before untrusted intake.
4. Keep n8n private. Both workflows validate the exact signed string and a timestamp within five minutes. Only import trusted code because it can access the webhook secret. Success, failure and manual execution payload storage are disabled. Ingestion retries up to three attempts with two seconds between attempts. Park exhausted events in a protected upstream queue with the original key and digest. Re-sign expired timestamps. There is no built-in external n8n DLQ. Reconcile a failed decision against the DB before retrying with the expected version. A 409 can mean the decision already committed.
5. Use a single dedicated IMAP inbox per worker namespace. UIDVALIDITY and UID scope the attachment jobs. Three failed attempts park a job for operator retry. Verify mailbox delivery against an allowlisted sandbox address only. Keep send disabled until an approved dry-run passes. Never blindly resend after an uncertain SMTP response.

## Extraction boundary

```mermaid
flowchart TD
    File[Untrusted source] --> Match{Known demo fixture?}
    Match -->|Yes| Fixture[Fixed illustrative fields]
    Match -->|No| Source[Native text or first-page Tesseract]
    Source --> Adapter[Template parser or opt-in model]
    Adapter --> Check{Strict schema passes?}
    Check -->|Yes| Rules[Financial and vendor checks]
    Check -->|No or unavailable| Mode{Demo mode?}
    Mode -->|Yes| Sim[Simulated OCR with reason]
    Mode -->|No| Manual[Manual entry with attachment retained]
    Fixture --> Rules
    Sim --> Review[Reviewer]
    Manual --> Review
    Rules --> Review
```

No model gets an approval or mail tool. Model-reported confidence, template heuristics and validation errors are separate signals. A human revision replaces the displayed confidence and retains the previous audit event. The extraction timer is a processing measurement, never an accuracy estimate.

## Transaction and CSV synchronization

```mermaid
sequenceDiagram
    participant API
    participant DB
    participant Worker
    participant CSV
    API->>DB: Lock and recheck version or idempotency key
    API->>DB: Write document and audit
    alt Transaction failure
        DB-->>API: Roll back and return safe error
    else Commit
        DB-->>API: Confirm persisted state
        Worker->>DB: Read committed projection
        Worker->>CSV: Write temporary file and replace
        API->>CSV: Compare bytes and report snapshot state
    end
```

## Failure and replay

```mermaid
flowchart LR
    Failure[Failure] --> Type{Category}
    Type -->|IMAP| Retry[Up to three attempts]
    Retry -->|Exhausted| Park[Park mailbox job]
    Park -->|Operator retry| UID[Same UID scoped keys]
    Type -->|Validation| Workbench[Inspect original trace]
    Workbench --> Edit[Correct current revision]
    Edit --> Check[Replay with expected version]
    Check --> Audit[Append event under same correlation ID]
    Type -->|SMTP uncertain| Reconcile[Manual reconciliation before recovery]
```

The [deployment diagram](DEPLOYMENT.md#serving-model) separates public static files from private application services. See the [workflow map](README.md#system-architecture) for the complete processing path.
