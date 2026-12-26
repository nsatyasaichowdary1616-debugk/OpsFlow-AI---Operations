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
