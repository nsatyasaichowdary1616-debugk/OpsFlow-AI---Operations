# Deployment

Separate the private single-origin React and FastAPI service from the public static showcase. Never route the public hostname to the demo database. Use disposable databases for tests.

For the separate authenticated Vercel and FastAPI deployment follow [split hosting](README.md#split-hosting). The public showcase stays independent.

## Serving model

```mermaid
flowchart LR
    Guest --> Snapshot["Static HTML only"]
    Staff --> Edge["HTTPS proxy"]
    Edge --> App["React assets + FastAPI"]
    App --> DB[(PostgreSQL)]
    App --> Objects["Private S3"]
    Worker --> DB
    Worker --> Objects
    Worker --> Mirror["Atomic CSV"]
    Trusted["Private n8n"] -->|Signed HTTP| App
```

The public branch is intentionally independent of the interactive application. It contains only index.html copied from OFFLINE_DEMO.html and .nojekyll. There are no scripts, uploads, API connections, shared accounts or reset operations.

GitHub accepted branch `opsflow-showcase` but returned HTTP 403 when the integration attempted to enable Pages. An owner can select **Settings → Pages → Deploy from a branch → opsflow-showcase → / (root) → Save**. Verify the URL GitHub returns in a signed-out browser. Check that the four scenes load and that the Network tab shows no API calls. Do not point Pages at main. Disable Pages to roll back publication.

## Vercel showcase

The [live site](https://opsflow-intelligence.vercel.app/) deploys from main in [opsflow-intelligence](https://github.com/nsatyasaichowdary1616-debugk/opsflow-intelligence). To publish a new portfolio release, publish the generated browser build to that repository. Changes here alone do not trigger that deployment.

### Interactive portfolio

With Python 3.12 dependencies from requirements.txt, Node 22+ and Playwright Chromium installed, run `npm ci`, `npm run build:portfolio` and `python tests/portfolio.py`. The generator clears inherited settings and uses temporary SQLite. It emits only synthetic fixtures, previews, the compiled frontend and the read-only tour. Never copy an operator database or real files into the output.

In the deployment repository, replace `portfolio/public` with this output and copy `portfolio/vercel.json` to the repository root as `vercel.json`. Use root directory `.` without environment variables. Verify direct navigation to /analytics, an invoice refresh, reset and /tour/index.html after deployment. Roll back by promoting the prior Vercel deployment.

Each browser profile has one workspace. Use one tab at a time. Storage restrictions can limit persistence to memory. Four email examples cycle into duplicate checks. This edition has no server authorization, shared ledger, worker or live OCR. The private API remains separate.

### Read-only alternative

Existing projects rooted at the repository can keep that setting. The [root configuration](vercel.json) disables framework detection, installation and build commands and publishes only `showcase/public`. Redeploy the latest main commit to apply it. The directory `dist` is reserved for the interactive FastAPI app and requires a running backend.

1. Sign in to Vercel and choose **Add New → Project** in an eligible personal Hobby workspace. Import the OpsFlow GitHub repository from main. Stop if a paid plan or payment method is required.
2. Set **Root Directory** to **showcase**. Set the framework to **Other**. Leave build and install commands empty. The [configuration](showcase/vercel.json) sets **Output Directory** to **public**. Do not add environment variables, integrations or API rewrites.
3. Deploy. In a signed-out browser check the three screenshot tabs, mobile navigation, video playback, architecture disclosures and source links. Verify /api/v1/state and /.env return 404. No production URL is claimed until this succeeds.
4. To roll back, promote the previous verified static deployment or disable the project. Keep the interactive service private.

For an isolated upload without granting repository access, extract the static-only ZIP and run `npx vercel --prod` from the directory containing vercel.json. Choose a new project in the personal free workspace. The CLI requires account authentication.

For a local preview run `python -m http.server 4173 --bind 127.0.0.1 --directory showcase/public`. The public folder contains no scripts, private API endpoints, credentials or server functions. The local Python server alone does not add Vercel headers. The [showcase checks](tests/showcase.py) emulate them.

## Local and test commands

Extract the entire ZIP before using PowerShell on Windows with Python 3.12.

```powershell
py -0p
.\Start-OpsFlow.cmd
```

From a fresh shell on Linux, run the following from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo.txt
python launch_demo.py
```

Use a single serving option at a time. The default local address is http://127.0.0.1:8091. In Codespaces use the checked-in devcontainer and keep forwarded ports private.

```bash
# Codespaces
MODE=demo PROVIDER=local python -m uvicorn api:app --host 0.0.0.0 --port 8091 --no-access-log
```

```bash
# Standalone Docker
docker compose -f compose.demo.yml up --build --wait
curl -fsS http://127.0.0.1:8091/ready
docker compose -f compose.demo.yml down
```

```bash
# Ubuntu checks with Python 3.12 and Node 22.12+
sudo apt-get update && sudo apt-get install -y tesseract-ocr ffmpeg
python -m pip install -r requirements.txt pytest playwright
python -m playwright install --with-deps chromium
bash tests/verify.sh
python score.py
python tests/scan.py
npm audit --omit=dev
```

Run `python -m pytest -q` with TEST_DATABASE_URL set only to a fresh disposable PostgreSQL database. The tests reset their workspace. Run `bash tests/flows.sh` and `bash tests/objects.sh` on an isolated Linux runner with Docker, Go and no production settings. The latter compiles the tagged MinIO test service from source because Docker Hub and Quay pulls failed. The full Compose file still requires accessible images for both server and bucket setup.

## Private staging

1. Build a private single-origin service. Provision an empty database with a dedicated role, verified TLS, and a private bucket. Configure the [environment](ENVIRONMENT_SETUP.md) from a secret manager. Use a new workspace identity file. Keep both mail switches off.
2. Install dependencies, compile the UI and start only on the internal interface. The example presumes injected live settings including DATABASE_URL and S3_ENDPOINT. Never expose an unauthenticated local demo.

```bash
export MODE=production PROVIDER=local ENABLE_IMAP=0 ALLOW_SMTP_SEND=0
python -m pip install -r requirements.txt
npm ci && npx tsc --noEmit && npm run build
python manage.py migrate
python manage.py check
python -m uvicorn api:app --host 127.0.0.1 --port 8091 --no-access-log --limit-concurrency 48 --timeout-graceful-shutdown 25
```

3. Start one `python worker.py` process with the **same** runtime configuration and shared data directory. Restrict ingress to the HTTPS proxy. Verify ready, protected state returning 401 without credentials, role access, uploads, replay, persisted decisions, duplicate links, audit, export and mobile refresh using synthetic files only.
4. For a Render trial, choose a private test repository connection and Docker runtime, configure protected variables and health path /ready. Do not attach a payment method. Keep the service private behind an access gateway. The free web service alone cannot provide a durable shared worker filesystem. Do not enable mail or use it as durable invoice storage. For a separate Vercel frontend, use the dedicated live build and exact origin policy. No client secret belongs in a build.

## Backup, restore and rollback

Stop writers and the worker. Take a coordinated private object snapshot and DB backup. Follow the [recovery procedure](ARCHITECTURE.md#recovery-and-retention) for SQLite attachment copying. With DATA_DIR=demo-data and no DATABASE_URL override, use fresh filenames and directories.

```bash
DATA_DIR=demo-data python manage.py backup ../ops-backup.db
DATA_DIR=../ops-restore python manage.py restore ../ops-backup.db
DATA_DIR=../ops-restore python manage.py check
DATA_DIR=../ops-restore python manage.py inventory
```

For PostgreSQL use two operator-configured libpq services and an empty restore target. Never restore over the running database.

```bash
pg_dump -Fc -d service=ops_source -f ../ops.dump
pg_restore --exit-on-error --no-owner -d service=ops_restore ../ops.dump
git worktree add --detach ../ops-rollback b658c78
cd ../ops-rollback
docker build -t opsflow:rollback .
docker run --env-file ../staging-rollback.env -p 127.0.0.1:8092:8091 opsflow:rollback
```

Use a private rollback environment file pointing at the matched restore pair with delivery disabled. Confirm readiness and sample attachment hashes before switching upstream traffic. Reconcile later writes and uncertain delivery before re-enabling the worker. Never downgrade identity controls on an exposed endpoint.

## Free-tier decision record

Consulted official documentation during the sprint. Recheck terms at provisioning. Pricing and limits can change. No new account or billing was activated.

| Service | Published limits or constraints | Decision |
| --- | --- | --- |
| [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing) · [model](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite) | 3.1 Flash-Lite supports structured outputs and free input/output. [India listed](https://ai.google.dev/gemini-api/docs/available-regions). [RPM, TPM and daily limits](https://ai.google.dev/gemini-api/docs/rate-limits) depend on the project. Free-tier data use requires review. | Disabled. Verify billing disabled and active quota in AI Studio. |
| [Neon](https://neon.com/pricing) | Free pricing reviewed listed 100 CU-hours and 1 GB per project, 5 GB egress, idle scale-to-zero after 5 minutes. | Candidate for a private trial. Expect cold starts and quota suspension. |
| [Supabase](https://supabase.com/pricing) | Free plan listed 500 MB database, 1 GB storage, two active projects, pause after one inactive week. | Alternative combined staging option. Verify S3 compatibility and private access first. |
| [Render](https://render.com/docs/free) | 750 web instance hours per workspace per month, sleep after 15 idle minutes, ephemeral filesystem. Free databases expire after 30 days. | Web trial only. No persistent SQLite or background processing assumption. |
| [Vercel Hobby](https://vercel.com/docs/plans/hobby) | Free plan with usage limits and eligibility restrictions. | Use only for the isolated personal showcase. |
| [R2](https://developers.cloudflare.com/r2/pricing/) | Standard storage includes 10 GB-month, 1 million class A and 10 million class B operations monthly. Overage can be billable. | Disabled. Never activate billing for this demo. |
| [n8n Community](https://docs.n8n.io/hosting/community-edition-features/) | Self-hosted software requires a running machine and operational maintenance. | Private local integration or disposable CI. |
| [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) | Available on public repositories with GitHub Free, soft bandwidth limit of 100 GB/month. | Static synthetic showcase only. |
