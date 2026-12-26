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
