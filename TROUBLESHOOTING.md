# Operations and recovery

| Symptom | Diagnosis and action |
| --- | --- |
| Missing requirements or disappearing Windows terminal | Extract the whole ZIP. Open PowerShell in the extracted folder. Run `py -0p` then `.\Start-OpsFlow.cmd`. Use Python 3.12. The first install requires network access. |
| Port 8091 busy | Use the URL the launcher prints. Stop other launchers before Compose. A Cloud machine's loopback is separate from a Windows laptop. |
| Loading or stale workspace | Check /health and /ready, then Retry. A sleeping host can take time to start. Use [the offline snapshot](OFFLINE_DEMO.html) during outages. |
| Sign-in expires | Exchange the individual token again. Verify role assignment, clock, process restarts and the private identity file. Do not log credentials. |
| Simulated OCR on a new invoice | Check model_version and fallback_reason. Demo mode defaults to fixtures. For real offline parsing set LOCAL_EXTRACT=1 before launching. Confirm Tesseract English support. Review rotated or noisy scans manually. |
| Duplicate blocked | Open the original and compare the hash and business key. A retry with the same idempotency key and bytes returns its existing result. |
| Approval 409 or 422 | Refresh the current version. Resolve tax, vendor and line errors before approval. Use Replay on the current review revision. |
| Mailbox dead letter | Correct the underlying problem and retry the parked job from Execution logs while the original message is still unseen. Do not repoint an existing namespace at another inbox. |
| Sending or Delivery uncertain | Check provider evidence before recovery. A timeout may follow acceptance. Do not resend automatically. |
| Missing or stale CSV | Check the worker heartbeat, shared directory and DB URL. Start one worker. Compare after a polling interval. Failed publication leaves the committed database unchanged. |
| Storage unavailable | Verify endpoint, TLS, bucket scopes and object digest. Run `python manage.py inventory` against a consistent snapshot. Restore missing files from a matched backup. Never delete objects based on a live inventory alone. |
| MinIO registry denied | Use standalone Compose for demos. The isolated CI check builds the upstream release separately. Do not disable TLS verification. |

## Monitoring

Analytics → System health excludes seeded documents and legacy rows without a seed flag. The other dashboard charts include seeded data. The state API returns operations aggregates, post-commit mirror status and worker heartbeat age. A connected database means that the state query succeeded. Provider status describes the last HTTP transport outcome in this API process, not an external SLA or a schema score.

Processing latency covers recorded ingestion duration. The validation issue rate counts current records with errors. Fallbacks include deliberately disabled extraction. Replay pass rate uses recorded rechecks with no validation errors. Mean approval time uses approved events. The event window is limited to the newest 1,500 audit entries. Empty denominators display a dash. The service does not infer availability for untested providers.

Search Execution logs by correlation ID. Use `python manage.py trace TRACE_ID` against the same database to inspect versions, stored steps and audit history. For the standard launcher, set DATA_DIR=demo-data first. Keep all identifiers private outside synthetic environments.
