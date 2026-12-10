# BUILD_LOG.md

## Status

| Step | Title | Status | Notes |
|---|---|---|---|
| 0 | Workspace, rules file, AWS probe | ✅ done | See report; all 24 probes OK |
| 1 | Synthetic data | ⬜ not started | |
| 2 | AWS foundation + app shell + sign-in | ⬜ not started | |
| 3 | Lane A: source data pipeline + quality gate | ⬜ not started | |
| 4 | Agent platform (AgentCore+Strands+guardrails+tools+memory) | ⬜ not started | |
| 5 | Profile + matching slice, end to end | ⬜ not started | |
| 6 | Participation slice + workflow engine | ⬜ not started | |
| 7 | Recognition + two-step approval | ⬜ not started | |
| 8 | Engagement view, fairness, side-by-side, replay | ⬜ not started | |
| 9 | Audit lake, reconciliation, AI value, learning loop | ⬜ not started | |
| 10 | Observability, evaluation, failure drills | ⬜ not started | |
| 11 | Deploy, demo reset, deliverable docs | ⬜ not started | |
| 12 | Stretch: agent-to-agent intros | ⬜ not started (only on explicit request) | |

## Decisions

- **Hosting (A5):** Option A — systemd service on this workshop EC2 instance,
  served at `/app/8096/` behind the existing CloudFront+nginx. Confirmed this
  is the workshop instance (SSM-managed, instance-role STS identity, nginx
  already routes `/app/<port>/`).
- **KB:** real Bedrock KB on S3 Vectors (probe succeeded, nothing pre-existing
  to conflict with).
- **Memory:** real AgentCore Memory (control-plane list succeeded).
- **SNS:** real SNS topics for approvals/data-alerts (create/delete probe
  succeeded cleanly).
- **Object Lock:** deferred — IAM-simulate allows it; attempt for real only
  when Step 9 (audit lake) needs it.
- **Athena:** skip — query execution failed, no result-location configured,
  and setting one up isn't worth it for a DynamoDB-audit-source query layer.
  Use in-app audit queries / JSONL export instead.
- **Step Functions / Lambda / API Gateway / CloudFront / ECR / CloudFormation:**
  all confirmed blocked in this account per AGENTS.md A5 (prior N5 build
  history). IAM-simulate shows "allowed" for these (SCPs aren't visible to
  `simulate_principal_policy`) but we trust the confirmed history and did not
  re-attempt the real (harder-to-clean-up) calls.
- **Pre-existing scaffold:** found a partial `n6-engage/` directory using
  `nicegui` + `app/` instead of the spec's React+FastAPI. It was empty of real
  work (no git, no generated data, no CLAUDE.md/BUILD_LOG.md). Confirmed with
  the human: removed `app/`, rebuilt per A6 (React+Vite+TS+Tailwind+shadcn
  `frontend/`, FastAPI `backend/`). Kept the existing `n6/config.py` as-is —
  it already matched the A6/A7 contract (region resolution, price table,
  `load_outputs`/`save_outputs`).
- **Node version:** system node is v18; installed Node 20 via nvm and set as
  nvm default, but every frontend command in future steps must explicitly
  `source ~/.nvm/nvm.sh && nvm use 20` first since login shells still resolve
  `/usr/bin/node` (v18) ahead of it.

## Later (ideas seen but out of scope for their step — don't build yet)

- (none yet)

## Known issues

- Athena workgroup `primary` has no query result location configured; if a
  future step wants real Athena, that needs fixing first (or just skip, per
  the Athena decision above).
- `node` on PATH in a fresh shell is v18, not v20 — must `nvm use 20`
  explicitly in every shell that runs npm/vite/shadcn, or frontend installs
  /builds will silently fail peer-dependency or engine checks.
