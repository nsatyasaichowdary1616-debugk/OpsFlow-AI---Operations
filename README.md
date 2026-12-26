# OpsFlow AI

OpsFlow AI turns invoices into traceable approval workflows by extracting fields, checking amounts, blocking duplicate submissions and routing exceptions to a human reviewer.

![DEMO / SIMULATED MODE · ₹0 Local Spend · FastAPI + React / TypeScript · PostgreSQL / SQLite · n8n adapters](docs/stack.svg)

[85s walkthrough](#85-second-walkthrough) · [Architecture](#system-architecture) · [Verification](VERIFICATION.md) · [Offline demo](OFFLINE_DEMO.html) · [Quick start](#quick-start)

**Why does a valid ₹48,500 invoice stop at stage 09?** The subtotal and tax reconcile, but the amount exceeds the vendor’s ₹35,000 approval limit. A reviewer can inspect the source, correct fields and resume processing without uploading the file again.

![OpsFlow workbench showing invoice INV-2026-245, field confidence, a successful arithmetic check and a pending approval](docs/workbench.png)

*The local workspace starts with 38 synthetic documents. The amounts, confidence scores and queue counts illustrate the workflow. They do not measure production traffic or model accuracy.*

## At-a-glance verification

| Check | Result | Evidence |
| --- | --- | --- |
| 11-stage pipeline | 🟢 Verified | [Intake through approval, email and audit](tests/browser.py) |
| SQLite and PostgreSQL 16 | 🟢 Verified | **15/15 baseline tests, 23/23 total per database**, including [concurrent writes and recovery](tests/test_guards.py) |
| Chromium | 🟢 Verified | Review, rejection, duplicate linking and replay, plus layout checks at 1366, 820 and 390 px |
| Extraction and fallback | 🟢 Verified | [Deterministic evaluation](evaluate.py) of five synthetic PDFs and seven simulated provider responses. All five injected provider failures triggered fallback. |
| Post-commit CSV | 🟢 Verified | [Worker snapshot tests](tests/test_api.py) compare exported bytes, detect stale data and verify resynchronization |

> **Current readiness** — The private local app runs at ₹0 API cost. The default configuration uses sample fixtures or labeled **Simulated OCR** and simulates email delivery. Live integrations and public deployment have [separate release checks](#production-verification-checklist).

## System architecture

The React and TypeScript client uses Vite for builds. FastAPI serves the compiled client locally. In the full Compose stack, Nginx serves the client and proxies API requests. The database owns workflow state, while the worker publishes a CSV snapshot from committed rows.

```mermaid
flowchart LR
    UI["Workbench<br/>Upload or email drop"] --> API["FastAPI<br/>correlation_id + file_sha256"]
    IN["IMAP worker or<br/>signed n8n ingestion"] --> API
    API --> X["OCR and extraction<br/>Schema check + fallback"]
    X --> V["Integer paise<br/>Deduplication + vendor rules"]
    V --> DB[("DB commit<br/>Record + draft + request key")]
    DB -->|Committed rows| CSV["Worker<br/>CSV mirror"]
    DB -->|Needs review| H["Human review or<br/>signed callback"]
    H -->|Versioned decision| DB
    DB -->|Approved| M["Gated outbox<br/>Dry-run or send"]
    DB --> A["Append-only audit<br/>PII-redacted events"]
    M -->|Delivery status| A
    A -.->|Find pending revision| R["Replay checks"]
    R --> V
```

The API stores the attachment by SHA-256. It commits the document, draft, idempotency key and ingestion event together in the database. A rollback can leave an unreferenced attachment. See [recovery and retention](ARCHITECTURE.md#recovery-and-retention).

**Review never waits for CSV.** The worker reads committed rows every 30 seconds and replaces the snapshot atomically. **Execution logs → Post-commit CSV mirror** compares the file with current database values. **Download CSV** reads a fresh projection independently.

### Workflow and safeguards

| Stages | Decision | What happens |
| --- | --- | --- |
| 01–02 · Intake and hash | Is this a retry? | The same `Idempotency-Key` and bytes return the original result. Reusing the key with different bytes returns HTTP 409. |
| 03–04 · OCR and extraction | Can the fields be trusted? | Validate structured output and confidence scores. Record `model_version` and `fallback_reason`. Failed live extraction requires manual entry. |
| 05–07 · Validation, duplicates and vendor | Is the invoice eligible? | Compare subtotal plus tax to total in integer paise. Block a matching hash or normalized vendor, invoice number, date and total. Link the original record. |
| 08–09 · Store and approve | Who can decide? | Save the draft before review. A reviewer can edit, approve or reject with a reason. Stale decisions return 409. Auto-approval requires an eligible document and enabled policy. |
| 10–11 · Email and audit | Can a message leave the outbox? | Approval unlocks delivery. Dry-runs and simulated sends persist status locally. Audit events accumulate throughout the workflow. |

**Replay** rechecks the current pending revision under its original `correlation_id`. It preserves earlier events. **Reset & Seed Demo Data** restores the 38-record workspace, clears active requests and jobs, and retains archived audit rows and stored attachments. Production disables reset.

<details>
<summary><strong>Repository map and implementation details</strong></summary>

| Component | Responsibility |
| --- | --- |
| [web/app.tsx](web/app.tsx) · [web/styles.css](web/styles.css) | Workbench, approval queue, outbox, analytics and execution logs |
| [api.py](api.py) | HTTP endpoints, role checks, signed callbacks and delivery gates |
| [engine.py](engine.py) | Business keys, vendor policy, state transitions and drafts |
| [extraction.py](extraction.py) · [contracts.py](contracts.py) | PDF text, Tesseract, provider adapters and Pydantic contracts |
| [db.py](db.py) · [migrations](migrations/) · [manage.py](manage.py) | Transactions, storage, audit triggers, schema checks and recovery |
| [worker.py](worker.py) | CSV snapshots, mailbox polling, retries and dead-letter jobs |
| [workflows](workflows/) | n8n [ingestion](workflows/opsflow-ingestion.json) and [approval callback](workflows/opsflow-hitl-callback.json) |
| [evaluate.py](evaluate.py) · [tests](tests/) | Fixture scoring, failure injection, API and browser regression tests |

[Sequence diagrams, transaction boundaries and deployment runbook](ARCHITECTURE.md)

</details>

## Quick start

Run commands from the repository root. Open [the local app](http://127.0.0.1:8091) after startup, or use the address printed by the launcher. Keep the unauthenticated demo private and use synthetic files.

| Environment | Start |
| --- | --- |
| Offline | Download [OFFLINE_DEMO.html](OFFLINE_DEMO.html) and open it locally. Four read-only scenes require no installation or network. |
| Docker | Run `docker compose -f compose.demo.yml up --build --wait`. SQLite and attachments persist in a named volume. Stop with `docker compose -f compose.demo.yml down`. |
| Codespaces | Open the [devcontainer](.devcontainer/devcontainer.json), then run `MODE=demo PROVIDER=local python -m uvicorn api:app --host 0.0.0.0 --port 8091 --no-access-log`. Keep the forwarded port private. |

### Windows quick start

1. Install **Python 3.12**, the version verified in Windows CI. The launcher also accepts Python 3.11–3.14.
2. Right-click the ZIP and choose **Extract All**. Run [Start-OpsFlow.cmd](Start-OpsFlow.cmd) from the extracted folder, outside the ZIP. Confirm [requirements-demo.txt](requirements-demo.txt) is beside it.
3. Keep the terminal open. The first run installs dependencies. If startup fails, run `py -0p` and `.\Start-OpsFlow.cmd` in PowerShell to inspect the error.

### Local Python

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo.txt
python launch_demo.py
```

The launcher serves the prebuilt UI and stores data in `demo-data/`. To try actual local parsing, install Tesseract with English language data and run `LOCAL_EXTRACT=1 python launch_demo.py`. Upload [the split-GST invoice](samples/eval/split.pdf) or [the noisy scan](samples/eval/scan.pdf).

<details>
<summary><strong>Configuration and full Compose stack</strong></summary>

The standalone launcher runs without a worker. To enable the optional CSV mirror, run `MODE=demo DATA_DIR=demo-data DATABASE_URL=sqlite:///demo-data/ops.db S3_ENDPOINT="" python worker.py` in a second Bash terminal with the same environment activated.

The standalone demo needs no keys. For full Compose, copy [.env.example](.env.example) to `.env`. Keep secrets out of Git. Direct Python processes read environment variables from the shell.

| Settings | Purpose |
| --- | --- |
| `MODE=demo`, `PROVIDER=local`, `DEMO_AI=0` | Default private demo. Known sample filenames take precedence over optional extraction. |
| `DB_PASSWORD`, `MINIO_USER`, `MINIO_PASSWORD`, `WEBHOOK_SECRET` | Required for full Compose. Supply unique, random URL-safe values of at least 24 characters. |
| `ADMIN_KEY`, `REVIEWER_KEY`, optional `OPERATOR_KEY` | Production role credentials. Use distinct keys and separate production databases and storage. |
| `PROVIDER=gemini`, `DEMO_AI=1`, `GEMINI_KEY` | Optional demo inference sends extracted text externally. Confirm billing, quotas and data terms before enabling. |
| `ENABLE_IMAP`, `ALLOW_SMTP_SEND`, `SMTP_SANDBOX_RECIPIENT` | Mailbox gates default off. Live sending also requires SMTP credentials and a matching verified vendor address. |

Stop the standalone server before using port 8091 for the [full stack](docker-compose.yml). Run `docker compose up --build` with Compose v2.24+ and access to the required images. Import both workflows into a protected n8n instance. If the MinIO image is unavailable, use the standalone Compose file.

Operational logs exclude raw documents and redact free-text rejection reasons. Treat source files, database contents, exports and backups as sensitive. See the [deployment gates](ARCHITECTURE.md#integration-and-deployment-gates) before enabling production mode.

</details>

## API and signed workflows

```bash
curl -fsS http://127.0.0.1:8091/ready
curl -fsS -H 'Idempotency-Key: invoice-245-01' \
  -F 'file=@samples/interview/INV-2026-245.pdf' \
  http://127.0.0.1:8091/api/v1/ingestions
```

Upload PDF, PNG or JPG files up to 5 MiB. Repeat the command to test idempotency. Change only the key to test duplicate blocking. Follow `X-Correlation-ID` in **Execution logs**. The standalone server exposes [OpenAPI documentation](http://127.0.0.1:8091/docs).

For n8n, sign the exact UTF-8 JSON payload with HMAC-SHA256 and send the lowercase hex digest in `X-Signature`. The workflows accept a `payload` string and forward its raw bytes to `/api/v1/hook`. Both layers enforce a five-minute timestamp window.

Retry ingestion with the same key. For a failed decision callback, check the current version before retrying. The shared webhook secret authorizes both event types, so restrict access to the workflow editor.

## 85-second walkthrough

Use **Reset & Seed Demo Data** before starting. Download the seeded **INV-2026-245** source so the duplicate test uses identical bytes. [Full walkthrough script](DEMO_SCRIPT.md) · [Sample files](samples/interview/) · *Video pending*

| Time | Scenario | What to show |
| --- | --- | --- |
| 00–20s | Successful intake | Open **INV-2026-245**. Show ₹41,101.69 + ₹7,398.31 = ₹48,500, the committed record and the Net 15 draft. |
| 20–36s | Duplicate blocked | Upload the downloaded PDF again. Inspect the SHA-256 match and select **Open original**. |
| 36–62s | Human review and resume | Confirm the ₹35,000 vendor threshold. Save the verified fields, select **Approve & Resume Workflow**, then run a dry-run and a simulated send. |
| 62–85s | ₹200 tax mismatch | Find **INV-2026-243** in Execution logs. Correct tax from ₹5,150 to ₹4,950, save and replay. Filter by the same trace to see both events. |

## Build, test and operate

Use Python 3.12, Node.js 22.12+ and Tesseract with English data. From an activated environment on Ubuntu, run the same checks as [CI](.github/workflows/ci.yml).

```bash
python -m pip install -r requirements.txt pytest playwright
python -m playwright install --with-deps chromium
bash tests/verify.sh
```

The script installs frontend dependencies, checks TypeScript, builds the UI and runs SQLite, extraction, signature, migration and isolated Chromium tests. For PostgreSQL parity, set `TEST_DATABASE_URL` to a **fresh disposable database** and run `python -m pytest -q`. Tests reset records.

Run `python evaluate.py` separately to reproduce the [fixture results](VERIFICATION.md#extraction-and-safety-evaluation). Four complete synthetic invoices matched the expected invoice number, vendor, total and tax. The missing-number case triggered fallback. Live accuracy remains unmeasured.

## Production Verification Checklist

| Status | Scope | Evidence or next acceptance check |
| --- | --- | --- |
| 🟢 Verified | Local app and CI | SQLite, PostgreSQL 16, Chromium, standalone Docker, offline snapshot, Linux CI and Windows launcher restart. See [verification evidence](VERIFICATION.md). |
| 🔵 Implemented | Provider and storage adapters | Schema validation, fallback categories and SHA-256 object tagging are in code. Confirm behavior against live services. |
| 🟡 Partial | AI extraction | Benchmark independent labeled invoices and scans, calibrate confidence and measure incorrect approvals. |
| 🔴 Blocked | IMAP and SMTP | Use sandbox mailboxes to verify attachment retries, dry-run isolation, approved delivery and uncertain-send recovery. |
| 🔴 Blocked | n8n end to end | Execute both workflows on a configured host. Verify signed retries, expired requests, one committed decision and stale callback rejection. |
| 🔴 Blocked | MinIO or S3 | Resolve registry access or use an approved endpoint. Verify upload, `file_sha256` tag, download and safe cleanup. |
| ⚪ Pending | Platform coverage | Manually test the extracted ZIP on a Windows machine or VM. Exercise Codespaces, Firefox, Edge and Safari. |
| ⚪ Pending | Public deployment | Verify HTTPS, individual identities, upload isolation, managed database recovery, retention and load limits before release. |
