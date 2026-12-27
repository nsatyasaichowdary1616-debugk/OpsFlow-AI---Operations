# Security model

Only the synthetic static snapshot is intended for anonymous visitors. It has no data endpoints, credentials, scripts, uploads or write controls. The unauthenticated local launcher has management privileges and must stay private. Hosted demos require authentication, share data across signed-in users and disable reset.

## Authentication

Hosted and production modes accept X-API-Key for compatibility. The browser exchanges a key at POST /api/v1/session for an opaque bearer token stored in sessionStorage, then discards the reusable key. POST /api/v1/logout removes the server-side session. Always require TLS. Authorization headers are explicit, no cookies are set, and cross-site browser requests require an exact allowed origin. CORS does not authenticate callers.

Use a password manager to generate unique random tokens with at least 256 bits of entropy. Do not use human passwords. The CLI stores only a SHA-256 digest of a random token. Use pseudonymous actor IDs. Only host administrators should have write access to this private file. Make changes through one provisioning process at a time.

```bash
export IDENTITY_FILE="$HOME/.opsflow-identities.json"
python identities.py operator01 operator
python identities.py reviewer01 reviewer
python identities.py auditor01 viewer
python identities.py reviewer01 revoke
```

Provisioning prompts locally without echo. Supply IDENTITY_FILE to the service. Identity removal and role changes invalidate subsequent requests. Legacy keys identify roles only. In-process sessions expire by default after 15 minutes or on restart. Run a single API process until a shared session store is introduced.

| Role | Allowed operations |
| --- | --- |
| Viewer | Read workspace, download files and exports |
| Operator | Viewer plus ingest, replay and mailbox retry |
| Reviewer | Operator plus edit, approve, reject and gated mail |
| Admin | Reviewer plus vendor and rule changes. Identity provisioning requires host access. |

Use a separate service, identity store, database and bucket per organization. The API has no pooled tenant switch. Never reuse role keys across tenants. The static visitor isolation checks prove no shared API exists in the showcase. They do not certify interactive multi-tenancy.

## Boundaries and residual risks

- The model receives text, no tools or server secrets. Strict output validation and server-side rules gate decisions. Never trust model-supplied instructions or route a recipient from an invoice. Limit egress, enforce quotas externally and keep auto-approval disabled until independent validation.
- The private parser accepts up to 5 MiB, validates filenames, extension, MIME and magic bytes and limits extraction concurrency. Native PDF text reads four pages, OCR renders the first with bounded dimensions and a subprocess timeout. Signatures are not malware detection. Isolate parsers and enforce CPU, memory and decompression limits before accepting untrusted public inputs.
- Use same-origin HTTPS or an explicit HTTPS origin allowlist, a restrictive CSP, no request body logging and a trusted reverse proxy. Bearer tokens remain vulnerable to malicious same-origin scripts. Use individual managed identity and a shared session store before scaling. Harden proxy limits separately from per-process API quotas.
- Treat webhook credentials as decision authority. A signed timestamp has a five-minute lifetime. Idempotency keys and document versions prevent duplicate effects. A successful claim before SMTP prevents blind resend. Reconcile uncertain results with the mailbox administrator.
- Audit triggers prevent application updates and deletes. Database owners remain privileged. Restrict raw logs, exports and backups. Metadata such as trace IDs and hashes can still identify sensitive records. Inventory is read-only. Review retention and holds before deletion.
- Run `python tests/scan.py` and `npm audit --omit=dev` before release. For a private release environment also audit Python dependencies with `python -m pip_audit -r requirements.txt`. Signature checks and dependency scans do not establish production security.
