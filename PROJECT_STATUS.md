# OpsFlow AI · release status

**Private demo and read-only public showcase ready. Production approval remains open.** The default private runtime uses ₹0 of external API calls. [Verification](VERIFICATION.md) · [Operations](DEPLOYMENT.md) · [Evaluation](EVALUATION.md)

| Phase | Previous evidence | Current result | Remaining check |
| --- | --- | --- | --- |
| 0 · Recovery | Historical checks | 🟢 Verified · b658c78 saved, 23 tests per engine repeated | Keep existing data private |
| 1 · AI | Structured adapter | 🟡 Partial · bounded calls, strict output, typed extras, safe fallback | Authorized live model and quota |
| 2 · Evaluation | Five development files | 🟢 Verified · 100 synthetic documents, 80 scored | 16/16 scans matched on rerun. Independent data needed |
| 3 · Workflows | Signature nodes only | 🟢 Verified · two n8n workflows, eight runtime checks | Self-hosted production operations |
| 4 · Mail | Test doubles | 🟡 Partial · TLS IMAP and SMTP loopback, multiple attachments and uncertain delivery | External dedicated sandbox |
| 5 · Access | Shared role keys | 🟡 Partial · individual tokens, session expiry, roles, isolated static artifact | Public security review and managed identity |
| 6 · Storage | Local blobs | 🟡 Partial · PostgreSQL 16 and private MinIO test bucket passed | Managed database and cloud bucket |
| 7 · Deployment | Private preview | 🟢 Verified · [Vercel showcase](https://opsflow-intelligence.vercel.app/) | Split setup tested locally. Managed deployment pending |
| 8 · Monitoring | Seeded metrics | 🟢 Verified · operations aggregates exclude seeded and legacy records | Monitor a deployed worker over time |
| 9 · UI | Chromium | 🟢 Verified · Chromium, Firefox, WebKit and Edge workflow checks | Manual Windows and actual Safari |
| 10 · QA | 23 tests per engine | 🟢 Verified · 36 per engine, build, Docker and Windows CI | Manual Windows desktop and Codespaces |
| 11 · Documentation | Scattered setup notes | 🔵 Implemented · linked operations, security and setup guides | Recheck provider terms at provisioning |
| 12 · Walkthrough | Written scripts | 🟢 Verified · recorded running application using synthetic data | Live AI and external mail excluded |

The read-only public branch contains a synthetic snapshot and no API. It is not a multi-tenant hosted application. No billing was enabled or external email sent. The actual workflow execution and MinIO checks used disposable GitHub-hosted runners.
