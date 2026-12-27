# Release handoff

The original recovery point is b658c78. Read [the status matrix](PROJECT_STATUS.md), [test evidence](VERIFICATION.md) and [implementation log](IMPLEMENTATION_LOG.md). Start with `git status -sb`, `git log -5 --oneline` and `gh run list --limit 5`. Preserve local changes. The previous baseline and successful checks need not be repeated unless inputs change.

1. **Public snapshot** — The owner can activate GitHub Pages from the existing opsflow-showcase branch, root directory. The integration received HTTP 403. Follow [deployment](DEPLOYMENT.md). Verify the URL from a signed-out browser before sharing. Do not expose private demo endpoints.
2. **Extraction** — Check the OCR failures in [results.csv](evaluation/results.csv). Use a new development corpus for orientation detection and timeout handling, then freeze a new holdout. The previous holdout has been inspected. Do not optimize against those labels. Run `python score.py` for comparison.
3. **External checks** — Use approved billing-disabled credentials in a secret manager only. Collect real model evidence separately. Test dedicated sandbox inbox, explicitly authorized recipient and managed database/object storage using new resources. No real messages are authorized by previous local tests.
4. **Desktop QA** — Extract the release archive on Windows, run Start-OpsFlow.cmd and follow the walkthrough. Check manual Edge and Safari separately. Verify the devcontainer using a private forwarded port.

The offline snapshot remains independent of every service. See [the test and recovery commands](DEPLOYMENT.md#local-and-test-commands).
