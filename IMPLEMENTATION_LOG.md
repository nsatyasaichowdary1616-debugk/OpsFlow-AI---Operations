# Engineering log

## 0 · Baseline

Reviewed b658c78, the Vite client, FastAPI routes, SQLAlchemy transactions and triggers, adapters, n8n exports, deployment files and CI. A local recovery branch was created before edits. Shared demo state makes public write access unsafe. No live mailbox, object store or model credentials were supplied. The interactive server stays private.

Baseline passed 23 tests on each engine, the standalone evaluation, TypeScript, build, both signature nodes and Chromium.

## 1–3 · Extraction and workflow
Added a bounded retry gate and per-process call budget. Extended Pydantic outputs with optional tax, GSTIN, terms, customer and warning fields. Added a 100-PDF synthetic generator, held-out results and a real n8n runtime test with one injected transient failure. No external account required for these tests.

## 4–6 · Mail, access and storage
Verified local TLS peers, attachment processing and allowlisted delivery. Separated browser sessions from reusable identities. Kept public output static. Added digest verification, S3 metadata, inventory and a test-only disposable bucket check. n8n 2 removed bulk publication, so the runtime test now publishes by workflow ID. All eight scenarios passed in GitHub Actions run 51960326424.

## 7 · Deployment and isolation

The existing repository is public. Pushed a dedicated opsflow-showcase branch containing only the static synthetic snapshot and .nojekyll. The connected integration lacked repository Pages settings permission (HTTP 403). No public service or account was created. The private preview retains its database. No interactive demo was published.

## 8–9 · Service and interface

Exposed per-workspace counts, timings, decision and recheck metrics with explicit seed exclusions. Added short-lived bearer sessions, same-origin configuration, role-aware controls, health cards, trace copying, login error handling and a loading skeleton. The worker heartbeat and mirror remain independent signals.

## 10 · Verification

MinIO image access failed on both Docker Hub and Quay. Compiled a pinned upstream release in CI and tested privacy, digest integrity, metadata, tags, orphan detection and disposable cleanup. Both n8n and MinIO passed. The API suite grew from 23 to 32 passing tests per engine. Browser workflows ran in Chromium, Firefox and WebKit. Windows CI verified a repeated launch. Manual Windows, Safari and Edge runs remain separate.

## 11–12 · Evidence

Linked the evaluation manifest, error analysis, recovery, security and operations documentation. Recorded a local synthetic session with native text parsing and simulated delivery. Verified the MP4 duration, visible scenes and absence of an audio stream. The capture uses an isolated temporary database. No live model execution or public deployment is implied.

## Resume verification

Recovered the missing handoff file from repository evidence and the sprint brief. Checked the private demo readiness endpoint and confirmed SQLite demo mode. [Run 52055464212](https://github.com/nsatyasaichowdary1616-debugk/OpsFlow-AI---Operations/actions/runs/52055464212) passed all five jobs after adding ZIP extraction, a missing-file diagnostic and Microsoft Edge on Windows. Reviewed the captioned cut against the recorded application. Static hosting remains disabled.

## Portfolio release

Moved the simulation notice to the footer by default, added an opt-in header and checked both builds. Preserved production reset restrictions and added explicit cancel, focus, progress and notification states. Enabled Tesseract automatic orientation detection and measured a regression rerun on the original corpus. Added the isolated static Vercel project, restrictive response headers and browser checks. External Gemini evaluation and Vercel publication still require authorized account access.
