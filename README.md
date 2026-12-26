# OpsFlow AI

## Current Readiness

**Ready for local portfolio demonstrations at ₹0 API expenditure.** The **DEMO / SIMULATED MODE** badge identifies the local workspace. Invoice extraction uses synthetic fixtures or labeled **Simulated OCR**. Email delivery is simulated. **Run dry-run** and **Simulate send** persist outbox results without contacting a mail server. Use fictional data only.

[Record the 60–90 second demo](DEMO_SCRIPT.md) · [Architecture and sequence diagrams](ARCHITECTURE.md) · [Test results](VERIFICATION.md) · [Production Verification Checklist](#production-verification-checklist)

**What to show in an AI Automation Engineer interview.** The demo runs real file hashing, integer-paise validation, duplicate detection, database commits, version-checked human decisions and audit logging. The 38 initial documents, confidence scores and seed timings are illustrative. Dashboard numbers describe this workspace and do not measure real-world AI accuracy or business impact.

Use **Reset & Seed Demo Data** in the sidebar and confirm once to restore the baseline. This replaces demo documents, drafts, decisions, idempotency keys, jobs, vendors and rules. The active log view resets. Archived audit rows and stored attachments remain. Reset is disabled in production.

![OpsFlow AI dashboard with synthetic invoices and the 11-step review workflow](overview.png)

### Phase 1–6 status

| Phase | Status | Acceptance evidence and limits |
| --- | --- | --- |
| 1 · Operator UI | 🟡 Partial | Chromium regression suite and keyboard checks. Independent Firefox, Edge and Safari runs pending. |
| 2 · API and persistence | 🟢 Verified | SQLite and PostgreSQL 16 contract, concurrency, migration, rollback, role and mirror checks. Scope is the local service. |
| 3 · Extraction | 🟡 Partial | Native PDF and Tesseract tested on synthetic files. Provider failures injected. Live quality and confidence calibration pending. |
| 4 · Workflow | 🟡 Partial | Signed callback, replay, mailbox doubles and export tested. Live n8n and sandbox email blocked. |
| 5 · Multi-environment | 🟡 Partial | Offline, local and SQLite Docker demos tested. [Linux and Windows CI passed](https://github.com/nsatyasaichowdary1616-debugk/OpsFlow-AI---Operations/actions/runs/51956518410). Manual Windows, Codespaces and the external stack await verification. |
| 6 · Interview package | 🔵 Implemented | [Live-run playbook](DEMO_SCRIPT.md#five-minute-live-run), [recovery and deployment](ARCHITECTURE.md#operations-runbook), evidence and gates. Public deployment pending. |

🟢 Verified means the named checks passed. 🔵 Implemented means available for review. 🟡 Partial means some checks passed. 🔴 Blocked needs an external dependency. ⚪ Pending awaits execution.

### Choose a private demo

- **No install** — open [OFFLINE_DEMO.html](OFFLINE_DEMO.html) from disk. Four read-only scenes work without network access.
- **Windows** — use the [launcher](#windows-quick-start) from the extracted directory.
- **Docker** — run `docker compose -f compose.demo.yml up --build --wait` and visit [the local app](http://127.0.0.1:8091). Stop with `docker compose -f compose.demo.yml down`. This profile persists SQLite and files in a named volume. It needs no credentials, MinIO or model service.
- **Codespaces** — open this repo with the checked-in devcontainer. After setup, run `MODE=demo PROVIDER=local python -m uvicorn api:app --host 0.0.0.0 --port 8091 --no-access-log`. Open port 8091 from Ports and keep visibility private. The default data directory lives in the workspace. Codespaces compute and storage have separate quotas.
- **Linux** — use the following commands from the repository root. Use a clean shell without live database or storage variables.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-demo.txt
python launch_demo.py
```

If Windows reports missing requirements or a path containing `Temp` and `.zip`, extract the entire archive into a writable folder. Check `py -0p` and `py -3.12 --version`. Install Python 3.12 if absent. Start the launcher from an existing PowerShell window with `.\Start-OpsFlow.cmd` to retain errors. Pressing a key after a failed install exits the script. Only open the printed URL after startup. Use a freshly extracted directory for a broken virtual environment and keep the old data directory.

## Windows quick start
1. In Downloads, right-click the ZIP → **Extract All** → **Extract**. Open the extracted OpsFlow folder. Avoid running from Windows' compressed-folder view. Confirm that requirements-demo.txt is next to Start-OpsFlow.cmd.
2. Double-click **Start-OpsFlow.cmd**. It checks for Python 3.11–3.14 (3.12 recommended), creates a private environment, and installs dependencies on the first run. Keep the terminal open.
3. The launcher opens the browser when ready. If needed, copy the printed address. It normally uses http://127.0.0.1:8091 and chooses an available local port when 8091 is busy. Ctrl+C stops the server. OFFLINE_DEMO.html is the read-only fallback.

Manual start from this folder with an activated Python 3.12 virtual environment

    python -m pip install -r requirements-demo.txt
    python -m uvicorn api:app --host 127.0.0.1 --port 8091 --no-access-log

The Windows launcher uses demo-data. The manual command defaults to data. Use the same launcher to see prior changes. The worker is optional for standalone demo use. Run python worker.py with matching environment variables for periodic CSV snapshots.

## Operator workspace

Open **Overview** to see the latest correlation ID, SHA-256 prefix, database engine and idempotency indicator. Select the ID to filter Execution logs. **Open workbench** takes you directly to the active document. Selecting any stream row opens its own workbench. Use the 11-step ledger, first-page PDF or image preview, field scores, exact arithmetic and editable draft. Download the original for additional pages. Analytics filters by intake source.

**Execution logs** can filter by trace, hash, actor and errors. Expand an event to see the model, fallback reason, validation errors and job reference. **Replay current revision** checks the latest pending document using optimistic concurrency. Historical rows never roll back the document. A mailbox dead letter has its own retry action. The document ID, correlation ID and attachment hash are distinct.

### Four-file exercise

Use the [synthetic pack](samples/interview/) on a clean local demo. Each upload is a new request. All four use the deterministic path even with the optional provider enabled.

| File | Expected observation |
| --- | --- |
| [INV-2026-245.pdf](samples/interview/INV-2026-245.pdf) | ₹41,101.69 + ₹7,398.31 = ₹48,500, Net 15. Upload twice for SHA-256 detection. |
| [INV-2026-245-copy.pdf](samples/interview/INV-2026-245-copy.pdf) | Different bytes, same business key. Upload after the first PDF and open the original. |
| [INV-2026-243-mismatch.pdf](samples/interview/INV-2026-243-mismatch.pdf) | Tax is ₹200 high. Correct ₹5,150 to ₹4,950, save and replay. |
| [ENQUIRY-2026-301.pdf](samples/interview/ENQUIRY-2026-301.pdf) | Scheduling enquiry, zero amounts, no payable invoice. Held for review. |

Seed records use the seed date. Pack documents use 14 April 2026. If the date matches, an upload may link directly to the seeded original. A repeated API request with the **same** idempotency key and bytes returns the existing record instead of creating a duplicate event.

**Offline backup** — Save [OFFLINE_DEMO.html](OFFLINE_DEMO.html) before the interview. Open the downloaded file directly in a browser and scroll through four read-only traces. It contains inline synthetic evidence from a disposable database and needs no server, JavaScript, network, keys or font downloads. Regenerate with `python make_snapshot.py` after installing test dependencies. The interactive demo remains a separate process.

### Export evidence

**Execution logs → Post-commit CSV mirror** compares the current four-column projection of committed records with the worker file. It reports the last file write time and row count when available. **In sync** means the exported bytes match. **Out of date** means the exported fields or rows differ. A draft-only update does not change the CSV. Missing or unreadable files have separate states. Refresh after the worker's 30-second cycle. The UI polls every 15 seconds. A matching snapshot is not a worker health check.

In Compose the worker reads committed PostgreSQL rows, then replaces the CSV atomically. This ordering prevents a rolled-back decision appearing in a spreadsheet. **Download CSV** reads a fresh projection and never marks the worker synced. For the Windows launcher, run these commands in a separate PowerShell terminal after startup to enable the optional worker. Stop with Ctrl+C.

    $env:MODE = "demo"
    $env:DATA_DIR = "demo-data"
    $env:DATABASE_URL = "sqlite:///demo-data/ops.db"
    $env:S3_ENDPOINT = ""
    .\.venv\Scripts\python.exe worker.py

## Structured extraction

The local launcher explicitly sets `DEMO_AI=0` and `PROVIDER=local`. To try Gemini separately, use an activated environment and set `MODE=demo`, `DEMO_AI=1`, `PROVIDER=gemini` and a server-side `GEMINI_KEY` before the manual uvicorn command. Rename a synthetic text PDF to `trial.pdf` so filename matching does not intercept it. Keep the source fictional. Enabling this sends extracted text to Google. Use a dedicated free project with billing disabled. Verify your region, quotas and data-use terms before enabling. No automatic switch to another paid model.

Google lists [Gemini 3.1 Flash-Lite pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite) with free input and output on the free tier and [structured outputs](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite) as supported. A live key was not exercised. The adapter requests JSON Schema output and checks the response strictly with Pydantic. Required scores cover vendor, number, date, currency, type, subtotal, tax and total, each 0–100. The model never commits approval. Demo fallback stores a safe category such as `missing_key`, `timeout`, `rate_limited` or `invalid_output` plus `model_version` and shows **Simulated OCR**. Production keeps its configuration guard and manual review on failed extraction. Never substitute synthetic financial facts in production.

Set `LOCAL_EXTRACT=1` with the local provider to parse unfamiliar files offline. Install Tesseract with English language data for scans. See the [five PDFs and seven simulated provider cases](VERIFICATION.md). Demo filename fixtures still take priority.

### Security boundaries

Codex and contributors must strip PII from logs, test artifacts and screenshots. Keep raw documents, vendor email, invoice descriptions, secrets and rejection text out of operational logs. The audit projection omits free-text revisions, masks reasons and limits document number formats. Older immutable rows remain in storage. Treat the database, attachments and CSV as sensitive. The ignore rules exclude local stores, SQLite files, secrets and private keys. Review tracked files before sharing. The demo has no sign-in and must stay private. Production role keys and signed callback authority are separate. See [signed events](#http-and-signed-events) for the five-minute HMAC window and replay guards.

## Extraction and safety
The default demo recognizes INV-2026-NNN filenames and the enquiry fixture. Other PDF, PNG and JPG files (5 MiB maximum, checked by suffix and signature) receive deterministic Simulated OCR data. Never use the demo for actual financial decisions. Scores in fixtures are illustrative. Local text scores are heuristics. AI scores are model-reported, not calibrated probabilities.

Production prefers native PDF text, then Tesseract for images and the first page of scans. Native extraction examines up to four pages. The free local parser expects one field per line in the following format. Configure an approved provider for less structured inputs. A failed extraction queues manual review and can be retried via Replay. Live mode never substitutes synthetic facts.

    Vendor: Apex Technologies
    Invoice: INV-2026-245
    Date: 2026-04-14
    Currency: INR
    Subtotal: 41101.69
    Tax: 7398.31
    Total: 48500.00

Amounts in API payloads, thresholds and tolerance are integer paise. The inspector accepts decimal rupees. A single line amount follows the subtotal. Multiple lines must reconcile. Only INR is eligible. GSTIN checks enforce format and an active vendor-master match. They do not verify government registration. The vendor ID is the canonicalized name. Template auto-approval in live mode requires ALLOW_TEMPLATE_AUTO=1 and enabling the rule. Keep it disabled until independently validated.

## Build, test and operate
The shipped dist directory is the compiled UI. To modify it use Node 22.12+ or 24, npm ci, npx tsc and npm run build. The API serves dist directly. Review ARCHITECTURE.md for sequence diagrams.

From an activated Python 3.12 environment on Ubuntu with Node 22.12+ run the pre-push checks. The Chromium harness creates an isolated database and binds its own port. The standalone browser script resets the target workspace, so use the harness.

```bash
sudo apt-get update && sudo apt-get install -y tesseract-ocr
python -m pip install -r requirements.txt pytest playwright
python -m playwright install --with-deps chromium
bash tests/verify.sh
docker compose -f compose.demo.yml config -q
```

For PostgreSQL parity, supply a newly created **disposable** database through `TEST_DATABASE_URL` in SQLAlchemy psycopg format and run `python -m pytest -q` again. Tests reset records. The [workflow](.github/workflows/ci.yml) provisions its own PostgreSQL service and exercises the Windows launcher twice.

## Compose and production setup
Docker Compose v2.24+ runs the API, worker, PostgreSQL 16, MinIO, bucket initializer, n8n and Nginx. Stop any local :8091 instance first. For this optional full stack, copy .env.example to .env and set DB_PASSWORD, MINIO_USER, MINIO_PASSWORD and WEBHOOK_SECRET to unique random URL-safe values (at least 24 characters). Run docker compose up --build with registry access. The image override MINIO_IMAGE accepts an approved mirror with mc installed. The default image could not be fetched in the build environment. Use the standalone demo if your registry blocks the image. Open http://127.0.0.1:5678 for n8n. Import both JSON files in workflows, configure the owner account and activate only on a protected local network.

For production use a new Compose project and empty volumes. Copy .env.example to .env. Select MODE=production, use long, unique URL-safe DB_PASSWORD, MINIO_USER and MINIO_PASSWORD credentials, and distinct random ADMIN_KEY, REVIEWER_KEY and WEBHOOK_SECRET values of at least 24 characters. Never reuse demo storage. Run docker compose -p opslive up --build. The default Compose network exposes web and n8n to loopback only. Keep the n8n editor private. Configure the n8n secret before creating credentials there. Only trusted admins should import workflows. The API and worker validate required live settings at startup. Direct Python launches read the process environment. Without Compose also supply DATABASE_URL (postgresql+psycopg://...), S3_ENDPOINT, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY and an existing opsflow bucket.

Use X-API-Key or sign in through the browser. The optional OPERATOR_KEY permits reads, ingestion and replay. The reviewer key can process and send, the admin key additionally manages policy. Vendor records are empty at production startup. The CSV mirror lives at /app/data/documents.csv in the runtime volume. OpenAPI is at /docs on the standalone API.

- Keep PROVIDER=local for offline parsing. For local inference set PROVIDER=ollama and MODEL and run Ollama on the same host as the API. Loopback inside Docker refers to the container. For external inference set PROVIDER=gemini or openai plus MODEL and GEMINI_KEY or OPENAI_KEY. These send document text externally and may incur charges. No automatic paid fallback. Only enable with authorization and a verified no-billing account for the zero-spend goal.
- ENABLE_IMAP=1 with IMAP_HOST enables IMAP over TLS polling of a dedicated INBOX with IMAP_USER and IMAP_PASS. Unseen messages below 7.4 MB are checked every 30 seconds. UID-based jobs are parked after three failures. Retry from Execution logs while the message is still unseen. ALLOW_SMTP_SEND=1 with SMTP_HOST and SMTP_SANDBOX_RECIPIENT enables SMTP over SSL with SMTP_PORT, SMTP_USER, SMTP_PASS and SMTP_FROM. Live send is limited to the verified vendor email matching the sandbox allowlist. Check delivery-uncertain records manually.
- Before exposing a real deployment, test the complete storage, n8n and mailbox integrations in staging. Add TLS, individual identities, least-privilege storage credentials, backups, rate limiting at the edge, retention policy, attachment malware scanning and resource isolation. This is a small-team implementation with serialized writes and a full in-memory dashboard snapshot. Load test and paginate before large-scale ingestion. Keep demo mode private.

## HTTP and signed events
For a local interactive server on the default port use the following example. Repeating the upload with the same key returns the original document. Change the key to test duplicate blocking.

```sh
curl -fsS http://127.0.0.1:8091/ready
curl -fsS -H 'Idempotency-Key: walkthrough-01' -F 'file=@samples/eval/services.pdf' http://127.0.0.1:8091/api/v1/ingestions
curl -fsS http://127.0.0.1:8091/api/v1/export
```

Responses include `X-Correlation-ID`. API failures include `detail`, `error.code` and `correlation_id`. A request rejected before document lookup has its own trace. Check the current version after a conflict. Retry a 429 or transient 503 with backoff and the original ingestion key.

POST /api/v1/ingestions accepts multipart field file and required Idempotency-Key. POST /api/v1/documents/{id}/decision accepts {"version":1,"decision":"approved"} or rejected with reason. Stale decisions return 409. All state changes use the same validation engine.

The n8n paths are /webhook/opsflow-ingestion and /webhook/opsflow-hitl-callback. Generate compact JSON payload text with a current Unix timestamp in seconds. Ingestion requires type=ingest, filename, base64 and key. Decisions require type=decision, id and data containing the decision body. Compute X-Signature as lowercase hex HMAC-SHA256 over the exact UTF-8 payload with WEBHOOK_SECRET. POST JSON {"payload":"...serialized payload..."} with that header to n8n. The flow verifies the signature, type and five-minute window, then forwards the raw inner string and signature to /api/v1/hook. Direct callers send the raw inner string to that endpoint. Retry intake with an unchanged key. A callback should check current state before resubmitting.

## Production Verification Checklist

All items below are **deferred release gates**. None is required for the local demo. Keep a dated test result and redacted evidence for each item before signing off a deployment.

- [ ] **Live AI extraction.** Run representative invoices and scans through the chosen live provider. Validate schema adherence, required fields, totals and per-field confidence against labeled answers. Check low scores route to review. Inject malformed JSON, missing fields, timeouts and rate limits. Verify manual entry and safe replay in live mode with no invented values or automatic approval.
- [ ] **IMAP and SMTP.** Use dedicated sandbox mailboxes. Ingest an attachment twice and verify UID retry safety. Check pending and rejected documents cannot send. Confirm a dry-run creates an outbox entry with no SMTP traffic. After approval, explicitly send to the verified sandbox recipient, check receipt and reconcile an interrupted send without resending blindly.
- [ ] **n8n end to end.** Import both [ingestion](workflows/opsflow-ingestion.json) and [HITL callback](workflows/opsflow-hitl-callback.json) workflows. Verify HMAC acceptance, tampered and expired request rejection, bounded retries, and idempotency under repeated delivery. Resume a pending review through the signed callback and confirm steps [09]–[11] and one committed decision. Verify a stale callback returns 409.
- [ ] **Object storage.** Resolve the MinIO image registry access denial using an approved mirror or configure a working S3-compatible service behind the existing storage interface. Verify upload, SHA-256 key, explicit `file_sha256` object tagging, byte-identical download, and cleanup of test objects and orphans without deleting shared originals. The current adapter uses the digest as the object key. The adapter sets the file_sha256 tag on writes. Validate tagging permissions and provision a reviewed cleanup policy. Demo reset does not exercise them.
- [ ] **Windows launcher.** The included `windows-latest` CI smoke check passed for Python 3.12, a clean `Start-OpsFlow.cmd` launch, `GET /health`, seeded state, restart and shutdown. Still required — run the extracted ZIP manually on a real Windows machine or VM. Verify the badge, upload, approval, simulated delivery and reset. Record OS and Python versions.

- [ ] **Public deployment.** Complete staging checks, HTTPS, individual reviewer identities, backup and restore, upload isolation, and a production security review. Keep the current preview private.
