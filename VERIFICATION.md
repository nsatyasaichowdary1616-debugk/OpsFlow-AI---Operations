# OpsFlow AI · Phase 1–6 acceptance record

[Reproduce the checks](README.md#build-test-and-operate) · [Demo scripts](DEMO_SCRIPT.md) · [Release gates](README.md#production-verification-checklist)

## Automated checks

| Scope | Result | Evidence |
| --- | --- | --- |
| API and database | 🟢 Verified | 23/23 on SQLite and 23/23 on disposable PostgreSQL 16. Includes all 15 baseline tests. Both used local attachment storage. |
| Contention and recovery | 🟢 Verified | Simultaneous submissions, stale decisions, 5 MiB boundary, saturated extraction guard, injected DB error after writes, rollback and retry. |
| Persistence | 🟢 Verified | Repeat migration, schema inspection, audit immutability, SQLite copy/restore and overwrite refusal. CSV bytes match committed API projection, go stale after a new commit and match again after worker tick. |
| Security | 🟢 Verified | Missing credentials and operator decisions denied, reviewer policy change denied, redacted validation and rejection examples, exact signature and expiry checks. This is test coverage, not a penetration test. |
| Automation | 🟢 Verified | Both exported n8n Code nodes executed locally with synthetic inputs. API accepted signed approval once and rejected a stale repeat. Mail doubles tested UID retry, dead-letter state, recipient gate and dry-run. |
| Build | 🟢 Verified | Clean npm install, TypeScript check, Vite production build, Python and Chromium checks via `bash tests/verify.sh`. Non-blocking Lucide directive and Starlette TestClient deprecation warnings. |
| Offline | 🟢 Verified | Four read-only scenes loaded in offline Chromium with zero network requests. |
| Docker demo | 🟢 Verified | Compose build with host CA mounted at build time, non-root startup, healthy readiness endpoint, 38 seed records and a test upload routed to Simulated OCR and review. Used host port 18192 to isolate the smoke run. Both Compose definitions passed config validation. |
| Live integrations | 🔴 Blocked | No live model account, sandbox IMAP/SMTP delivery, full n8n callback run or verified MinIO service. No real email sent. |
| Hosted CI | 🟢 Verified | [GitHub Actions on 8fcbdaf](https://github.com/nsatyasaichowdary1616-debugk/OpsFlow-AI---Operations/actions/runs/51956518410) passed both Linux and Windows jobs. The Windows launcher started twice with 38 records and the same database epoch. |
| Archive and recovery | 🟢 Verified | From a fresh ZIP extraction on Linux, tested split GST, duplicate linkage, mismatch correction, replay and SQLite backup/restore. The restored trace showed Ingested, Fields saved and Checks replayed under one correlation ID. |
| Other environments | ⚪ Pending | Manual Windows desktop, Codespaces and public deployment need independent evidence. |

## Browser matrix

| Engine or browser | Status | Scope |
| --- | --- | --- |
| Chromium on Linux | 🟢 Verified | 1366×900, 820×1060 and 390×844. Checked horizontal overflow on all main routes and the workbench. |
| Firefox | ⚪ Pending | Repeat workflow and keyboard checks. |
| Microsoft Edge | ⚪ Pending | Repeat on Windows including download and launch. |
| Safari | ⚪ Pending | Repeat on macOS and iOS including preview and focus. |

The Chromium suite covers PDF rendering, arithmetic edits, approval, rejection, simulated delivery, duplicate linking, reset, log replay, analytics filtering, modal Escape and Enter, mobile navigation, failed initial fetch, retry and empty data. Exhaustive control combinations, screen readers and physical touch devices remain pending.

## Extraction and safety evaluation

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
