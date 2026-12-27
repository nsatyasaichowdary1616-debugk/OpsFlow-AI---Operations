# Runtime configuration

The [example](.env.example) contains variable names only. Docker Compose reads a private .env file. Direct Python processes inherit exported variables. Separate test, demo and production stores. Never include secrets in Vite variables, commit a credential file or paste keys into chat.

| Switch | Default or use |
| --- | --- |
| DEMO_MODE, PROVIDER, DEMO_AI | true, local, 0. MODE=demo or production is a legacy alias. Conflicting settings fail startup. |
| HOSTED, CORS_ORIGINS | Set HOSTED=true and specify exact comma-separated HTTPS frontend origins. Nonempty origins or Render, Railway and Fly platform markers also enable hosted protections. For local development, HTTP loopback origins are allowed. See [split hosting](README.md#split-hosting). |
| ENABLE_RESET_ENDPOINT | Defaults to false. Only private demo mode can opt in. The local launcher defaults to true and the loopback demo Compose file opts in. |
| LOCAL_EXTRACT | 1 enables offline template extraction for nonfixture files. Install Tesseract English for scans. |
| AI_CONCURRENCY, AI_RETRIES, AI_DAILY_LIMIT | 2 concurrent calls, one retry, 30 attempts per rolling 24 hours per process. Max two retries. A restart clears memory. Use provider-side quotas for hard limits. |
| GEMINI_KEY | For optional demo inference export MODE=demo, PROVIDER=gemini and DEMO_AI=1 before launching uvicorn directly. Demo uses gemini-3.1-flash-lite. Live mode additionally requires MODEL. Never enable on confidential data without provider review. |
| DATABASE_URL | Required for hosted use. Standard postgres and postgresql URLs map to postgresql+psycopg. Set sslmode=verify-full and a trusted root certificate for remote connections. Four pooled connections plus four overflow per process. |
| S3_ENDPOINT, BUCKET, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY | Private bucket, TLS for remote storage. Require put/get/tag scopes. S3_TAGS=0 retains digest metadata on compatible providers lacking tagging. Restrict list access to inventory operators. |
| ADMIN_KEY, REVIEWER_KEY, OPERATOR_KEY, VIEWER_KEY | Distinct high-entropy legacy credentials, at least 24 characters. First two required in hosted and production modes. |
| IDENTITY_FILE, SESSION_SECONDS | Absolute private identity file, session lifetime 900 seconds, capped at one hour. See [security](SECURITY.md). |
| ENABLE_IMAP, IMAP_HOST, IMAP_PORT, IMAP_USER, IMAP_PASS | Off until explicitly enabled in production. Dedicated TLS inbox on 993. POLL_SECONDS defaults to 30, minimum 10. |
| ALLOW_SMTP_SEND, SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_FROM, SMTP_SANDBOX_RECIPIENT | Off by default. Requires approved document, authorized send and exact verified vendor address. TLS on 465. |
| WEBHOOK_SECRET | Independent random signing credential shared only with trusted workflow operators. |
| VITE_SHOW_DEMO_BANNER | Build-time flag. Defaults to false for a muted footer. Set true for the header badge. Credentials, extraction and delivery gates are unaffected. |
| VITE_API_BASE | Defaults to /api/v1 for same-origin use. Set the HTTPS API URL ending in /api/v1 for npm run build:live. |
| HOST, PORT | Docker ASGI bind defaults to 0.0.0.0 and 8091. Override health checks and proxy upstreams if changing ports. |

## Connecting n8n

Run the full isolated Compose project described in [deployment](DEPLOYMENT.md). Configure owner access privately on port 5678. Import both [JSON exports](workflows/). The API service must resolve as `api:8091`. Enable only trusted Code nodes with the crypto built-in and access to the dedicated webhook secret. Publish both workflows to register the production routes.

POST to `/webhook/opsflow-ingestion` with a signed inner payload containing type ingest, filename, base64, key and current Unix timestamp. Use `python signed.py` against a disposable local instance with the same secret in its environment. It prints only a correlation ID.

POST to `/webhook/opsflow-hitl-callback` with type decision, id, timestamp and data containing version, decision and optional reason. Use `signed.envelope` to produce both request body and header. The API verifies the exact inner bytes again. Reject a stale version and inspect the current state before resubmission.

[Runtime harness](tests/flows.sh) imports the exports into a new local n8n home, publishes each ID and exercises the callbacks. It uses ports 5678 and 8091 on a disposable Linux runner. The CSV job and mailbox dead-letter queue run in Python. Upstream n8n failures still require an operator-controlled retry queue.
