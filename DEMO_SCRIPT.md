# OpsFlow AI · 85-second interview walkthrough

**Offline lock.** Save [the read-only snapshot](OFFLINE_DEMO.html) and open it locally in a second tab before going on camera. If connectivity fails, switch tabs and narrate the same four steps. This snapshot cannot submit decisions.

**Set up before recording.** Follow the [local quick start](README.md#windows-quick-start). Use the default demo with no cloud keys. Check **DEMO / SIMULATED MODE**, then click **Reset & Seed Demo Data** and confirm. Expect 38 records. From Overview open the seeded email invoice **INV-2026-245**, click **Download source** and keep that exact PDF handy. Return to Overview and open the reset confirmation. Keep the badge visible and use a desktop-width window.

### 0–20s · Happy path through intake

Confirm **Reset & Seed Demo Data** to run the synthetic intake on camera. Open the latest **INV-2026-245** email row. Select **[01] Intake**, then **[05] Validate**. Show ₹41,101.69 + ₹7,398.31 = **₹48,500**. Click **[08] Store**, refresh the page to demonstrate persistence, then show the Net 15 email draft and locked delivery button.

> “The simulated inbox received this PDF. The database holds the validated invoice and its 15-day acknowledgement. Sending waits for approval.”

### 20–36s · Block a duplicate

Click **Upload** and select the downloaded PDF. Show **Duplicate blocked · SHA-256**, compare both sides and click **Open original**. For a business-key example, briefly show the seeded **INV-2026-241** row marked **Duplicate** in Overview, then return to **245** via Approval queue.

> “Identical bytes hit the hash check. Changed bytes can still match on vendor, number, date and total. Both checks link to the original.”

### 36–62s · Human review and resume

On the original **245**, point to **[09] Approval**. Apex Technologies has a ₹35,000 limit. Click **Edit Fields**, re-enter the verified tax as `7398.31`, check the recalculated total and **Save fields**. Click **Approve & Resume Workflow**. Show **[09] → [10] → [11]**, then **Run dry-run**. Click **Dry-run** to switch to Send and click **Simulate send**. Show the saved outbox status.

> “The threshold routes this invoice to a human. Approval resumes the workflow, refreshes the draft and records the decision. Both delivery tests stay local.”

### 62–85s · Failure and replay

In **Execution logs**, search **INV-2026-243**. Expand **Ingested** and highlight the arithmetic error and `correlation_id`. Copy the ID. Click **Inspect run**. This synthetic fixture intentionally overstates tax by ₹200. **Edit Fields** → change tax from `5150.00` to `4950.00` → **Save fields** → **Replay**. Show **Validation passed**. Search the copied ID in **Execution logs** to show **Checks replayed**, **Fields saved** and the original failure together.

> “The pipeline caught a bad total. The correction and recheck share the original trace. Replay leaves approval with the reviewer.”

**Recording notes.** Scene four simulates a validation failure at [05]. Saving already revalidates. Replay checks the corrected record again without reinserting it or calling a live OCR provider. For a fresh live-on-screen ingestion, **Simulate Email Drop** generates another ₹48,500 example starting at **246**. The bundled PDF may have a different date from the seed, so use **Download source** for the exact-hash scene. Reset before another take.

## Five-minute live run

Before the interview, install Tesseract with English data and the demo dependencies. Use a fresh private demo folder. From the repository root in an activated Python environment run `LOCAL_EXTRACT=1 python launch_demo.py` in Bash or `$env:LOCAL_EXTRACT="1"; python launch_demo.py` in PowerShell. Keep the offline snapshot open. Use fictional files only.

| Time | Action and explanation |
| --- | --- |
| 0:00–1:00 | Upload an unfamiliar redacted invoice without an INV-2026 sample name. For a reproducible run use `samples/eval/split.pdf`. Compare the attachment to the extracted fields and read the model label aloud. Native labels score 95, scanned templates 75. These are heuristics. If the layout is unsupported, disclose Simulated OCR and review manually. |
| 1:00–2:00 | Show ₹1,010.10 + ₹90.91 CGST + ₹90.91 SGST = ₹1,191.92 on the split sample. Explain integer paise, active vendor lookup, threshold and the mandatory human check for local demo parsing. Approve only a verified sample. Use dry-run. |
| 2:00–2:40 | Upload the same bytes again. Open the linked original. Explain how a changed PDF can still match the normalized vendor, number, date and total. Reusing an HTTP idempotency key would return the first result directly. |
| 2:40–4:00 | Upload `samples/eval/mismatch.pdf`. Point to ₹1,000 + ₹180 versus ₹1,380. Copy the correlation ID. Open the matching Execution logs trace. Explain the ₹200 discrepancy and the need for a corrected supplier document. For this synthetic drill assume the supplier confirms ₹1,180. Edit tax to 180, verify the recalculated total, save and replay. The original failure stays in the audit trail. |
| 4:00–5:00 | Paste that trace into the DB command below. Show the current version, validation replay event and original ingestion under the same ID. Compare CSV sync status to the fresh CSV download. State which components ran locally and which require live sandbox verification. |

Use a second terminal in the repository with the same Python environment. Replace TRACE_ID with the 32-character ID. The helper queries `documents.payload` by correlation ID and reads `audit_logs` by the matching document ID in time order. It does not display vendor contact data.

```bash
DATA_DIR=demo-data python manage.py trace TRACE_ID
```

```powershell
$env:DATA_DIR="demo-data"
python manage.py trace TRACE_ID
```

If the server fails, switch to the 85-second read-only snapshot. Explain that these four recorded scenes use the seeded examples. Do not describe the snapshot as a live execution.

## Recorded variant

[Watch the captioned walkthrough](docs/walkthrough.mp4). The recording uses synthetic records and no audio. It adds an unfamiliar text PDF to distinguish native extraction from the seeded threshold example.

| Seconds | Visible evidence |
| --- | --- |
| 0–15 | Seeded dashboard and ₹48,500 review |
| 15–32 | Local PDF text extraction, validation and duplicate link |
| 32–50 | Approval, outbox, dry-run and simulated send |
| 50–76 | Find the mismatch, reduce tax by ₹200 and replay |
| 76–85 | Trace and analytics |

To capture fresh footage, run `RECORD_DEMO=1 python tests/smoke.py` in a disposable checkout with Chromium, Playwright and FFmpeg installed. This writes uncaptioned footage over docs/walkthrough.mp4 in that checkout. Add captions separately after checking the timing.
