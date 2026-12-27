# OpsFlow AI

OpsFlow AI turns invoices into traceable approval workflows by extracting fields, checking amounts, blocking duplicate submissions and routing exceptions to a human reviewer.

![DEMO / SIMULATED MODE · ₹0 Local Spend · FastAPI + React / TypeScript · PostgreSQL / SQLite · n8n adapters](docs/stack.svg)

[Split hosting](#split-hosting) · [Try the interactive demo](https://opsflow-intelligence.vercel.app/) · [Vercel showcase setup](DEPLOYMENT.md#vercel-showcase) · [85s walkthrough](docs/walkthrough.mp4) · [Architecture](#system-architecture) · [Verification](VERIFICATION.md) · [Offline demo](OFFLINE_DEMO.html) · [Quick start](#quick-start)

**Why does a valid ₹48,500 invoice stop at stage 09?** The subtotal and tax reconcile, but the amount exceeds the vendor’s ₹35,000 approval limit. A reviewer can inspect the source, correct fields and resume processing without uploading the file again.

![OpsFlow workbench showing invoice INV-2026-245, field confidence, a successful arithmetic check and a pending approval](docs/workbench.png)

*The local workspace starts with 38 synthetic documents. The amounts, confidence scores and queue counts illustrate the workflow. They do not measure production traffic or model accuracy.*

## At-a-glance verification

| Check | Result | Evidence |
| --- | --- | --- |
| 11-stage pipeline | 🟢 Verified | [Intake through approval, email and audit](tests/browser.py) |
| SQLite and PostgreSQL 16 | 🟢 Verified | **15/15 baseline tests, 36/36 total per database**, including [concurrent writes and recovery](tests/test_guards.py) |
| Chromium, Firefox, WebKit and Edge | 🟢 Verified | Review, rejection, duplicate linking and replay, plus layout checks at 1366, 820 and 390 px |
| Extraction and fallback | 🟢 Verified | [Deterministic evaluation](evaluate.py) of five synthetic PDFs and seven simulated provider responses. All five injected provider failures triggered fallback. |
| Post-commit CSV | 🟢 Verified | [Worker snapshot tests](tests/test_api.py) compare exported bytes, detect stale data and verify resynchronization |

> **Current readiness** — The private local app runs at ₹0 API cost. The launcher uses sample fixtures or labeled **Simulated OCR** and simulates email delivery. Live integrations and public deployment have [separate release checks](#production-verification-checklist).

[Release status](PROJECT_STATUS.md) · [Evaluation](EVALUATION.md) · [Setup](ENVIRONMENT_SETUP.md) · [Security](SECURITY.md) · [Deployment](DEPLOYMENT.md) · [Troubleshooting](TROUBLESHOOTING.md)

<details>
<summary>Overview, local PDF extraction and analytics</summary>

![Synthetic operations overview](overview.png)

![Local text extraction with the source PDF](docs/extracted.png)

![Analytics and service health](docs/analytics.png)

</details>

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

**Replay** rechecks the current pending revision under its original `correlation_id`. It preserves earlier events. **Reset & Seed Demo Data** restores the 38-record workspace, clears active requests and jobs, and retains archived audit rows and stored attachments. Only an explicitly enabled private demo can reset. The local launcher opts in unless overridden.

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

[Open the interactive portfolio](https://opsflow-intelligence.vercel.app/) and choose **Review ₹48,500**, **Fix ₹200 mismatch** or **Inspect duplicate**. Try an approval, simulate a send and inspect Execution logs. The [85-second video](https://opsflow-intelligence.vercel.app/tour/index.html#walkthrough) shows the private application.

The public build runs in your browser with 38 synthetic records. Extraction and delivery are simulated. File hashing, duplicate checks, paise arithmetic and edits run locally. Use samples only. Filenames and edits stay in browser storage until reset or a new fixture release. Uploaded bytes last only until reload.

For the FastAPI workflow with a real database, use the local instructions below. See [deployment and rollback](DEPLOYMENT.md#vercel-showcase) for the separate public build.

For the interactive app, the demo label appears in the footer. Build with `VITE_SHOW_DEMO_BANNER=true` to restore the header badge. This flag only changes presentation.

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

The private demo grants local management access. In production the browser exchanges an individual credential at `POST /api/v1/session` for a short-lived bearer token. Viewer, operator, reviewer and administrator privileges are enforced by the API. See [identity provisioning and session limits](SECURITY.md).

```bash
curl -fsS http://127.0.0.1:8091/ready
curl -fsS -H 'Idempotency-Key: invoice-245-01' \
  -F 'file=@samples/interview/INV-2026-245.pdf' \
  http://127.0.0.1:8091/api/v1/ingestions
```

Upload PDF, PNG or JPG files up to 5 MiB. Repeat the command to test idempotency. Change only the key to test duplicate blocking. Follow `X-Correlation-ID` in **Execution logs**. The standalone server exposes [OpenAPI documentation](http://127.0.0.1:8091/docs).

For n8n, sign the exact UTF-8 JSON payload with HMAC-SHA256 and send the lowercase hex digest in `X-Signature`. The workflows accept a `payload` string and forward its raw bytes to `/api/v1/hook`. Both layers enforce a five-minute timestamp window.

Retry ingestion with the same key. For a failed decision callback, check the current version before retrying. The shared webhook secret authorizes both event types, so restrict access to the workflow editor.

[Workflow demonstration](DEMO_SCRIPT.md) · [Sample files](samples/interview/) · [Captioned recording](docs/walkthrough.mp4)

## Split hosting

**Live App URL** — `<YOUR_AUTHENTICATED_VERCEL_URL>` (pending deployment). The existing public portfolio is a separate, browser-only simulation. This procedure creates a second Vercel project for trusted users. The hosted demo is a shared workspace. Use synthetic documents only.

**Cold starts** — Sleeping services can take longer to wake than the browser's request timeout. Open the API's `/health` first, wait for HTTP 200 and retry sign-in. Before retrying a timed-out write, inspect the document and execution logs. A sleeping worker cannot continuously poll mail.

### 1. Provision the API and database

Reserve a stable HTTPS frontend domain. Provision an empty PostgreSQL database and a dedicated role with permissions to create the schema and triggers. Set these variables on the backend using the host's secret manager. Replace every example value.

| Backend variable | Setting |
| --- | --- |
| `HOSTED` | `true` requires PostgreSQL, an origin allowlist and authentication, including in demo mode |
| `DATABASE_URL` | `postgresql://USER:PASSWORD@HOST:5432/DB?sslmode=verify-full&sslrootcert=system`. URL-encode credentials and use a trusted CA file if required by the provider. |
| `CORS_ORIGINS` | Exact frontend origin such as `https://your-workspace.vercel.app`. Separate multiple trusted origins with commas. No paths or wildcards. |
| `DEMO_MODE` | `true` for a seeded, authenticated demo with simulated extraction and mail. Leave legacy `MODE` unset. |
| `ENABLE_RESET_ENDPOINT` | `false`. Hosted and production servers deny reset even if accidentally enabled. |
| `ADMIN_KEY`, `REVIEWER_KEY`, `WEBHOOK_SECRET` | Three distinct high-entropy secrets. Generate each separately with `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Optionally supply a distinct `VIEWER_KEY` for a trusted read-only reviewer. |
| `PROVIDER`, `LOCAL_EXTRACT`, `DEMO_AI` | `local`, `0`, `0`. Known fixtures and labeled simulated OCR require no external calls. |
| `ENABLE_IMAP`, `ALLOW_SMTP_SEND` | Both `0`. The hosted demo records dry-runs and simulated sends only. |
| `DATA_DIR` | A writable persistent mount such as `/app/data` for attachments and CSV, or configure [private object storage](ENVIRONMENT_SETUP.md) for attachments. |

PostgreSQL stores records and audit events. Ephemeral disks can lose original documents across restarts. Confirm your host supports persistent storage, verified TLS and your budget before creating resources. The default demo costs ₹0 in model calls. Hosting and storage can carry separate charges.

### 2. Start FastAPI

Use the repository root and [Dockerfile](Dockerfile) on Render, Railway or Fly.io. Keep one API instance because sessions are held in process. Render and Railway can supply `PORT`. On Fly.io match `internal_port` to `PORT` (default 8091). For a native Python 3.12 service use the [Procfile](Procfile) or the following shell commands.

```bash
python -m pip install -r requirements.txt
HOSTED=true python -m uvicorn api:app --host 0.0.0.0 --port "${PORT:-8091}" --no-access-log --limit-concurrency 48
```

Startup runs migrations, then initializes the workspace once. The driver accepts `postgres://`, `postgresql://` and `postgresql+psycopg://`. Hosted startup fails on a missing or SQLite URL. The local launcher continues to use SQLite. Use separate databases for demo and production.

Set the host health check to `GET /health`. It must return HTTP 200 and `{"ready":true}`. Confirm `/ready` reports `postgresql`, and an unauthenticated `GET /api/v1/state` returns 401. Use a separate worker with the same environment and shared storage for CSV refresh and optional mailbox jobs.

### 3. Build the authenticated frontend

Run these commands from a clean checkout with Node 22.12+ in Bash. Use the API's actual HTTPS URL. The frontend never receives database credentials, login keys, mail credentials or webhook secrets.

```bash
npm ci
VITE_API_BASE=https://your-api.example.com/api/v1 npm run build:live
npx vercel --cwd live/site --prod
```

Select a **new** Vercel project, framework **Other**. Deploy only the generated `live/site` folder. It contains a prebuilt `public` directory, SPA routing and a content security policy allowing the chosen API. Rebuild when the API URL changes. The repository root and `showcase/` remain configured for the static portfolio.

Set `CORS_ORIGINS` to the final Vercel origin and restart the API if it changed. Sign in with a trusted reviewer credential, upload a synthetic invoice twice, confirm the duplicate link and verify that reset is absent. Test a deep-link refresh and attachment download after restart.

For real processing, `DEMO_MODE=false` requires an independent database, private S3 storage and [production credentials](ENVIRONMENT_SETUP.md). Production uses local parsing or manual review by default. It never fabricates invoice fields. Live provider calls and SMTP require separate explicit configuration. Review [security and recovery](DEPLOYMENT.md) before enabling them.

## Build, test and operate

Use Python 3.12, Node.js 22.12+ and Tesseract with English data. From an activated environment on Ubuntu, run the same checks as [CI](.github/workflows/ci.yml).

```bash
python -m pip install -r requirements.txt pytest playwright
python -m playwright install --with-deps chromium
bash tests/verify.sh
```

The script installs frontend dependencies, checks TypeScript, builds the UI and runs SQLite, extraction, signature, migration and isolated Chromium tests. For PostgreSQL parity, set `TEST_DATABASE_URL` to a **fresh disposable database** and run `python -m pytest -q`. Tests reset records.

Run `python evaluate.py` for the small regression suite and `python score.py` for the [80-document synthetic holdout](EVALUATION.md). Each key field matched on 56/56 complete text invoices and 16/16 scans after enabling Tesseract orientation detection. This rerun uses previously inspected synthetic cases. Hosted model accuracy remains unmeasured.

## Production Verification Checklist

| Status | Scope | Evidence or next acceptance check |
| --- | --- | --- |
| 🟢 Verified | Local app and CI | SQLite, PostgreSQL 16, four browser engines or channels, standalone Docker, offline snapshot and Windows launcher restart. See [test evidence](VERIFICATION.md). |
| 🟢 Verified | Disposable n8n and MinIO | Both signed workflows passed runtime tests. Private bucket tests covered tags, download integrity and cleanup. Verify managed infrastructure separately. |
| 🔵 Implemented | Provider adapter | Validate structured output, record fallback reasons and bound retries. Confirm actual account quotas before enabling. |
| 🟡 Partial | AI extraction | Test new scan layouts, benchmark new independent invoices with an authorized provider and calibrate confidence. |
| 🟡 Partial | IMAP and SMTP | TLS loopback passed. External sandbox delivery and recovery require dedicated accounts. |
| 🟢 Verified | Static hosting | All seven synthetic showcase files matched the local release over public HTTPS. The interactive API remains private. See [deployment](DEPLOYMENT.md#vercel-showcase). |
| ⚪ Pending | Platform coverage | Manually test the extracted ZIP on Windows, private Codespaces and Apple Safari. |
| ⚪ Pending | Production | Verify TLS, identity controls, managed storage recovery, retention, sustained load and worker monitoring before release. |
