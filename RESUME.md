# Release handoff

The original recovery point is b658c78. Read [the status matrix](PROJECT_STATUS.md), [test evidence](VERIFICATION.md) and [implementation log](IMPLEMENTATION_LOG.md). Start with `git status -sb`, `git log -5 --oneline` and `gh run list --limit 5`. Preserve local changes. The previous baseline and successful checks need not be repeated unless inputs change.

1. **Public showcase** — Follow [Vercel setup](DEPLOYMENT.md#vercel-showcase) using only showcase/. Confirm personal Hobby eligibility and verify the returned URL signed out. GitHub Pages remains an alternative requiring owner permission.
2. **Extraction** — Orientation detection passed 16/16 synthetic scans on the existing regression split. Use fresh, independently labeled documents before reporting a new accuracy estimate.
3. **External checks** — Use approved billing-disabled credentials in a secret manager only. Collect real model evidence separately. Test dedicated sandbox inbox, explicitly authorized recipient and managed database/object storage using new resources. No real messages are authorized by previous local tests.
4. **Desktop QA** — Extract the release archive on Windows, run Start-OpsFlow.cmd and follow the walkthrough. Check manual Edge and Safari separately. Verify the devcontainer using a private forwarded port.

The offline snapshot remains independent of every service. See [the test and recovery commands](DEPLOYMENT.md#local-and-test-commands).
