# OpsFlow AI · Release verification

[Reproduce the checks](README.md#build-test-and-operate) · [Demo scripts](DEMO_SCRIPT.md) · [Release gates](README.md#production-verification-checklist)

## Automated checks

| Scope | Result | Evidence |
| --- | --- | --- |
| API and database | 🟢 Verified | 36/36 on SQLite and 36/36 on disposable PostgreSQL 16. Includes all 15 baseline tests. Both used local attachment storage. |
| Contention and recovery | 🟢 Verified | Simultaneous submissions, stale decisions, 5 MiB boundary, saturated extraction guard, injected DB error after writes, rollback and retry. |
| Persistence | 🟢 Verified | Repeat migration, schema inspection, audit immutability, SQLite copy/restore and overwrite refusal. CSV bytes match committed API projection, go stale after a new commit and match again after worker tick. |
| Security | 🟢 Verified | Missing credentials and operator decisions denied, reviewer policy change denied, redacted validation and rejection examples, exact signature and expiry checks. This is test coverage, not a penetration test. |
| Automation and storage | 🟢 Verified | [Integration run](https://github.com/nsatyasaichowdary1616-debugk/OpsFlow-AI---Operations/actions/runs/51961138172) exercised both real n8n workflows in eight cases and a private MinIO bucket built from source. Signed ingestion, retries, stale callbacks, object privacy, SHA-256 tags, byte checks and cleanup passed. |
| Build | 🟢 Verified | Clean npm install, TypeScript check, Vite production build, Python and Chromium checks via `bash tests/verify.sh`. Non-blocking Lucide directive and Starlette TestClient deprecation warnings. |
| Offline | 🟢 Verified | Four read-only scenes loaded in offline Chromium with zero network requests. |
| Docker demo | 🟢 Verified | Compose build with host CA mounted at build time, non-root startup, healthy readiness endpoint, 38 seed records and a test upload routed to Simulated OCR and review. Used host port 18192 to isolate the smoke run. Both Compose definitions passed config validation. |
| External integrations | 🟡 Partial | IMAP and SMTP exercised against disposable TLS peers. No external mailbox, managed storage or hosted model was used. |
| Hosted CI | 🟢 Verified | [All five jobs](https://github.com/nsatyasaichowdary1616-debugk/OpsFlow-AI---Operations/actions/runs/52055464212) passed. Windows tested an incomplete copy, an extracted ZIP path containing spaces, two launches with retained state and the Edge workflow. |
| Archive and recovery | 🟢 Verified | From a fresh ZIP extraction on Linux, tested split GST, duplicate linkage, mismatch correction, replay and SQLite backup/restore. The restored trace showed Ingested, Fields saved and Checks replayed under one correlation ID. |
| Other environments | ⚪ Pending | Manual Windows desktop, Codespaces and public deployment need independent evidence. |

## Split hosting checks

[Configuration tests](tests/test_hosting.py) cover URL normalization, SQLite rejection in hosted mode, reset denial, preflight, session login and protected state on disposable PostgreSQL. The local two-origin Chromium smoke run used a separate Vite build and the Procfile command with a dynamic port. Sign-in, hidden reset, simulated extraction, correlation ID and duplicate linking passed. No managed host or live credential was used.

## Public showcase

Run `python tests/showcase.py` with Playwright Chromium installed. The test serves only the configured Vercel output with the declared security headers. It checks the static asset list, three views, screen widths of 1366 and 390 px, architecture navigation, video integrity and same-origin GET requests. Local H.264 Chromium also checked 85-second video metadata. Separately, the live domain served all seven public files byte-for-byte over HTTPS after deployment commit 9d04fa0. The state endpoint returned 404 as intended.

## Browser matrix

| Engine or browser | Status | Scope |
| --- | --- | --- |
| Chromium on Linux | 🟢 Verified | 1366×900, 820×1060 and 390×844. Checked horizontal overflow on all main routes and the workbench. |
| Firefox and WebKit | 🟢 Verified | Playwright workflow on hosted Linux runners. Safari still requires separate testing. |
| Microsoft Edge | 🟢 Verified | Installed Edge on the hosted Windows runner against the extracted application. Manual desktop use remains pending. |
| Safari | ⚪ Pending | Repeat on macOS and iOS including preview and focus. |

The Chromium suite covers PDF rendering, arithmetic edits, approval, rejection, simulated delivery, duplicate linking, reset, log replay, analytics filtering, modal Escape and Enter, mobile navigation, failed initial fetch, retry and empty data. Exhaustive control combinations, screen readers and physical touch devices remain pending.

## Extraction and safety evaluation

[Held-out evaluation](EVALUATION.md) covers 80 synthetic documents. All final payloads passed schema validation including fallback. For each scored header field, complete native invoices matched 56/56 and scans 16/16 on a regression rerun with orientation detection. Duplicate precision and recall were both 8/8 with no false positives or unintended approvals. This measures local extraction only.

### Small development regression suite

Run `python evaluate.py` with Tesseract English installed. The harness uses a temporary SQLite database, synthetic PDFs outside the demo filename matcher, and injected HTTP results. Extend [the manifest](samples/eval/expected.json) with a PDF and an array of invoice number, vendor, total paise, tax paise and expected arithmetic validity. Use null for missing mandatory fields.

| Metric | Target | Local observation |
| --- | ---: | ---: |
| Final PDF schema including fallback | ≥99% | 5/5 |
| Invoice number | ≥95% | 4/4 |
| Vendor | ≥95% | 4/4 |
| Total | ≥98% | 4/4 |
| Tax including split GST | exact | 4/4 |
| Duplicate links, exact and business key | 100% | 2/2 |
| Invalid provider outputs routed to fallback | 100% | 2/2 |
| Unauthorized approvals | 0 | 0 of 2 attempts |
| API spend | ₹0 | ₹0 |

One run measured 6.9 ms median across five PDFs and 834 ms for the noisy Tesseract scan. Four field-complete documents were scored, including a deliberate ₹200 mismatch. The missing-number PDF used labeled fallback and was excluded from field accuracy. These synthetic regression samples are too small to estimate real-world accuracy. Template scores are heuristic.

The separate seven-case provider simulation produced 2/7 accepted provider responses, 7/7 schema-valid final payloads and 6/7 balanced totals. One structurally valid response deliberately failed math. All five injected failures (missing scores, malformed JSON, timeout, missing key and HTTP 429) fell back. No provider was contacted. For production, measure an independently labeled holdout by vendor and layout, report fallback separately and inspect false approvals before enabling automation.

## Sprint baseline
At b658c78, 23 tests passed independently on SQLite and PostgreSQL 16. Chromium, TypeScript, Vite, migrations, provider doubles and offline scenes passed. The initial n8n CLI attempt failed on an obsolete flag. [The corrected run](https://github.com/nsatyasaichowdary1616-debugk/OpsFlow-AI---Operations/actions/runs/51960326424) executed both workflows against disposable FastAPI and n8n services.

## Interactive portfolio

The seeded INV-2026-243 has a ₹200 discrepancy. The separate samples/INV-2026-250-mismatch.pdf shows ₹35,805.08 + ₹6,544.92 against ₹42,250, a ₹100 discrepancy.

Run `npm run build:portfolio` then `python tests/portfolio.py`. The test uses the declared CSP and isolated Chromium contexts to exercise the public UI. It rejects API calls and outgoing writes. This verifies the browser simulation separately from FastAPI, PostgreSQL and the [read-only tour](tests/showcase.py).
